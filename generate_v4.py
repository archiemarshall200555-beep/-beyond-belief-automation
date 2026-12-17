import subprocess as sp, pathlib, wave, math
from PIL import Image, ImageOps, ImageDraw, ImageFont
import urllib.request, urllib.parse, json, io
names=["Marathon Hicks1904.jpg","Marathon Saint Louis 1904.jpg","1904 Olympics- Thomas J. Hicks, Boston, winner of the Marathon Race resting in a car after the finish.jpg","1904 Thomas J Hicks.jpg"]
def get_photo(i):
    import hashlib
    name=names[[0,1,2,1,0,3,1][i]]
    filename=name.replace(" ","_")
    h=hashlib.md5(filename.encode()).hexdigest()
    url="https://upload.wikimedia.org/wikipedia/commons/"+h[0]+"/"+h[:2]+"/"+urllib.parse.quote(filename)
    source="https://commons.wikimedia.org/wiki/File:"+urllib.parse.quote(filename)
    im=Image.open(io.BytesIO(fetch(url))).convert("RGB")
    with (O/"image-credits.txt").open("a") as f: f.write(f"Scene {i+1}: {source} | Public domain (manually reviewed)\n")
    return im
def fetch(url):
    import time, hashlib, urllib.error
    cache=pathlib.Path("output/cache"); cache.mkdir(parents=True,exist_ok=True)
    target=cache/hashlib.sha256(url.encode()).hexdigest()
    if target.exists(): return target.read_bytes()
    for attempt in range(5):
        time.sleep(5)
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"BeyondBelief/1.0 historical documentary (https://github.com/archiemarshall200555-beep/-beyond-belief-automation)"}),timeout=30) as f: data=f.read(15000000)
            target.write_bytes(data)
            return data
        except urllib.error.HTTPError as e:
            if e.code not in (429,503) or attempt==4: raise
            retry=e.headers.get("Retry-After","")
            delay=max(30*2**attempt,int(retry) if retry.isdigit() else 0)
            print("Rate limited; waiting",delay,"seconds",flush=True)
            time.sleep(delay)

O=pathlib.Path("output"); O.mkdir(exist_ok=True)
def run(*a): sp.run(a,check=True)
lines=["An Olympic marathon was so bizarre that one runner rode in a car and the eventual winner was given rat poison.","At the nineteen oh four Olympics in Saint Louis, runners faced intense heat, dusty roads and very little water.","Fred Lorz stopped running and rode in a car for part of the course. When the car broke down, he ran back into the stadium.","He crossed the finish line first, but his shortcut was discovered and he was disqualified.","The actual winner, Thomas Hicks, struggled badly. His trainers gave him strychnine, a dangerous poison, and brandy. He eventually crossed the finish line with their assistance.","Another competitor, Felix Carvajal, travelled from Cuba to compete. Despite stopping along the way, he finished fourth.","Would you have made it to the finish of this extraordinary Olympic race?"]
wav=O/"narration.wav"
# Continuous narration; align captions against the actual recorded speech.
import sys, difflib
run(sys.executable,"-m","pip","install","faster-whisper")
sp.run(["piper","--model","voice.onnx","--output_file",str(wav)],input=" ".join(lines),text=True,check=True)
with wave.open(str(wav)) as w: duration=w.getnframes()/w.getframerate()
from faster_whisper import WhisperModel
model=WhisperModel("base.en",device="cpu",compute_type="int8")
import numpy as np
pcm=sp.check_output(["ffmpeg","-v","error","-i",str(wav),"-ac","1","-ar","16000","-f","f32le","-"])
segments,_=model.transcribe(np.frombuffer(pcm,dtype=np.float32).copy(),language="en",word_timestamps=True,beam_size=5,initial_prompt=" ".join(lines))
heard=[w for s in segments for w in s.words]
if not heard: raise RuntimeError("No speech timestamps")
import re
norm=lambda s: re.sub(r"[^a-z0-9]","",s.lower())
expected=" ".join(lines).split()
matcher=difflib.SequenceMatcher(None,[norm(w) for w in expected],[norm(w.word) for w in heard],autojunk=False)
anchors={0:0.0,len(expected):duration}
for tag,a,b,c,d in matcher.get_opcodes():
    if tag=="equal":
        for k in range(b-a): anchors[a+k]=heard[c+k].start
    elif b>a and d>c:
        anchors[a]=heard[c].start
        anchors[b]=heard[d-1].end
