"""AlphabetAZ: rendered PNG frames + a speech bubble above Vivian's head naming the letter -> 1280x720 30 fps MP4.
Plain Python (Pillow + ffmpeg), run outside the editor:
    python -I alphabetaz_compose.py <png dir> <out.mp4> [trim_frames=8] [--sheet <contact.png>]
Inputs next to this script: alphabetaz_signs.json (letter times, bake seconds) and alphabetaz_head.json (her head's top
in output pixels per sequence frame, from StudioCam). The bubble pops in (fade + small scale-up) as she starts to blend
into a letter, floats gently over her head while she signs and holds it, and fades as she returns to the neutral stance,
so it is gone during each 1 s gap. Plan: Docs/plans/10_alphabet_az_plan_2026-12-18.md."""
import json, math, os, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FF = 'C:/Users/saran/AppData/Local/Microsoft/WinGet/Links/ffmpeg.exe'
W, H, FPS = 1280, 720, 30
FONT_BIG = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 92)
FONT_SMALL = ImageFont.truetype('C:/Windows/Fonts/seguisb.ttf', 24)
INK, INK2 = (24, 32, 48, 255), (96, 106, 126, 255)
PAPER = (255, 255, 255, 244)
FADE_IN, FADE_OUT = 0.30, 0.30     # s
GAP_ABOVE = 14                     # px between the tail's tip and the top of her head
FLOAT, FLOAT_PERIOD = 4.0, 2.6     # px, s: the gentle bob
SMOOTH = 0.5                       # s: Gaussian sigma of the head track (no jitter)


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def bubble(label):
    """The bubble as an RGBA image and the tail tip's position in it."""
    letter, variant = label[0], label[2:].replace('_', ' ')
    big = FONT_BIG.getbbox(letter)
    bw, bh = big[2] - big[0], big[3] - big[1]
    sw, sh = 0, 0
    if variant:
        small = FONT_SMALL.getbbox(variant)
        sw, sh = small[2] - small[0], small[3] - small[1]
    pad, tail_h, shadow = 22, 20, 14
    w = max(124, bw + 2 * pad + 20, sw + 2 * pad)
    h = bh + 2 * pad + (sh + 10 if variant else 0)
    img = Image.new('RGBA', (w + 2 * shadow, h + tail_h + 2 * shadow), (0, 0, 0, 0))
    x0, y0 = shadow, shadow
    cx = x0 + w / 2
    tail = [(cx - 15, y0 + h - 2), (cx + 15, y0 + h - 2), (cx, y0 + h + tail_h)]
    # Soft shadow under the whole shape.
    sh_img = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(sh_img)
    d.rounded_rectangle((x0, y0 + 5, x0 + w, y0 + h + 5), radius=30, fill=(0, 0, 0, 110))
    d.polygon([(x, y + 5) for x, y in tail], fill=(0, 0, 0, 110))
    img = Image.alpha_composite(img, sh_img.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=30, fill=PAPER)
    d.polygon(tail, fill=PAPER)
    d.text((cx - bw / 2 - big[0], y0 + pad - big[1]), letter, font=FONT_BIG, fill=INK)
    if variant:
        d.text((cx - sw / 2 - small[0], y0 + pad + bh + 10 - small[1]), variant, font=FONT_SMALL, fill=INK2)
    return img, (cx, y0 + h + tail_h)


def smooth(track, sigma):
    """Gaussian-smoothed list of (x, y)."""
    r = int(3 * sigma)
    k = [math.exp(-0.5 * (i / sigma) ** 2) for i in range(-r, r + 1)]
    out = []
    n = len(track)
    for i in range(n):
        sx = sy = sw = 0.0
        for j, kk in zip(range(i - r, i + r + 1), k):
            x, y = track[min(max(j, 0), n - 1)]
            sx += kk * x; sy += kk * y; sw += kk
        out.append((sx / sw, sy / sw))
    return out


def frames_in(src):
    """{frame number: path} of the MRQ PNGs."""
    out = {}
    for f in os.listdir(src):
        m = re.match(r'.*_(\d+)\.png$', f)
        if m:
            out[int(m.group(1))] = os.path.join(src, f)
    return out


def main(argv):
    sheet = None
    if '--sheet' in argv:
        i = argv.index('--sheet')
        sheet = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    src, out = argv[0], argv[1]
    trim = int(argv[2]) if len(argv) > 2 else 8
    info = json.load(open(os.path.join(HERE, 'alphabetaz_signs.json')))
    head = json.load(open(os.path.join(HERE, 'alphabetaz_head.json')))
    track = smooth([tuple(p) for p in head['top']], SMOOTH * FPS)
    signs = info['signs']
    bubbles = {s[0]: bubble(s[0]) for s in signs}
    files = frames_in(src)
    first, last = min(files), max(files)
    seq0 = head.get('first_frame', 0)
    cmd = [FF, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS),
           '-i', '-', '-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-r', str(FPS),
           '-movflags', '+faststart', out]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    prev, missing, shots = None, 0, {}
    want = {int(round(((s[2] + s[3]) / 2) * FPS)): s[0] for s in signs}       # middle of each formed letter
    for n in range(first + trim, last + 1):
        path = files.get(n)
        if path is None:
            missing += 1
            path = prev
        prev = path
        frame = Image.open(path).convert('RGBA')
        if frame.size != (W, H):
            frame = frame.resize((W, H), Image.LANCZOS)
        t = n / FPS                                                         # sequence seconds (frame 0 = 0 s)
        for label, t_in, t0, t1, t_out in signs:
            if t_in <= t <= t_out:
                a_in = ease_out((t - t_in) / FADE_IN)
                a_out = ease_out((t_out - t) / FADE_OUT)
                alpha = min(a_in, a_out)
                scale = 0.82 + 0.18 * a_in - 0.06 * (1 - a_out)
                img, (tx, ty) = bubbles[label]
                if scale != 1.0:
                    img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.LANCZOS)
                    tx, ty = tx * scale, ty * scale
                if alpha < 1.0:
                    img.putalpha(img.getchannel('A').point(lambda v, a=alpha: int(v * a)))
                hx, hy = track[min(max(n - seq0, 0), len(track) - 1)]
                bob = FLOAT * math.sin(2 * math.pi * t / FLOAT_PERIOD)
                rise = 10 * (1 - a_in)
                x = int(round(hx - tx))
                y = int(round(hy - GAP_ABOVE - ty + bob + rise))
                frame.alpha_composite(img, (max(0, min(W - img.width, x)), max(0, y)))
                break
        if n in want:
            shots[want[n]] = frame.convert('RGB').crop((320, 0, 960, 720)).resize((256, 288), Image.LANCZOS)
        enc.stdin.write(frame.convert('RGB').tobytes())
    enc.stdin.close()
    if enc.wait():
        raise SystemExit('ffmpeg failed')
    print('wrote %s: frames %d-%d, %d missing frames filled' % (out, first + trim, last, missing))
    if sheet and shots:
        cols = 7
        rows = (len(shots) + cols - 1) // cols
        cs = Image.new('RGB', (cols * 256, rows * 288), (20, 20, 20))
        for i, s in enumerate(signs):
            if s[0] in shots:
                cs.paste(shots[s[0]], ((i % cols) * 256, (i // cols) * 288))
        cs.save(sheet)
        print('contact sheet', sheet)


if __name__ == '__main__':
    main(sys.argv[1:])
