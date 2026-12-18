"""Encode NewAlphabets PNG frames -> 720p30 MP4 with a letter caption per sign (plain Python, outside the editor).
Usage: python -I newalphabets_encode.py <png dir> <out.mp4> [trim_frames=8]
Caption: big white letter left of Vivian, fades in as she starts blending into the sign and out once she is back
in the neutral stance. Times come from newalphabets_signs.json (bake seconds), shifted by the trimmed frames."""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FF = 'C:/Users/saran/AppData/Local/Microsoft/WinGet/Links/ffmpeg.exe'
FONT = 'C\\:/Windows/Fonts/segoeuib.ttf'
FADE = 0.25
FPS = 30

src, out = sys.argv[1], sys.argv[2]
trim = int(sys.argv[3]) if len(sys.argv) > 3 else 8
info = json.load(open(os.path.join(HERE, 'newalphabets_signs.json')))
off = trim / FPS

parts = ['scale=1280:720']
for label, t_in, t0, t1h, t_out in info['signs']:
    a, b = t_in - off, t_out - off
    alpha = ("if(lt(t\\,{a})\\,0\\,if(lt(t\\,{a1})\\,(t-{a})/{f}\\,if(lt(t\\,{b1})\\,1\\,if(lt(t\\,{b})\\,({b}-t)/{f}\\,0))))"
             .format(a=round(a, 3), a1=round(a + FADE, 3), b1=round(b - FADE, 3), b=round(b, 3), f=FADE))
    parts.append("drawtext=fontfile='{font}':text='{L}':fontsize=200:fontcolor=white:"
                 "shadowcolor=black@0.55:shadowx=4:shadowy=4:x=300-text_w/2:y=360-text_h/2:"
                 "enable='between(t\\,{a}\\,{b})':alpha='{alpha}'".format(
                     font=FONT, L=label, a=round(a, 3), b=round(b, 3), alpha=alpha))
graph = ','.join(parts)
gfile = os.path.join(HERE, 'newalphabets_captions.txt')
open(gfile, 'w', encoding='utf-8').write(graph)
name = os.path.basename(os.path.normpath(src))
cmd = [FF, '-v', 'error', '-y', '-framerate', str(FPS), '-start_number', str(trim),
       '-i', os.path.join(src, name + '_%04d.png'), '-/vf', gfile,
       '-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-r', str(FPS), '-an', out]
subprocess.run(cmd, check=True)
print('wrote', out)
