"""Approved Vivian post-bake pass for Paul's 60 fps UE5.9 lesson takes.
Pass a complete, ordered signs list with times on the baked clock. See VIVIAN_APPROVED.md.
"""
import json
import inspect
import re

CONTACT = 'AlphabetSix'
# Reference seconds inside the approved animations. Keep fingerspelling distinct from words.
SOURCES = {
    'I': (CONTACT,'Contact',2.98,3.48),
    'M': (CONTACT,'Contact',8.3,9.35),
    'P': (CONTACT,'Contact',14.24,14.89),
    'R': (CONTACT,'Contact',19.52,20.4),
    'W': (CONTACT,'Contact',25.1,25.94),
    'X': (CONTACT,'Contact',30.22,31.05),
    'A': ('SevenApproved','ClearClear',19.43,19.51),
    'N': ('LetterNPalm','GapReady',2.94,3.52),
    'cat': ('CatWhiskers','CheekHold',2.53,4.93),
    'with': ('WithCup','CupB',2.83,3.74),
    'friend': ('FriendClasp','Grip',2.79,3.65),
    "you're": ('YouPoint','',2.51,3.93),
    'he': ('HeSheStudy','',107/60,178/60),
    'she': ('HeSheStudy','',318/60,385/60),
    'student': ('StudentMouth','',38/30,113/30),
    'remember': ('SevenApproved','ClearClear',23.88,24.46),
}
FACIAL = {'I','cat','he','she','remember'}

def lookup(s):
    k=s['key'].strip().lower().replace('â€™',"'")
    if s['kind']=='letter' or k=='a':
        return k.upper()
    return {"he's":'he', "she's":'she', 'brother':'he','boy':'he','sister':'she','girl':'she',
    'brothers':'he','sisters':'she','students':'student','friends':'friend'}.get(k,k)

def windows(ss, spec, N, fps=60):
    """Plan corrected holds and shared transition bounds before duplicating a take."""
    spans = []
    prior = 0
    for j,s in enumerate(ss):
        k=lookup(s)
        if k not in spec:continue
        a,z=s['t0']*fps,s['t1']*fps
        l=max(prior,round(a-min(6,(ss[j-1]['t1']-ss[j-1]['t0'])*fps*.3+1)) if j else round(a)-6)
        r=round(z+min(6,(ss[j+1]['t1']-ss[j+1]['t0'])*fps*.3+1)) if j+1<len(ss) else round(z)+6
        edge=min(9,round(.18*(z-a)))
        b,c=round(a)+edge,round(z)-edge
        if l==prior and spans and prior>=b:
            pl,pb,pc,pr,pk=spans[-1]
            l=(pc+b)//2
            spans[-1]=(pl,pb,pc,l,pk)
        if not l < b <= c < r:
            raise ValueError(f'Cue {j} ({k}) needs more transition time')
        spans.append((l,b,c,r,k));prior=r
    print('Approved pose windows',spans)
    if not spans or spans[-1][3]+4>=N or spans[0][0]<4:
        raise ValueError('Check bake-clock offsets and lead-in/out')
    return spans


