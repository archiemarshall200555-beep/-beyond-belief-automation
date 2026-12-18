import subprocess as sp, pathlib, wave, math
from PIL import Image, ImageOps, ImageDraw, ImageFont
import urllib.request, urllib.parse, json, io, hashlib, html, re, time, urllib.error
scenes=[["In 1943, British intelligence recruited a man who was already dead.","Operation Mincemeat"],["The mission was to fool Hitler about the Allies' next invasion.","World War II Allied intelligence 1943"],["After North Africa, Sicily was the obvious target. Almost too obvious.","Allied campaign Tunisia 1943"],["So British planners wanted Germany looking towards Greece and Sardinia instead.","Mediterranean map Sicily Greece Sardinia"],["Their unlikely recruit was Glyndwr Michael, a Welshman who had died in London.","Glyndwr Michael"],["Intelligence officers Ewen Montagu and Charles Cholmondeley invented an entirely new identity.","Ewen Montagu Charles Cholmondeley"],["He became Major William Martin, a fictional officer of the Royal Marines.","William Martin Operation Mincemeat identity card"],["They gave him personal belongings, including a photograph of his supposed fiancée.","Operation Mincemeat Pam photograph"],["Even his private correspondence helped make this imaginary officer seem real.","Operation Mincemeat letters"],["The important part was a briefcase containing deliberately misleading military documents.","Operation Mincemeat documents"],["The submarine HMS Seraph carried the body to the coast of Spain.","HMS Seraph submarine"],["A fisherman discovered him near Huelva in April nineteen forty-three.","Huelva Spain coast"],["Spain was officially neutral, but German intelligence had contacts there.","Huelva Spain 1940s"],["The documents reached German intelligence, exactly as the British had hoped.","German intelligence World War II documents"],["When the papers came back, investigators found signs they had been opened.","World War II military correspondence"],["British codebreakers also picked up evidence that Germany was taking the bait.","Bletchley Park codebreaking"],["Hitler ordered reinforcements towards Greece and Sardinia rather than concentrating on Sicily.","Sardinia World War II 1943"],["In July, Allied forces landed in Sicily. The deception helped preserve surprise.","Operation Husky Sicily landing 1943"],["For decades, the real identity of Major Martin remained largely unknown.","Glyndwr Michael grave Huelva"],["In nineteen ninety-seven, his real name was added to his grave. A forgotten man, remembered for an extraordinary mission.","Glyndwr Michael memorial Aberbargoed"]]
lines=[x[0] for x in scenes]
fallback=["Operation Mincemeat","British intelligence Second World War","Allied invasion Sicily 1943","HMS Seraph submarine","Huelva Spain","Bletchley Park","Operation Husky Sicily"]
used=set()
hashes=set()
credits={}
pools={}
def fetch(url):
    cache=pathlib.Path("output/cache"); cache.mkdir(parents=True,exist_ok=True)
    target=cache/hashlib.sha256(url.encode()).hexdigest()
    if target.exists(): return target.read_bytes()
    for attempt in range(3):
        try:
            req=urllib.request.Request(url,headers={"User-Agent":"BeyondBelief/1.0 historical documentary (https://github.com/archiemarshall200555-beep/-beyond-belief-automation)"})
            with urllib.request.urlopen(req,timeout=15) as f: data=f.read(18000000)
            target.write_bytes(data)
            return data
        except (urllib.error.URLError,TimeoutError) as e:
            if attempt==2: raise
            time.sleep(3*(attempt+1))
def clean(s):
    return html.unescape(re.sub(r"<[^>]+>","",s)).strip().replace("\n"," ")
