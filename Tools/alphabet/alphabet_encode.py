"""Encode a sign take's PNG frames -> 720p30 MP4 with a caption per sign (plain Python, outside the editor).
Usage: python -I alphabet_encode.py <signs.json> <png dir> <out.mp4> [trim_frames=8]
signs.json: {'signs': [[label, blend-in start, formed start, formed end, back-to-neutral], ...]} in bake seconds
(isl_signs.sign_clips). Label 'I_rokoko' shows a big 'I' with 'rokoko' small underneath; 'A' just 'A'.
The caption fades in as she starts blending into the sign and out once she is back in the neutral stance,
so it is empty in the gaps. Times are shifted by the trimmed (hair-settle) frames."""
import json, os, subprocess, sys

FF = 'C:/Users/saran/AppData/Local/Microsoft/WinGet/Links/ffmpeg.exe'
FONT = 'C\\:/Windows/Fonts/segoeuib.ttf'
FONT_SMALL = 'C\\:/Windows/Fonts/seguisb.ttf'
FADE = 0.25
FPS = 30
CX, CY = 300, 340          # caption centre: the empty space left of Vivian

signs_json, src, out = sys.argv[1], sys.argv[2], sys.argv[3]
trim = int(sys.argv[4]) if len(sys.argv) > 4 else 8
info = json.load(open(signs_json))
off = trim / FPS


def alpha(a, b):
    return ("if(lt(t\\,{a})\\,0\\,if(lt(t\\,{a1})\\,(t-{a})/{f}\\,if(lt(t\\,{b1})\\,1\\,if(lt(t\\,{b})\\,({b}-t)/{f}\\,0))))"
            .format(a=round(a, 3), a1=round(a + FADE, 3), b1=round(b - FADE, 3), b=round(b, 3), f=FADE))


parts = ['scale=1280:720']
for label, t_in, t0, t1h, t_out in info['signs']:
    a, b = t_in - off, t_out - off
    letter, _, variant = label.partition('_')
    common = "enable='between(t\\,{a}\\,{b})':alpha='{al}':shadowcolor=black@0.55".format(
        a=round(a, 3), b=round(b, 3), al=alpha(a, b))
    parts.append("drawtext=fontfile='{font}':text='{t}':fontsize=200:fontcolor=white:shadowx=4:shadowy=4:"
                 "x={cx}-text_w/2:y={cy}-text_h/2:{c}".format(font=FONT, t=letter, cx=CX, cy=CY, c=common))
    if variant:
        parts.append("drawtext=fontfile='{font}':text='{t}':fontsize=40:fontcolor=0xD8DEE9:shadowx=2:shadowy=2:"
                     "x={cx}-text_w/2:y={y}:{c}".format(font=FONT_SMALL, t=variant.replace('_', ' '), cx=CX,
                                                        y=CY + 120, c=common))
graph = ','.join(parts)
gfile = os.path.splitext(out)[0] + '_captions.txt'
gfile = os.path.join(os.path.dirname(os.path.abspath(signs_json)), os.path.basename(gfile))
open(gfile, 'w', encoding='utf-8').write(graph)
name = os.path.basename(os.path.normpath(src))
cmd = [FF, '-v', 'error', '-y', '-framerate', str(FPS), '-start_number', str(trim),
       '-i', os.path.join(src, name + '_%04d.png'), '-/vf', gfile,
       '-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-r', str(FPS), '-an', out]
subprocess.run(cmd, check=True)
print('wrote', out)