def apply(source, name, ss, spanfile, only=None):
    """Duplicate source to a fresh take. Return the animation and edited 60 Hz windows."""
    import numpy as np
    import unreal
    import isl_signs as I
    import rokoko_take as rt
    from pathlib import Path
    def asset(n,s=''):
        return I.lesson_folder(n)+'/A_'+n+'_Signs'+s
    if not ss or any(s['t0']>=s['t1'] for s in ss) or any(a['t0']>b['t0'] for a,b in zip(ss,ss[1:])):
        raise ValueError('Expected ordered, positive-duration cues on the bake clock')
    keys={lookup(s) for s in ss}
    spec={k:v for k,v in SOURCES.items() if k in keys and (only is None or k in only)}
    chair = 'chair' in keys and (only is None or 'chair' in only)
    if not spec and not chair:
        raise ValueError('No matching approved corrections for this schedule')
    if not re.fullmatch('[A-Za-z][A-Za-z0-9]*',name) or Path(spanfile).exists() or I.eal.does_directory_exist(I.lesson_folder(name)):
        raise ValueError('No matches or existing output')
    for ref in [source]+[asset(n,s) for n,s,_,_ in spec.values()]:
        if not I.eal.does_asset_exist(ref):
            raise FileNotFoundError(ref)
    anim=unreal.load_asset(source)
    if abs(I.AL.get_num_frames(anim)/anim.get_play_length()-60)>.001:
        raise ValueError('Expected 60 Hz lesson animation')
    if spec:
        spans=windows(ss,spec,I.AL.get_num_frames(anim)+1)
    I.eal.make_directory(I.lesson_folder(name))
    anim=I.eal.duplicate_asset(source,asset(name))
    if not spec:
        spans=_chair(anim,ss)
        Path(spanfile).write_text(json.dumps(spans))
        return anim,spans
    bones=[str(b) for b in I._track_names(anim) if str(b).endswith(('_l','_r')) and str(b).startswith(('clavicle_', 'upperarm_', 'lowerarm_', 'hand_', 'index_', 'middle_', 'ring_', 'pinky_', 'thumb_'))]
    bones=[b for b in bones if re.fullmatch(r'(clavicle|upperarm|lowerarm|hand|(index|middle|ring|pinky|thumb)_(metacarpal|0[123]))_[lr]',b)]
    bones+=['neck_01','neck_02','head']
    print('tracks',len(bones))
    opts=unreal.AnimPoseEvaluationOptions()
    opts.set_editor_property('evaluation_type',unreal.AnimDataEvalType.RAW)
    opts.set_editor_property('optional_skeletal_mesh',unreal.load_asset(rt.TARGET_MESH))
    N=I.AL.get_num_frames(anim)+1
    fps=(N-1)/anim.get_play_length()
    X=np.empty((N,len(bones),10))
    for i in range(N):
        pose=rt.APE.get_anim_pose_at_frame(anim,i,opts)
        for j,b in enumerate(bones):
            p=rt.APE.get_bone_pose(pose,b,unreal.AnimPoseSpaces.LOCAL)
            q,v,c=p.rotation,p.translation,p.scale3d
            X[i,j]=(q.x,q.y,q.z,q.w,v.x,v.y,v.z,c.x,c.y,c.z)
    print('read',N)
    fps=round(fps)

    assert fps==60 and len(bones)==49

    ids=np.unique(np.concatenate([np.arange(l-4,r+5) for l,b,c,r,k in spans]))
    env=dict(vars(rt),ids=ids)
    exec(inspect.getsource(rt._frames).replace('keys = AL.get_num_frames(anim) + 1','keys = len(ids)').replace('anim, f, opts','anim, int(ids[f]), opts'),env)
    body=rt._body()
    F=env['_frames'](anim,body.hand_bones)
    for key,(n,suf,lo,hi) in spec.items():
        study=unreal.load_asset(asset(n,suf))
        G=rt._frames(study,body.hand_bones)
        for l,b,c,r,k in spans:
            if k!=key:continue
            ii=np.arange(b,c+1)
            idx=np.searchsorted(ids,ii)
            ix=np.rint(np.linspace(lo,hi,len(ii))*G['_fps']).astype(int)
            if k=='student':
                ix=np.rint(np.interp(np.linspace(0,1,len(ii)),[0,.22,.42,1],[38,53,69,113])).astype(int)
            sub=rt._take(F,idx)
            for i,j in zip(ii,ix):
                pose=rt.APE.get_anim_pose_at_frame(study,int(j),opts)
                for m,bn in enumerate(bones[:-3]):
                    q=rt.APE.get_bone_pose(pose,bn,unreal.AnimPoseSpaces.LOCAL).rotation
                    if k in ('he','she') and bn.endswith('_l'):continue
                    X[i,m,:4]=q.x,q.y,q.z,q.w
            if k=="you're":X[ii,-3:,:4]=X[10,-3:,:4]
            for side in 'lr':
                if k in FACIAL and side=='l':continue
                if k=="you're":continue
                M=rt._q2m(F['head'][0][idx])@rt._q2m(G['head'][0][ix]).transpose(0,2,1) if k in FACIAL else np.broadcast_to(np.eye(3),(len(ix),3,3))
                target=G['hand_'+side][1][ix]
                if k in FACIAL:target=F['head'][1][idx]+np.einsum('nij,nj->ni',M,target-G['head'][1][ix])
                arm=rt._chain(sub,side,{bn:X[ii,bones.index(bn),:4] for bn in rt._ARMS[side][1:]})
                fixed=rt._ik(arm,target-arm[2][1])
                fixed[2]=(M@rt._q2m(G['hand_'+side][0][ix]),fixed[2][1])
                for bn,q in rt._local_rot(sub,side,fixed).items():X[ii,bones.index(bn),:4]=q
    # Adjacent replacements go straight from one corrected hold to the next.
    for j,(l,b,c,r,k) in enumerate(spans):
        pairs=[(l,b),(c,r)]
        if j and spans[j-1][3]==l:pairs[0]=(spans[j-1][2],b)
        if j+1<len(spans) and spans[j+1][0]==r:pairs.pop()
        if k=="you're":
            for x,y in ((l,b),(c,r)):
                w=I._smooth(np.linspace(0.,1.,y-x+1))
                for m in range(len(bones)-3,len(bones)):
                    X[x:y+1,m,:4]=rt._slerp(np.tile(X[x,m,:4],(len(w),1)),X[y,m,:4],w)
        for x,y in pairs:
            w=I._smooth(np.linspace(0.,1.,y-x+1))
            for m in range(len(bones)-3):
                X[x:y+1,m,:4]=rt._slerp(np.tile(X[x,m,:4],(len(w),1)),X[y,m,:4],w)
    if 'student' in spec:
        mouth=unreal.load_asset(asset('StudentMouth'))
    ctrl=anim.get_editor_property('controller')
    ctrl.open_bracket('Vivian approved poses',False)
    try:
        for key in map(str,I.AL.get_animation_curve_names(anim,unreal.RawCurveTrackTypes.RCT_FLOAT)):
            if 'student' in spec and key.lower().startswith(('mouth','jaw')) and 'smile' not in key.lower():
                times,values=I.AL.get_float_keys(anim,key)
                ts,vs=I.AL.get_float_keys(mouth,key)
                if len(times) and len(ts):
                    t=np.array(times)
                    v=np.array(values)
                    for s in ss:
                        if lookup(s)!='student':continue
                        a,z=s['t0'],s['t1']
                        ix=(t>=a)&(t<=z)
                        v[ix]=np.interp(np.interp(t[ix],[a,z],[1.16,2.68]),ts,vs)
                    rt._set_float_curve(anim,ctrl,key,t.tolist(),v.tolist())
            if "you're" not in spec or not key.startswith('eyelook'):continue
            ts,vs=I.AL.get_float_keys(anim,key)
            t=np.asarray(ts)*60;v=np.array(vs)
            for l,b,c,r,k in spans:
                if k=="you're":v*=1-I._smooth(np.clip(np.minimum((t-l)/(b-l),(r-t)/(r-c)),0,1))
            rt._set_float_curve(anim,ctrl,key,list(ts),v.tolist())
        for j,b in enumerate(bones):
            P=X[:,j]
            ctrl.set_bone_track_keys(b,[unreal.Vector(*v) for v in P[:,4:7].tolist()],[unreal.Quat(*q) for q in P[:,:4].tolist()],[unreal.Vector(*v) for v in P[:,7:].tolist()],False)
    finally:ctrl.close_bracket(False)
    I.eal.save_loaded_asset(anim)

    if chair:
        spans+=_chair(anim,ss)
    refine_contacts(anim, spans)
    spans.sort()
    with open(spanfile,'x') as fp:
        json.dump(spans,fp)
    return anim,spans