def pool(q):
    if q not in pools:
        params={"action":"query","format":"json","generator":"search","gsrsearch":q+" filetype:bitmap","gsrnamespace":6,"gsrlimit":18,"prop":"imageinfo","iiprop":"url|extmetadata|size","iiurlwidth":1200}
        try:
            data=json.loads(fetch("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(params)))
            pools[q]=sorted(data.get("query",{}).get("pages",{}).values(),key=lambda p:p.get("index",999))
        except Exception as e:
            print("Search failed",q,str(e),flush=True); pools[q]=[]
    return pools[q]
def get_photo(i):
    for q in [scenes[i][1]]+fallback:
        for p in pool(q):
            title=p.get("title","")
            if title in used: continue
            a=p.get("imageinfo",[{}])[0]; m=a.get("extmetadata",{})
            lic=clean(m.get("LicenseShortName",{}).get("value",""))
            author=clean(m.get("Artist",{}).get("value",""))
            if not (lic in ("Public domain","CC0","CC0 1.0","PDM") or re.fullmatch(r"CC BY (?:2\\.0|2\\.5|3\\.0|4\\.0)",lic)): continue
            if clean(m.get("Restrictions",{}).get("value","")): continue
            if lic.startswith("CC BY") and not author: continue
            if a.get("width",0)<500 or a.get("height",0)<350: continue
            url=a.get("thumburl") or a.get("url")
            if not url: continue
            try:
                raw=fetch(url); digest=hashlib.sha256(raw).hexdigest()
                if digest in hashes: continue
                im=Image.open(io.BytesIO(raw)).convert("RGB")
            except Exception as e:
                print("Image skipped",title,str(e),flush=True); continue
            used.add(title); hashes.add(digest)
            source=a.get("descriptionurl","https://commons.wikimedia.org/wiki/"+urllib.parse.quote(title.replace(" ","_")))
            license_url=clean(m.get("LicenseUrl",{}).get("value",""))
            credits[i]=(author or "Public domain",lic)
            with (O/"image-credits.txt").open("a") as f: f.write(f"Scene {i+1}: {title} | {source} | {author} | {lic} | {license_url} | cropped and animated; contextual imagery\\n".replace("\\n","\n"))
            print("Selected",i+1,title,lic,flush=True)
            return im
    raise RuntimeError("No distinct licensed visual for scene "+str(i+1))
O=pathlib.Path("output"); O.mkdir(exist_ok=True)
def run(*a): sp.run(a,check=True)
(O/"image-credits.txt").write_text("Historical and contextual archive imagery; not every image depicts the exact event.\nSources: https://www.plymouth.ac.uk/discover/what-was-operation-mincemeat ; https://www.nationalww2museum.org/war/articles/secret-agents-secret-armies-operation-mincemeat\n")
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
        for j,t in enumerate(["OPERATION","MINCEMEAT"]):
            d.text((540,570+j*110),t,font=ImageFont.truetype(font,82 if j<2 else 70),fill="white",anchor="mt",stroke_width=2,stroke_fill="black")
        d.text((540,950),"THE MAN WHO NEVER WAS",font=ImageFont.truetype(font,43),fill="#f5ce69",anchor="mt",stroke_width=1,stroke_fill="black")
    d=ImageDraw.Draw(im)
    credit=credits[i][0][:70]+" / "+credits[i][1]
    d.text((45,1650),credit+" / cropped",font=ImageFont.truetype(font,25),fill="white",stroke_width=2,stroke_fill="black")
    bg=O/f"full{i}.png"; im.save(bg)
    tokens=line.split(); n=len(tokens); dur=sum(t for _,t in scene_cues[i])
    frames=max(1,round((elapsed+dur)*30)-round(elapsed*30))
    clip=O/f"full{i}.mp4"
    run("ffmpeg","-y","-i",str(bg),"-vf",f"scale=1440:2560,zoompan=z='1.015+0.00035*on':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s=1080x1920:fps=30","-frames:v",str(frames),"-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p",str(clip))
    clips.append(clip.name)
    cursor=elapsed
    for phrase,seconds in scene_cues[i]:
        captions.append(f"{len(captions)+1}\n{ts(cursor)} --> {ts(cursor+seconds)}\n{phrase}")
        cursor+=seconds
    elapsed+=dur
assert len(used)==len(lines)==20, "Distinct visual count failed"
(O/"concat.txt").write_text("\n".join("file '"+x+"'" for x in clips))
(O/"captions.srt").write_text("\n\n".join(captions)+"\n")
run("ffmpeg","-y","-f","concat","-safe","0","-i",str(O/"concat.txt"),"-i",str(wav),"-vf","subtitles=output/captions.srt:force_style='FontName=DejaVu Sans,FontSize=17,Bold=1,Outline=3,Shadow=1,MarginV=100,Alignment=2'","-af","volume=0.8,highpass=f=65,acompressor=threshold=0.1:ratio=2,alimiter=limit=0.9","-c:v","libx264","-preset","ultrafast","-c:a","aac","-b:a","128k","-movflags","+faststart","-shortest",str(O/"beyond-belief-v4.mp4"))
