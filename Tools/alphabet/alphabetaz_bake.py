"""AlphabetAZ: all 35 alphabet FBXs (Rokoko Studio exports) A-Z, variants after each letter, in one take
(plan: Docs/plans/10_alphabet_az_plan_2026-12-18.md). isl_signs.sign_clips + hand_overlap (wrists only)."""
import importlib, io, json, os, re, sys, time, traceback
import unreal

TAKE = 'AlphabetAZ'
DIR = 'C:/Users/saran/AppData/LocalLow/Rokoko Electronics/Rokoko Studio/Exports'
GAP = 1.0
IDLE_W = 0.7
PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
LOG = os.path.join(PROJ, 'Saved', 'Temp', 'alphabetaz_bake_log.txt')
INFO = os.path.join(PROJ, 'Saved', 'Temp', 'alphabetaz_signs.json')


def items():
    """[(label, path)]: per letter the plain take first, then its variants alphabetically (I_normal, I_rokoko ...)."""
    d = os.path.normpath(DIR)
    out = []
    for f in os.listdir(d):
        m = re.match(r'^([A-Z])(?:_(.+?))?_mixamo\.fbx$', f)
        if m:
            out.append(((m.group(1), m.group(2) or ''), '%s%s' % (m.group(1), '_' + m.group(2) if m.group(2) else ''),
                        os.path.join(d, f).replace('\\', '/')))
    return [(label, path) for _, label, path in sorted(out)]


class _Log(io.TextIOBase):
    def __init__(self):
        self.f = open(LOG, 'w', encoding='utf-8')

    def write(self, s):
        self.f.write(s)
        self.f.flush()
        return len(s)


old = sys.stdout
sys.stdout = _Log()
try:
    import rokoko_take as rt
    import isl_signs as I
    importlib.reload(rt)
    importlib.reload(I)
    t = time.time()
    ITEMS = items()
    print('%d FBXs: %s' % (len(ITEMS), ', '.join(l for l, _ in ITEMS)))
    anim, info = I.sign_clips(TAKE, ITEMS, gap=GAP, idle_weight=IDLE_W, reimport=globals().get('REIMPORT', True))
    for s in info['signs']:
        print('%s: blend in %.2f, formed %.2f-%.2f, back to neutral %.2f s' % s)
    print('length %.2f s; asset %.2f s, %d keys' % (info['length'], anim.get_play_length(),
                                                   unreal.AnimationLibrary.get_num_frames(anim) + 1))
    json.dump(dict(signs=[[str(s[0])] + [float(x) for x in s[1:]] for s in info['signs']],
                   length=float(info['length']), gap=GAP), open(INFO, 'w'), indent=1)
    print('DONE %.0f s' % (time.time() - t))
except Exception:
    print(traceback.format_exc())
    print('FAILED')
finally:
    sys.stdout.f.close()
    sys.stdout = old