def _chair(anim,ss):
    """Apply the approved forward-knee sit once, preserving ankle poses."""
    import numpy as np
    import isl_signs as I
    import rokoko_take as rt
    import unreal
    legs={s:[x+'_'+s for x in ['thigh','calf','foot']] for s in 'lr'}
    bones=['pelvis']+legs['l']+legs['r']
    def readlegs(anim,ids):
        env=dict(vars(rt),ids=ids,bones=bones)
        exec(inspect.getsource(rt._frames).replace("arm = [b for s in 'lr' for b in _ARMS[s][1:]]","arm = bones0").replace('bones = list(dict.fromkeys(_POSE_BONES + sorted(extra)))',"bones = bones0+['root']").replace('keys = AL.get_num_frames(anim) + 1','keys = len(ids)').replace('anim, f, opts','anim, int(ids[f]), opts'),dict0:=dict(env,bones0=bones))
        return dict0['_frames'](anim)
    t=np.arange(I.AL.get_num_frames(anim)+1)/60
    w=np.zeros(len(t))
    for s in ss:
        if s['key']=='chair':
            a,z=s['t0'],s['t1']
            w+=I._smooth(np.clip(np.minimum((t-a+.10)/.43,(z+.16-t)/.45),0,1))
    w=np.minimum(w,1.)
    ids=np.where(w>0)[0]
    if not len(ids):
        return []
    fr=readlegs(anim,ids)
    loc=fr['_local']
    delta=w[ids,None]*[0,-5.5,-5.8]
    loc['pelvis'][1][:]+=np.einsum('nji,nj->ni',rt._q2m(fr['root'][0]),delta)
    for s,bns in legs.items():
        ch=[(rt._q2m(fr[b][0]),fr[b][1]) for b in bns]
        ch=[(r,v+delta) for r,v in ch]
        S,E,F=[a[1] for a in ch]
        T=F-delta
        norm=lambda v:np.linalg.norm(v,axis=1,keepdims=True)
        u=rt._unit(T-S)
        a=(norm(E-S)**2-norm(F-E)**2+norm(T-S)**2)/(2*norm(T-S))
        h=np.sqrt(np.maximum(0,norm(E-S)**2-a*a))
        pole=rt._unit([0,1,0]-u*u[:,1:2])
        new=rt._pose(ch,T,S+u*a+pole*h)
        print('knee',new[1][1][:,1].max())
        parent=rt._q2m(fr['pelvis'][0])
        for b,(r,v) in zip(bns,new):
            loc[b][0][:]=rt._m2q(parent.transpose(0,2,1)@r)
            parent=r
    env=dict(vars(rt),bones0=bones)
    exec(inspect.getsource(rt._frames).replace("arm = [b for s in 'lr' for b in _ARMS[s][1:]]","arm = bones0").replace('bones = list(dict.fromkeys(_POSE_BONES + sorted(extra)))',"bones = []"),env)
    full=env['_frames'](anim)['_local']
    ctrl=anim.get_editor_property('controller')
    ctrl.open_bracket('CHAIR seated motion',False)
    try:
        for b in bones:
            q,v,c=full[b]
            q[ids],v[ids]=loc[b][:2]
            ctrl.set_bone_track_keys(b,[unreal.Vector(*x) for x in v.tolist()],[unreal.Quat(*x) for x in q.tolist()],[unreal.Vector(*x) for x in c.tolist()],False)
    finally:ctrl.close_bracket(False)
    I.eal.save_loaded_asset(anim)
    after=readlegs(anim,ids)
    for b in ['foot_r','foot_l','pelvis']:print(b,np.max(abs(after[b][1]-fr[b][1]),axis=0))


    for b in ('foot_l','foot_r'):
        if np.max(abs(after[b][1]-fr[b][1]))>.1:
            raise ValueError('Foot drift exceeds 1 mm')
    return [(round((s['t0']-.10)*60),round(s['t0']*60),round(s['t1']*60),
    round((s['t1']+.16)*60),'chair') for s in ss if s['key']=='chair']

