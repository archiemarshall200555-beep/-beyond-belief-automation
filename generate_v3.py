import subprocess, pathlib, wave, math
from PIL import Image, ImageDraw, ImageFont, ImageOps
from commons_media import get_photo
O=pathlib.Path("output"); O.mkdir(exist_ok=True)
def run(*a): subprocess.run(a,check=True)
scenes=[
("NO AIRPORT","Imagine living on an island with no airport. Your only way home is across the ocean."),
("SOUTH ATLANTIC","Tristan da Cunha lies in the South Atlantic, thousands of kilometres from major cities."),
("1961","In 1961, a volcanic eruption forced the island community to evacuate to Britain."),
("THE RETURN","But most residents chose to return to their remote island home."),
("WOULD YOU LIVE HERE?","Could you live somewhere this isolated? Follow Beyond Belief for more true stories.")]
font="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def f(n): return ImageFont.truetype(font,n)
def center(d,t,y,n,c): d.text((540,y),t,font=f(n),fill=c,anchor="mt")
clips=[]
for i,(heading,words) in enumerate(scenes):
    wav=O/f"v{i}.wav"
    subprocess.run(["piper","--model","voice.onnx","--output_file",str(wav)],input=words,text=True,check=True)
    with wave.open(str(wav)) as w: dur=w.getnframes()/w.getframerate()
    im=Image.new("RGB",(1080,1920)); d=ImageDraw.Draw(im)
    for y in range(1920):
        k=y/1920; d.line((0,y,1080,y),fill=(int(9+12*k),int(24+32*k),int(40+39*k)))
    for x in range(60,1080,100): d.line((x,390,x,1450),fill=(30,60,76),width=2)
    for y in range(390,1450,100): d.line((60,y,1020,y),fill=(30,60,76),width=2)
    center(d,"B E Y O N D   B E L I E F",170,32,"#e5bc79")
    center(d,heading,300,62,"white")
    # Stylised schematic, not a geographic map.
    for r in (310,240,170): d.ellipse((540-r,870-r,540+r,870+r),outline="#37677a",width=3)
    d.polygon([(365,1000),(460,875),(510,895),(570,730),(650,860),(725,1000)],fill="#496c70")
    d.polygon([(510,895),(570,730),(615,810),(580,790),(550,845)],fill="#b5c3bc")
    d.ellipse((525,855,555,885),fill="#e5bc79")
    center(d,"TRISTAN DA CUNHA",1200,39,"#e5bc79")
    center(d,"SCHEMATIC ILLUSTRATION",1260,23,"#b0c4cd")
    photo=get_photo(i)
    if photo is not None:
        photo=ImageOps.fit(photo,(960,1000))
        im.paste(photo,(60,380))
        d=ImageDraw.Draw(im)
        d.rectangle((60,1320,1020,1380),fill="#102638")
        center(d,"TRISTAN DA CUNHA | LOCATION IMAGE",1330,26,"white")
    im.save(O/f"bg{i}.png")
    tokens=words.split(); groups=[tokens[j:j+5] for j in range(0,len(tokens),5)]
    srt=O/f"sub{i}.srt"
    def ts(t):
        ms=round(t*1000); return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"
    srt.write_text("\n\n".join(f"{j+1}\n{ts(j*dur/len(groups))} --> {ts((j+1)*dur/len(groups))}\n{' '.join(g)}" for j,g in enumerate(groups))+"\n")
    clip=O/f"v2clip{i}.mp4"
    vf=f"scale=1200:2134,zoompan=z='min(1.10,1+on*0.0005)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=25,subtitles={srt}:force_style='FontName=DejaVu Sans,FontSize=15,Bold=1,Outline=2,MarginV=95,Alignment=2'"
    run("ffmpeg","-y","-loop","1","-framerate","25","-i",str(O/f"bg{i}.png"),"-i",str(wav),"-vf",vf,"-t",str(dur),"-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac",str(clip))
    clips.append(clip.name)
(O/"v2concat.txt").write_text("\n".join("file '"+c+"'" for c in clips))
run("ffmpeg","-y","-f","concat","-safe","0","-i",str(O/"v2concat.txt"),"-c","copy",str(O/"beyond-belief-v3.mp4"))
