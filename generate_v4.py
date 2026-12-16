import subprocess as sp, pathlib, wave, math
from PIL import Image, ImageOps, ImageDraw, ImageFont
from commons_media import get_photo
O=pathlib.Path("output"); O.mkdir(exist_ok=True)
def run(*a): sp.run(a,check=True)
lines=["Imagine living somewhere so remote that your only way home is by sea.","This is Tristan da Cunha, a tiny community in the middle of the South Atlantic.","In nineteen sixty-one, a volcanic eruption forced the islanders to leave their homes and travel to Britain.","But despite the comforts of modern life, most of them chose to go back.","Would you give up life on the mainland to live somewhere like this?"]
wav=O/"narration.wav"
sp.run(["piper","--model","voice.onnx","--output_file",str(wav)],input=" ".join(lines),text=True,check=True)
with wave.open(str(wav)) as w: duration=w.getnframes()/w.getframerate()
font="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
total=sum(len(x.split()) for x in lines)
clips=[]; elapsed=0; captions=[]
def ts(t):
    m=round(t*1000); return f"{m//3600000:02}:{m//60000%60:02}:{m//1000%60:02},{m%1000:03}"
for i,line in enumerate(lines):
    photo=get_photo([1,0,2,3,4][i])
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
        for j,t in enumerate(["THE WORLD'S","MOST REMOTE","INHABITED ISLAND"]):
            d.text((540,570+j*110),t,font=ImageFont.truetype(font,82 if j<2 else 70),fill="white",anchor="mt",stroke_width=2,stroke_fill="black")
        d.text((540,950),"NO AIRPORT. NO EASY WAY HOME.",font=ImageFont.truetype(font,43),fill="#f5ce69",anchor="mt",stroke_width=1,stroke_fill="black")
    bg=O/f"full{i}.png"; im.save(bg)
    tokens=line.split(); n=len(tokens); dur=duration*n/total
    frames=max(1,round((elapsed+dur)*30)-round(elapsed*30))
    clip=O/f"full{i}.mp4"
    run("ffmpeg","-y","-i",str(bg),"-vf",f"scale=2160:3840,zoompan=z='1.015+0.00035*on':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s=1080x1920:fps=30","-frames:v",str(frames),"-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p",str(clip))
    clips.append(clip.name)
    for j in range(0,n,4):
        captions.append(f"{len(captions)+1}\n{ts(elapsed+dur*j/n)} --> {ts(elapsed+dur*min(j+4,n)/n)}\n{' '.join(tokens[j:j+4])}")
    elapsed+=dur
(O/"concat.txt").write_text("\n".join("file '"+x+"'" for x in clips))
(O/"captions.srt").write_text("\n\n".join(captions)+"\n")
run("ffmpeg","-y","-f","concat","-safe","0","-i",str(O/"concat.txt"),"-i",str(wav),"-vf","subtitles=output/captions.srt:force_style='FontName=DejaVu Sans,FontSize=17,Bold=1,Outline=3,Shadow=1,MarginV=100,Alignment=2'","-af","highpass=f=65,acompressor=threshold=0.1:ratio=2,alimiter=limit=0.9","-c:v","libx264","-preset","veryfast","-c:a","aac","-b:a","128k","-movflags","+faststart","-shortest",str(O/"beyond-belief-v4.mp4"))