def audit(anim, spans):
    """Report all flagged frames, including intentional contact, without editing animation."""
    import numpy as np
    import types
    import isl_signs as I
    import rokoko_take as rt
    ids=np.unique(np.concatenate([np.arange(max(0,l-4),min(I.AL.get_num_frames(anim),r+4)+1)
    for l,b,c,r,k in spans]))
    env=dict(vars(rt),ids=ids)
    source=inspect.getsource(rt._frames)
    if 'keys = AL.get_num_frames(anim) + 1' not in source or 'anim, f, opts' not in source:
        raise RuntimeError('Check rokoko_take._frames API before using the subset reader')
    exec(source.replace('keys = AL.get_num_frames(anim) + 1','keys = len(ids)').replace('anim, f, opts','anim, int(ids[f]), opts'),env)
    frames=env['_frames'](anim,rt._body().hand_bones)
    clip=rt.measure_clipping(anim,frames)
    proxy=types.SimpleNamespace(**vars(rt))
    proxy._frames=lambda *args:frames
    f=I.hand_overlap
    measure=types.FunctionType(f.__code__,dict(f.__globals__,rt=proxy),f.__name__,f.__defaults__)
    dep=measure(anim,fix=False)['after']
    report={'hand_overlap':ids[dep>I.OVERLAP_TOL].tolist(),
    'left_body':ids[clip['l'][0]>0].tolist(),
    'right_body':ids[clip['r'][0]>0].tolist()}
    print('60 Hz frames requiring contact review',report)
    return report


