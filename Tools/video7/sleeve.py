import unreal, sys, json, traceback
from pathlib import Path
TAKE="NewVideo7Rendered"
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
D=root/"Saved"/"Temp"
def fn(n):return D/(TAKE+"_"+n)
def run():
    if not __debug__: raise RuntimeError("Safety checks require assertions enabled")
    import isl_signs as I,rokoko_take as rt
    assert unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name()=="/Game/Main.Main"
    assert root.name=="ISL_UE5_9"
    assert fn("pronouns.log").read_text().strip().endswith("DONE")
    import numpy as np,types
    new='Video7Pronouns'
    src=I.lesson_folder(new)+'/A_'+new+'_Signs'
    dst=src+'Sleeve'
    assert not I.eal.does_asset_exist(dst)
    anim=I.eal.duplicate_asset(src,dst)
    body=rt._body()
    frames=rt._frames(anim,body.hand_bones)
    local={b:x[0].copy() for b,x in frames['_local'].items()}
    before=frames['hand_r'][1].copy()
    for line in fn('pronouns.log').read_text().splitlines():
        if 'target error' not in line:continue
        l,b,c,r=map(int,line.split()[1:5])
        ix=np.arange(l,r+1)
        sub=rt._take(frames,ix)
        arm=rt._chain(sub,'r',{k:v[ix] for k,v in local.items()})
        adj,sw,sg=rt._elbow_pass(body,sub,'r',arm)
        w=I._smooth(np.minimum(ix-l,r-ix)/9.)
        adj=rt._swing(arm,sg*np.radians(sw*w))[0]
        print(l,'swing',sw.max())
        for bn,q in rt._local_rot(sub,'r',adj).items():local[bn][ix]=q
    rt._write_arms(anim,frames,local,'Ease right sleeve')
    del frames
    frames=rt._frames(anim,body.hand_bones)
    check=rt.measure_clipping(anim,frames)
    proxy=types.SimpleNamespace(**vars(rt))
    proxy._frames=lambda *args:frames
    f=I.hand_overlap
    measure_again=types.FunctionType(f.__code__,dict(f.__globals__,rt=proxy),f.__name__,f.__defaults__)
    over=measure_again(anim,fix=False)
    np.savez(fn('sleeve.npz'),left=check['l'],right=check['r'],overlap=over['after'])
    print('maximum',max(over['after']),'violations',np.flatnonzero(over['after']>I.OVERLAP_TOL)[:100])
    print('wrist error cm',np.linalg.norm(before-frames['hand_r'][1],axis=1).max())
old=sys.stdout
with open(fn("sleeve.log"),"x",buffering=1,encoding="utf8") as log:
    sys.stdout=log
    try:
        run()
        print("DONE")
    except Exception:
        print(traceback.format_exc())
        print("FAILED")
    finally:sys.stdout=old
'finished'