if matcher.ratio()<0.65: raise RuntimeError("Speech alignment confidence too low")
keys=sorted(anchors)
times=[]
for i in range(len(expected)+1):
    lo=max(k for k in keys if k<=i); hi=min(k for k in keys if k>=i)
    t=anchors[lo] if lo==hi else anchors[lo]+(anchors[hi]-anchors[lo])*(i-lo)/(hi-lo)
    times.append(max(times[-1] if times else 0,min(duration,t)))
times[0]=0; times[-1]=duration
scene_cues=[]; offset=0
for line in lines:
    words=line.split(); cues=[]
    for j in range(0,len(words),5):
        end=min(j+5,len(words))
        cues.append((" ".join(words[j:end]),times[offset+end]-times[offset+j]))
    scene_cues.append(cues); offset+=len(words)
font="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
total=sum(len(x.split()) for x in lines)
clips=[]; elapsed=0; captions=[]
def ts(t):
    m=round(t*1000); return f"{m//3600000:02}:{m//60000%60:02}:{m//1000%60:02},{m%1000:03}"
for i,line in enumerate(lines):
    photo=get_photo(i)
    if photo is None: raise RuntimeError("No usable image for scene "+str(i+1))
    im=ImageOps.fit(photo,(1080,1920),method=Image.Resampling.LANCZOS)
    d=ImageDraw.Draw(im)
    d.text((65,110),"BEYOND BELIEF",font=ImageFont.truetype(font,38),fill="white",stroke_width=2,stroke_fill="black")
    if i==0:
        overlay=Image.new("RGBA",im.size,(0,0,0,0))
        od=ImageDraw.Draw(overlay)
        od.rectangle((0,490,1080,1080),fill=(0,0,0,145))
        im=Image.alpha_composite(im.convert("RGBA"),overlay).convert("RGB")
        d=ImageDraw.Draw(im)
        for j,t in enumerate(["THE WILDEST","OLYMPIC","MARATHON"]):
            d.text((540,570+j*110),t,font=ImageFont.truetype(font,82 if j<2 else 70),fill="white",anchor="mt",stroke_width=2,stroke_fill="black")
        d.text((540,950),"A CAR. POISON. AN OLYMPIC MEDAL.",font=ImageFont.truetype(font,43),fill="#f5ce69",anchor="mt",stroke_width=1,stroke_fill="black")
    bg=O/f"full{i}.png"; im.save(bg)
    tokens=line.split(); n=len(tokens); dur=sum(t for _,t in scene_cues[i])
    frames=max(1,round((elapsed+dur)*30)-round(elapsed*30))
    clip=O/f"full{i}.mp4"
    run("ffmpeg","-y","-i",str(bg),"-vf",f"scale=2160:3840,zoompan=z='1.015+0.00035*on':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s=1080x1920:fps=30","-frames:v",str(frames),"-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p",str(clip))
    clips.append(clip.name)
    cursor=elapsed
    for phrase,seconds in scene_cues[i]:
        captions.append(f"{len(captions)+1}\n{ts(cursor)} --> {ts(cursor+seconds)}\n{phrase}")
        cursor+=seconds
    elapsed+=dur
(O/"concat.txt").write_text("\n".join("file '"+x+"'" for x in clips))
(O/"captions.srt").write_text("\n\n".join(captions)+"\n")
run("ffmpeg","-y","-f","concat","-safe","0","-i",str(O/"concat.txt"),"-i",str(wav),"-vf","subtitles=output/captions.srt:force_style='FontName=DejaVu Sans,FontSize=17,Bold=1,Outline=3,Shadow=1,MarginV=100,Alignment=2'","-af","volume=0.8,highpass=f=65,acompressor=threshold=0.1:ratio=2,alimiter=limit=0.9","-c:v","libx264","-preset","veryfast","-c:a","aac","-b:a","128k","-movflags","+faststart","-shortest",str(O/"beyond-belief-v4.mp4"))