def refine_contacts(anim, spans, selected=('M','N','P','R','W','X','A','friend')):
    """Use actual destination clavicle transforms after the first write to restore contact."""
    import numpy as np
    import unreal
    import isl_signs as I
    import rokoko_take as rt
    windows_to_fix=[row for row in spans if row[4] in selected]
    if not windows_to_fix:
        return
    ids=np.unique(np.concatenate([np.arange(l,r+1) for l,b,c,r,k in windows_to_fix]))
    env=dict(vars(rt),ids=ids)
    src=inspect.getsource(rt._frames)
    exec(src.replace('keys = AL.get_num_frames(anim) + 1','keys = len(ids)').replace('anim, f, opts','anim, int(ids[f]), opts'),env)
    fr=env['_frames'](anim)
    ns=dict(vars(rt))
    exec(src.replace('bones = list(dict.fromkeys(_POSE_BONES + sorted(extra)))','bones = []'),ns)
    full=ns['_frames'](anim)
    rot={b:x[0].copy() for b,x in full['_local'].items()}
    for key in sorted({row[4] for row in windows_to_fix}):
        n,suf,lo,hi=SOURCES[key]
        study=unreal.load_asset(I.lesson_folder(n)+'/A_'+n+'_Signs'+suf)
        ref=rt._frames(study)
        for l,b,c,r,k in windows_to_fix:
            if k!=key:
                continue
            ix=np.arange(b,c+1)
            sub=rt._take(fr,np.searchsorted(ids,ix))
            j=np.rint(np.linspace(lo,hi,len(ix))*ref['_fps']).astype(int)
            for side in 'lr':
                arm=rt._chain(sub,side,{bn:q[ix] for bn,q in rot.items()})
                h='hand_'+side
                target=ref[h][1][j]
                fixed=rt._ik(arm,target-arm[2][1])
                fixed[2]=(rt._q2m(ref[h][0][j]),fixed[2][1])
                for bn,Q in rt._local_rot(sub,side,fixed).items():
                    old=rot[bn].copy()
                    rot[bn][ix]=Q
                    for edge,step in ((b,-1),(c,1)):
                        limit=min(3,b-l if step<0 else r-c)
                        for offset in range(1,limit):
                            f=edge+step*offset
                            dq=rt._q2m(rot[bn][edge])@rt._q2m(old[edge]).T
                            dest=rt._m2q((dq@rt._q2m(old[f]))[None])[0]
                            rot[bn][f]=rt._slerp(old[f:f+1],dest,np.array([1-offset/limit]))[0]
    rt._write_arms(anim,full,rot,'Restore approved wrist contacts')
    I.eal.save_loaded_asset(anim)
