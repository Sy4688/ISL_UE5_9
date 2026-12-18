"""NewAlphabets: NEW ALPHABETS A-H in one take (plan: Saved/Temp/newalphabets_plan_2026-12-18.md).
Paul's word-clip workflow (CLAUDE.md 5.2) through isl_signs.sign_clips."""
import importlib, io, json, os, sys, time, traceback
import unreal

TAKE = 'NewAlphabets'
DIR = 'C:/Users/saran/OneDrive/Desktop/MoCap Internship/NEW ALPHABETS'
ITEMS = [(L, '%s/%s_mixamo.fbx' % (DIR, L)) for L in 'ABCDEFGH']
GAP = 1.0
PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
LOG = os.path.join(PROJ, 'Saved', 'Temp', 'newalphabets_bake_log.txt')
INFO = os.path.join(PROJ, 'Saved', 'Temp', 'newalphabets_signs.json')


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
    anim, info = I.sign_clips(TAKE, ITEMS, gap=GAP, idle_weight=globals().get('IDLE_W', 1.0),
                              reimport=globals().get('REIMPORT', True))
    for s in info['signs']:
        print('%s: blend in %.2f, formed %.2f-%.2f, back to neutral %.2f s' % s)
    print('neutral %s' % ([(round(a, 2), round(b, 2)) for a, b in info['neutral']],))
    print('length %.2f s; asset %.2f s, %d keys' % (info['length'], anim.get_play_length(),
                                                   unreal.AnimationLibrary.get_num_frames(anim) + 1))
    json.dump(dict(signs=info['signs'], length=info['length'], gap=GAP), open(INFO, 'w'), indent=1)
    print('DONE %.0f s' % (time.time() - t))
except Exception:
    print(traceback.format_exc())
    print('FAILED')
finally:
    sys.stdout.f.close()
    sys.stdout = old
