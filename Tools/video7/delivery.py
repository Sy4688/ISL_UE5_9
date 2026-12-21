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
    assert fn("sleeve.log").read_text().strip().endswith("DONE")
    import numpy as np
    new='Video7Delivery'
    z=np.load(fn('sleeve.npz'))
    assert z['overlap'].max()<=I.OVERLAP_TOL and max(z['left'][0].max(),z['right'][0].max())<=0
    assert not (root/'Saved'/'MovieRenders'/(new+'_signs')).exists()
    assert not I.eal.does_directory_exist(I.lesson_folder(new))
    sub=unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
    assert not sub.is_rendering() and all(j.job_name=='Video7Review_signs' for j in sub.get_queue().get_jobs())
    I.eal.make_directory(I.lesson_folder(new))
    a=unreal.load_asset(I.lesson_folder('Video7Pronouns')+'/A_Video7Pronouns_SignsSleeve')
    plan=json.load(open(root/'Saved'/'Signs'/(TAKE+'_plan.json')))
    blocks=[(b['start'],b['end'],b['english'],b['gloss']) for b in plan['blocks']]
    assert not I.eal.does_asset_exist(I.lesson_folder(new)+'/LS_'+new+'_Signs')
    I.build_sign_sequence(new,a,blocks,plan['length'])
    print('keys',I.AL.get_num_frames(a)+1,'duration',a.get_play_length())
    I.render_many([new],temporal_samples=8)
old=sys.stdout
with open(fn("final7.log"),"x",buffering=1,encoding="utf8") as log:
    sys.stdout=log
    try:
        run()
        print("DONE")
    except Exception:
        print(traceback.format_exc())
        print("FAILED")
    finally:sys.stdout=old
'finished'
