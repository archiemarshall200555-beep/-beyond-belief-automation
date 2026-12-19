import subprocess as sp, pathlib, wave, math
from PIL import Image, ImageOps, ImageDraw, ImageFont
import urllib.request, urllib.parse, json, io, hashlib, html, re, time, urllib.error
scenes=[["In nineteen forty-three, British intelligence planned an extraordinary deception.","Winston Churchill during the Second World War in the United Kingdom H4963.jpg","Britain at war"],["The Allies were preparing their next major Mediterranean offensive.","The Campaign in Sicily 1943 CNA1075.jpg","Allied commanders"],["After the North African campaign, Sicily was the obvious target.","Tunisia20Aprto13May1943.jpg","North Africa, 1943"],["Britain wanted Germany to expect an invasion of Greece and Sardinia instead.",None,"THE DECEPTION|GREECE + SARDINIA|ACTUAL TARGET: SICILY"],["A Welshman named Glyndwr Michael became central to the plan after his death.",None,"GLYNDWR MICHAEL|A Welshman in London|1909–1943"],["Intelligence officers Ewen Montagu and Charles Cholmondeley created a fictional officer.","Charles Cholmondeley and Ewen Montagu.jpg","The planners"],["His new identity was Major William Martin of the Royal Marines.","Major Martin.jpg","The fabricated identity"],["A photograph of his supposed fiancée made the identity feel real.","UK National Archives - WO 1065921.jpg","The photograph of Pam"],["The deception centred on documents suggesting a different invasion plan.",None,"FALSE DOCUMENTS|A misleading invasion plan"],["The Royal Navy submarine HMS Seraph carried him towards Spain.","The officers of HM Submarine SERAPH on her return to Portsmouth after operations in the Mediterranean, 24 December 1943. A21112.jpg","HMS Seraph crew, later in 1943"],["A fisherman found him near Huelva in April nineteen forty-three.","Flecha de El Rompido, Huelva.jpg","Huelva coast, modern view"],["Spain was neutral, but German intelligence had contacts there.",None,"NEUTRAL SPAIN|German intelligence contacts"],["The documents reached German intelligence, and the deception was believed.",None,"THE DECEPTION WORKED|German intelligence accepted the story"],["British codebreakers found evidence that Germany was taking the bait.","Dorothy Du Boisson.jpg","Wartime codebreaking context"],["Germany reinforced Greece and Sardinia, diverting attention from Sicily.","Cagliari air base being bombed3 1943.jpg","Sardinia, wartime context"],["In July, Allied troops landed in Sicily, helped by the deception.","The Campaign in Sicily 1943 NA4186.jpg","Operation Husky landings"],["In nineteen ninety-seven, his real name was added to his grave.",None,"GLYNDWR MICHAEL|Remembered by his real name|1997"]]
lines=[x[0] for x in scenes]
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
def get_photo(i):
    title= scenes[i][1]
    label=scenes[i][2]
    if title is None:
        # Original explanatory graphic, not a fabricated archive photograph.
        im=Image.new("RGB",(1080,1920),"#10202a")
        d=ImageDraw.Draw(im)
        for y in range(0,1920,4):
            shade=int(15+20*y/1920)
            d.rectangle((0,y,1080,y+4),fill=(shade,shade+12,shade+20))
        d.rounded_rectangle((75,390,1005,1450),radius=30,outline="#c8a96b",width=5)
        d.line((125,510,955,510),fill="#c8a96b",width=4)
        d.text((540,455),"EXPLANATORY GRAPHIC",font=ImageFont.truetype(font,35),anchor="mm",fill="#c8a96b")
        for j,t in enumerate(label.split("|")):
            size=65 if j==0 else 49
            ft=ImageFont.truetype(font,size)
            while d.textlength(t,font=ft)>850:
                size-=2; ft=ImageFont.truetype(font,size)
            d.text((540,730+j*155),t,font=ft,anchor="mm",fill="white")
        title="Original graphic: "+label
        digest=hashlib.sha256(im.tobytes()).hexdigest()
        author="Beyond Belief"; lic="Original"; source="Original explanatory graphic"; license_url=""
    else:
        params={"action":"query","format":"json","titles":"File:"+title,"prop":"imageinfo","iiprop":"url|extmetadata|size","iiurlwidth":1600}
        data=json.loads(fetch("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(params)))
        pages=list(data.get("query",{}).get("pages",{}).values())
        if len(pages)!=1 or not pages[0].get("imageinfo"): raise RuntimeError("Missing curated visual: "+title)
        p=pages[0]; a=p["imageinfo"][0]; m=a.get("extmetadata",{})
        lic=clean(m.get("LicenseShortName",{}).get("value",""))
        author=clean(m.get("Artist",{}).get("value",""))
        if not (lic in ("Public domain","CC0","CC0 1.0","PDM") or re.fullmatch(r"CC BY (?:2\.0|2\.5|3\.0|4\.0)",lic)): raise RuntimeError("Unsupported license: "+title+" "+lic)
        if clean(m.get("Restrictions",{}).get("value","")): raise RuntimeError("Restricted visual: "+title)
        if lic.startswith("CC BY") and not author: raise RuntimeError("Missing author: "+title)
        raw=fetch(a.get("thumburl") or a["url"])
        digest=hashlib.sha256(raw).hexdigest()
        im=Image.open(io.BytesIO(raw)).convert("RGB")
        source=a.get("descriptionurl","https://commons.wikimedia.org/wiki/"+urllib.parse.quote(p["title"].replace(" ","_")))
        license_url=clean(m.get("LicenseUrl",{}).get("value",""))
        if lic.startswith("CC BY") and not license_url: raise RuntimeError("Missing license URL: "+title)
    if title in used or digest in hashes: raise RuntimeError("Repeated visual: "+title)
    used.add(title); hashes.add(digest)
    credits[i]=(author or "Public domain",lic)
    with (O/"image-credits.txt").open("a") as f: f.write(f"Scene {i+1}: {title} | {source} | {author} | {lic} | {license_url} | {label}; adapted for vertical display\n")
    print("Selected",i+1,title,lic,flush=True)
    return im
O=pathlib.Path("output"); O.mkdir(exist_ok=True)
def run(*a): sp.run(a,check=True)
(O/"image-credits.txt").write_text("Historical and contextual archive imagery; not every image depicts the exact event.\nSources: https://www.plymouth.ac.uk/discover/what-was-operation-mincemeat ; https://www.nationalww2museum.org/war/articles/secret-agents-secret-armies-operation-mincemeat\n")
wav=O/"narration.wav"
# Continuous narration; align captions against the actual recorded speech.
import sys, difflib
run(sys.executable,"-m","pip","install","faster-whisper")
sp.run(["piper","--model","voice.onnx","--output_file",str(wav)],input=" ".join(lines),text=True,check=True)
with wave.open(str(wav)) as w: duration=w.getnframes()/w.getframerate()
if duration>89:
    speed=duration/87
    if speed>1.15: raise RuntimeError('Narration too long; shorten script rather than rushing speech')
    adjusted=O/'adjusted.wav'
    run('ffmpeg','-y','-i',str(wav),'-af',f'atempo={speed}',str(adjusted))
    adjusted.replace(wav)
    with wave.open(str(wav)) as w: duration=w.getnframes()/w.getframerate()
if not 60<=duration<=90: raise RuntimeError(f'Narration duration out of range: {duration}')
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
print('Speech alignment ratio',matcher.ratio(),flush=True)
if matcher.ratio()<0.75: raise RuntimeError("Speech alignment confidence too low")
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
    from PIL import ImageFilter
    if scenes[i][1] is None:
        im=photo.copy()
    else:
        im=ImageOps.fit(photo,(1080,1920),method=Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(35))
        im=Image.blend(im,Image.new('RGB',im.size,'#101820'),0.38)
        inset=ImageOps.contain(photo,(1020,1360),method=Image.Resampling.LANCZOS)
        im.paste(inset,((1080-inset.width)//2,(1920-inset.height)//2))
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
    d.text((45,1650),credit+" / adapted",font=ImageFont.truetype(font,25),fill="white",stroke_width=2,stroke_fill="black")
    if scenes[i][1] is not None:
        d.text((540,1585),scenes[i][2],font=ImageFont.truetype(font,34),anchor='mm',fill='white',stroke_width=2,stroke_fill='black')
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
assert len(used)==len(hashes)==len(lines), "Distinct visual count failed"
scene_lengths=[sum(t for _,t in cues) for cues in scene_cues]
assert all(t>0 for cues in scene_cues for _,t in cues), "Nonpositive caption cue"
assert 10<=len(lines)*60/duration<=15, "Visual density outside target"
assert 4<=duration/len(lines)<=6, "Average scene duration outside target"
assert all(2.5<=t<=8 for t in scene_lengths), "Individual scene timing outside narration-boundary tolerance"
(O/"concat.txt").write_text("\n".join("file '"+x+"'" for x in clips))
(O/"captions.srt").write_text("\n\n".join(captions)+"\n")
run("ffmpeg","-y","-f","concat","-safe","0","-i",str(O/"concat.txt"),"-i",str(wav),"-vf","subtitles=output/captions.srt:force_style='FontName=DejaVu Sans,FontSize=17,Bold=1,Outline=3,Shadow=1,MarginV=100,Alignment=2'","-af","volume=0.8,highpass=f=65,acompressor=threshold=0.1:ratio=2,alimiter=limit=0.9","-c:v","libx264","-preset","fast","-crf","21","-c:a","aac","-b:a","128k","-movflags","+faststart","-shortest",str(O/"beyond-belief-v4.mp4"))

# Machine QA: verify the actual exported file, not just the script.
video=O/"beyond-belief-v4.mp4"
probe=json.loads(sp.check_output(["ffprobe","-v","error","-show_format","-show_streams","-of","json",str(video)]))
v=next(x for x in probe["streams"] if x["codec_type"]=="video")
a=next(x for x in probe["streams"] if x["codec_type"]=="audio")
actual=float(probe["format"]["duration"])
assert (v["width"],v["height"])==(1080,1920)
assert 60<=actual<=90 and abs(actual-duration)<0.25
assert abs(float(v["duration"])-float(a["duration"]))<0.25
assert video.stat().st_size>100000
run("ffmpeg","-v","error","-xerror","-i",str(video),"-f","null","-")
report={"technical_qa":"pass","editorial_playback":"not independently verified","topic":"Operation Mincemeat","duration_seconds":actual,"resolution":[v["width"],v["height"]],"distinct_visuals":len(used),"archive_visuals":sum(x[1] is not None for x in scenes),"original_graphics":sum(x[1] is None for x in scenes),"scene_seconds":scene_lengths,"average_scene_seconds":duration/len(lines),"speech_alignment_ratio":matcher.ratio(),"caption_cues":len(captions),"full_decode":"pass","video_sha256":hashlib.sha256(video.read_bytes()).hexdigest(),"credits":"image-credits.txt","music":"none; narration only"}
(O/"qa.json").write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2),flush=True)
