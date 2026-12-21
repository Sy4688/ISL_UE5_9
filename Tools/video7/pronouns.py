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

    import numpy as np,types

    src=I.lesson_folder(TAKE+'Letters')+'/A_'+TAKE+'Letters_Signs'
    new='Video7Pronouns'
    dst=I.lesson_folder(new)+'/A_'+new+'_Signs'
    assert not I.eal.does_directory_exist(I.lesson_folder(new))
    I.eal.make_directory(I.lesson_folder(new))
    anim=I.eal.duplicate_asset(src,dst)
    plan=json.load(open(root/'Saved'/'Signs'/(TAKE+'_plan.json')))
    signs=plan['signs']
    assert len(signs)==513
    assert [sum(s["key"]==k for s in signs) for k in ("he's","she's")]==[7,7]
    bones=[str(b) for b in I._track_names(anim) if str(b).endswith(('_l','_r')) and str(b).startswith(('clavicle_', 'upperarm_', 'lowerarm_', 'hand_', 'index_', 'middle_', 'ring_', 'pinky_', 'thumb_'))]
    import re
    bones=[b for b in bones if re.fullmatch(r'(clavicle|upperarm|lowerarm|hand|(index|middle|ring|pinky|thumb)_(metacarpal|0[123]))_r',b)]
    print('tracks',len(bones))
    opts=unreal.AnimPoseEvaluationOptions()
    opts.set_editor_property('evaluation_type',unreal.AnimDataEvalType.RAW)
    opts.set_editor_property('optional_skeletal_mesh',unreal.load_asset(rt.TARGET_MESH))
    N=I.AL.get_num_frames(anim)+1
    fps=(N-1)/anim.get_play_length()
    assert N==19097 and abs(fps-60)<.01 and len(bones)==23
    X=np.empty((N,len(bones),10))
    for i in range(N):
        pose=rt.APE.get_anim_pose_at_frame(anim,i,opts)
        for j,b in enumerate(bones):
            p=rt.APE.get_bone_pose(pose,b,unreal.AnimPoseSpaces.LOCAL)
            q,v,c=p.rotation,p.translation,p.scale3d
            X[i,j]=(q.x,q.y,q.z,q.w,v.x,v.y,v.z,c.x,c.y,c.z)
    print('read',N)
    fps=round(fps)
    study=unreal.load_asset(I.lesson_folder('HeSheStudy')+'/A_HeSheStudy_Signs')
    body=rt._body()
    F=rt._frames(anim,body.hand_bones)
    G=rt._frames(study,body.hand_bones)
    spans=[]
    for j,s in enumerate(signs):
        if s['key'] not in ("he's","she's"):continue
        a,z=s['t0'],s['t1']
        l=round((signs[j-1]['t1']-.09)*fps)
        r=round((signs[j+1]['t0']+.09)*fps)
        b=round((a+.18*(z-a))*fps);c=round((z-.18*(z-a))*fps)
        ids=np.arange(b,c+1)
        srcids=np.rint(np.linspace(*( (107,178) if s['key']=="he's" else (318,385) ),len(ids))).astype(int)
        sub=rt._take(F,ids)
        M=rt._q2m(F['head'][0][ids])@rt._q2m(G['head'][0][srcids]).transpose(0,2,1)
        target=F['head'][1][ids]+np.einsum('nij,nj->ni',M,G['hand_r'][1][srcids]-G['head'][1][srcids])
        arm=rt._chain(sub,'r',{k:x[0][ids] for k,x in F['_local'].items()})
        fixed=rt._ik(arm,target-arm[2][1])
        fixed[2]=(M@rt._q2m(G['hand_r'][0][srcids]),fixed[2][1])
        print(s['key'],l,b,c,r,'target error',np.linalg.norm(fixed[2][1]-target,axis=1).max())
        for bn,q in rt._local_rot(sub,'r',fixed).items():X[ids,bones.index(bn),:4]=q
        for i,fid in zip(ids,srcids):
            pose=rt.APE.get_anim_pose_at_frame(study,int(fid),opts)
            for ix,bn in enumerate(bones):
                if bn.startswith(('index','middle','ring','pinky','thumb')):
                    q=rt.APE.get_bone_pose(pose,bn,unreal.AnimPoseSpaces.LOCAL).rotation
                    X[i,ix,:4]=q.x,q.y,q.z,q.w
        spans.append((l,r))
        for x,y in [(l,b),(c,r)]:
            w=I._smooth(np.linspace(0.,1.,y-x+1))
            for ix in range(len(bones)):
                X[x:y+1,ix,:4]=rt._slerp(np.broadcast_to(X[x,ix,:4],(len(w),4)).copy(),np.broadcast_to(X[y,ix,:4],(len(w),4)).copy(),w)
    ctrl=anim.get_editor_property('controller')
    ctrl.open_bracket('Pronoun transitions',False)
    try:
        for j,b in enumerate(bones):
            P=X[:,j]
            ctrl.set_bone_track_keys(b,[unreal.Vector(*v) for v in P[:,4:7].tolist()],[unreal.Quat(*q) for q in P[:,:4].tolist()],[unreal.Vector(*v) for v in P[:,7:].tolist()],False)
    finally:ctrl.close_bracket(False)
    I.eal.save_loaded_asset(anim)
    assert len(spans)==14
    del F,G
    frames=rt._frames(anim,body.hand_bones)
    check=rt.measure_clipping(anim,frames)
    proxy=types.SimpleNamespace(**vars(rt))
    proxy._frames=lambda *args:frames
    f=I.hand_overlap
    measure_again=types.FunctionType(f.__code__,dict(f.__globals__,rt=proxy),f.__name__,f.__defaults__)
    over=measure_again(anim,fix=False)
    np.savez(fn('pronouns.npz'),left=check['l'],right=check['r'],overlap=over['after'])
    print('maximum',max(over['after']),'violations',np.flatnonzero(over['after']>I.OVERLAP_TOL)[:100])
    blocks=[(b['start'],b['end'],b['english'],b['gloss']) for b in plan['blocks']]
    I.build_sign_sequence(new,anim,blocks,plan['length'])
old=sys.stdout
with open(fn("pronouns.log"),"x",buffering=1,encoding="utf8") as log:
    sys.stdout=log
    try:
        run()
        print("DONE")
    except Exception:
        print(traceback.format_exc())
        print("FAILED")
    finally:sys.stdout=old
'finished'
