"""Rounds 2+ of the apart-then-body hand fix on the baked AlphabetAZ (same as sign_clips' loop after round 1)."""
import importlib, io, json, os, sys, traceback
import unreal

PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
LOG = os.path.join(PROJ, 'Saved', 'Temp', 'alphabetaz_rounds_log.txt')
log = open(LOG, 'w', encoding='utf-8')
old = sys.stdout
sys.stdout = log
try:
    import rokoko_take as rt
    import isl_signs as I
    importlib.reload(I)
    info = json.load(open(os.path.join(PROJ, 'Saved', 'Temp', 'alphabetaz_signs.json')))
    signs = [tuple(s) for s in info['signs']]
    anim = unreal.load_asset('/Game/Signs/AlphabetAZ/A_AlphabetAZ_Signs')
    for n in range(1, I.OVERLAP_ROUNDS):
        print('  one hand through the other (round %d):' % (n + 1))
        log.flush()
        r = I.hand_overlap(anim, signs=signs)
        log.flush()
        if (r['after'] <= I.OVERLAP_TOL).all():
            break
    print('  final check:')
    I.hand_overlap(anim, fix=False, signs=signs)
    rt.measure_clipping(anim)
    print('DONE')
except Exception:
    print(traceback.format_exc())
    print('FAILED')
finally:
    sys.stdout = old
    log.close()
