import subprocess
from pathlib import Path
import wave
import textwrap

OUT = Path("output")
OUT.mkdir(exist_ok=True)
script = """Imagine living on an island with no airport. Tristan da Cunha is a remote inhabited island in the South Atlantic. Reaching it requires a long sea journey. In 1961, a volcanic eruption forced the community to evacuate to Britain. Most residents later chose to return. Could you imagine living so far from the rest of the world? Follow Beyond Belief for more remarkable true stories."""
sentences = [s.strip() for s in script.split(". ") if s.strip()]
def run(*args):
    subprocess.run(args, check=True)
clips = []
for i, sentence in enumerate(sentences):
    audio = OUT / f"voice{i}.wav"
    run("espeak", "-v", "en-gb", "-s", "145", "-w", str(audio), sentence)
    with wave.open(str(audio)) as w:
        duration = w.getnframes()/w.getframerate()
    caption = OUT / f"caption{i}.txt"
    caption.write_text("\n".join(textwrap.wrap(sentence, 25)))
    clip = OUT / f"clip{i}.mp4"
    vf = f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text=BEYOND BELIEF:fontsize=64:fontcolor=white:x=(w-tw)/2:y=240,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:textfile={caption}:fontsize=62:fontcolor=white:line_spacing=18:x=(w-tw)/2:y=(h-th)/2"
    run("ffmpeg","-y","-f","lavfi","-i","color=c=0x102638:s=1080x1920:r=25","-i",str(audio),"-vf",vf,"-t",str(duration),"-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p","-c:a","aac",str(clip))
    clips.append(clip.name)
manifest = OUT / "concat.txt"
manifest.write_text("\n".join("file '"+c+"'" for c in clips))
run("ffmpeg","-y","-f","concat","-safe","0","-i",str(manifest),"-c","copy",str(OUT/"beyond-belief-test.mp4"))
