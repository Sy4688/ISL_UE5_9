"""Word sign clips (Rokoko trainer exports, Mixamo skeleton) -> Vivian, and lessons signed word by word.

Python (MCP execute_python or the editor console's `py`):
    import isl_signs
    isl_signs.import_all()             # FBX folder -> /Game/Signs/Source, retarget -> /Game/Signs/Clips
    isl_signs.analyse_all()            # timings of each clip -> Content/SignData/sign_index.json

What it builds:
    /Game/Signs/Source/  SK_Trainer (+ skeleton), A_<Name>_Src raw imports
    /Game/Signs/Rig/     IK_Trainer, RTG_Trainer_to_Vivian
    /Game/Signs/Clips/   A_<Name> retargeted to Vivian, root fixed
"""
import json
import math
import os
import re

import unreal

import rokoko_take as rt

from signsaathi_paths import TRAINER_FBX_DIR as FBX_DIR   # machine-specific folders: Config/SignSaathiPaths.json
ROOT = '/Game/Signs'
SRC = ROOT + '/Source'
RIG = ROOT + '/Rig'
CLIPS = ROOT + '/Clips'
MESH_NAME = 'SK_Trainer'
SKIP = ('video7', 'video7 part2')     # the full Video 7 take again; it lives in /Game/Rokoko/Video7

eal = unreal.EditorAssetLibrary
APE = unreal.AnimPoseExtensions
AL = unreal.AnimationLibrary


def _project_dir():
    return unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())


def parse_name(filename):
    """'After_mixamo (2).fbx' -> ('after', 'After_v2'): the word key used for lookup and an asset-safe clip name.
    Variants: ' (n)' copies and trailing _n numbers; a leading underscore or 'Updated' marks a re-recording."""
    stem = os.path.splitext(os.path.basename(filename))[0]
    m = re.match(r'^(.*?)_mixamo(?: \((\d+)\))?$', stem)
    base, copy = (m.group(1), m.group(2)) if m else (stem, None)
    redo = base.startswith('_') or base.endswith('_Updated')
    base = base.strip('_')
    base = re.sub(r'_Updated$', '', base)
    nums = []
    m2 = re.match(r'^(.+?)((?:_\d+)+)$', base)
    if m2:
        base, nums = m2.group(1), m2.group(2).strip('_').split('_')
    word = base.replace('_', ' ').strip()
    key = word.lower()
    if key == ',':
        safe = 'Comma'
    else:
        safe = ''.join(w[:1].upper() + w[1:] for w in word.replace("'", '').split()) if not word.isdigit() else 'N' + word
        safe = re.sub(r'[^A-Za-z0-9]+', '', safe)
        safe = safe or 'Sign'
    suffix = ''.join('_%s' % n for n in nums) + ('_v%s' % copy if copy else '') + ('_redo' if redo else '')
    return key, safe + suffix


def list_fbx(folder=FBX_DIR):
    out = []
    for f in sorted(os.listdir(folder)):
        if f.lower().endswith('.fbx'):
            key, name = parse_name(f)
            if key in SKIP:
                continue
            out.append((key, name, os.path.join(folder, f)))
    seen = set()
    for i, (key, name, path) in enumerate(out):     # hi_mixamo and hi__mixamo: the second becomes Hi_b
        while name in seen:
            name += '_b'
        seen.add(name)
        out[i] = (key, name, path)
    return out


# --- Import and retarget ---------------------------------------------------------------------------------------------

def _legacy_fbx(fn):
    cvar = 'Interchange.FeatureFlags.Import.FBX'
    old = unreal.SystemLibrary.get_console_variable_int_value(cvar)
    unreal.SystemLibrary.execute_console_command(None, '%s 0' % cvar)
    try:
        return fn()
    finally:
        unreal.SystemLibrary.execute_console_command(None, '%s %d' % (cvar, old))


def source_mesh(first_fbx=None):
    """SK_Trainer, imported from the first clip the first time (the trainer's mesh and Mixamo skeleton)."""
    path = '%s/%s' % (SRC, MESH_NAME)
    if eal.does_asset_exist(path):
        return unreal.load_asset(path)
    first_fbx = first_fbx or os.path.join(FBX_DIR, 'Hello_mixamo.fbx')
    _legacy_fbx(lambda: rt._import(first_fbx, SRC, MESH_NAME))
    anim = '%s/%s_Anim' % (SRC, MESH_NAME)
    if eal.does_asset_exist(anim):
        eal.delete_asset(anim)      # Hello comes in again with the others
    return unreal.load_asset(path)


def retargeter():
    """RTG_Trainer_to_Vivian (made once): auto chains on both rigs, Vivian posed to the trainer's T-pose."""
    path = '%s/RTG_Trainer_to_Vivian' % RIG
    if eal.does_asset_exist(path):
        return unreal.load_asset(path)
    mesh = source_mesh()
    target_mesh = unreal.load_asset(rt.TARGET_MESH)
    tgt_rig = unreal.load_asset(rt.TARGET_RIG)
    src_rig = rt._make_rig('%s/IK_Trainer' % RIG, mesh)
    rtg = rt._new_asset(path, unreal.IKRetargeter, unreal.IKRetargetFactory())
    c = unreal.IKRetargeterController.get_controller(rtg)
    c.set_ik_rig(rt.SOURCE, src_rig)
    c.set_ik_rig(rt.TARGET, tgt_rig)
    c.set_preview_mesh(rt.SOURCE, mesh)
    c.set_preview_mesh(rt.TARGET, target_mesh)
    c.remove_all_ops()
    c.add_default_ops()
    c.assign_ik_rig_to_all_ops(rt.SOURCE, src_rig)
    c.assign_ik_rig_to_all_ops(rt.TARGET, tgt_rig)
    c.auto_map_chains(unreal.AutoMapChainType.EXACT, True)
    c.auto_align_all_bones(rt.TARGET)
    fk_only(rtg)
    tchains = [ch.get_editor_property('chain_name') for ch in unreal.IKRigController.get_controller(tgt_rig).get_retarget_chains()]
    mapping = {str(t): str(c.get_source_chain(t)) for t in tchains}
    unmapped = [t for t, s in mapping.items() if s in ('None', '')]
    if unmapped:
        unreal.log_warning('isl_signs: target chains with no source: %s' % unmapped)
    eal.save_loaded_asset(rtg)
    print('  retargeter chains: %s' % mapping)
    return rtg


IK_OPS = ('Retarget IK Goals', 'Run IK Rig')


def fk_only(rtg):
    """Switch off the IK goal ops: they put the hands and feet where the trainer's were relative to Rokoko's
    'Reference' bone, which stands at the actor's spot in the capture volume (-112, -140 cm), and that pulled
    Vivian's hands ~20 cm and her feet ~30 cm behind her. FK copies the joint rotations, which is what a sign is."""
    c = unreal.IKRetargeterController.get_controller(rtg)
    for i in range(c.get_num_retarget_ops()):
        if str(c.get_op_name(i)) in IK_OPS:
            c.set_retarget_op_enabled(i, False)
    eal.save_loaded_asset(rtg)


def source_pose_from_data(rtg, anim=None):
    """Make the retargeter's source pose the T-pose the trainer's clips start with (frame 0), not SK_Trainer's
    bind pose: Rokoko's mesh is a generic actor whose bind pose differs from the recorded skeleton, and retargeting
    against it bent the spine back ~30 degrees and turned the arms (hands 18 cm behind her at rest, the right hand
    12-15 cm too far in when signing). Upper body only (spine, neck, head, shoulders, arms, fingers); then Vivian is
    re-aligned to that pose. The engine applies an offset as RefLocal * Delta."""
    APE = rt.APE
    mesh = source_mesh()
    anim = anim or unreal.load_asset('%s/A_Hello_Src' % SRC)
    ref = APE.get_reference_pose(mesh.get_editor_property('skeleton'))
    opts = unreal.AnimPoseEvaluationOptions()
    opts.set_editor_property('evaluation_type', unreal.AnimDataEvalType.RAW)
    opts.set_editor_property('optional_skeletal_mesh', mesh)
    f0 = APE.get_anim_pose_at_frame(anim, 0, opts)
    c = unreal.IKRetargeterController.get_controller(rtg)
    L = unreal.AnimPoseSpaces.LOCAL
    n = 0
    for b in [str(x) for x in APE.get_bone_names(ref)]:
        if b in ('Reference', 'Hips') or any(k in b for k in ('UpLeg', 'Leg', 'Foot', 'Toe')) and 'Arm' not in b:
            continue
        r = APE.get_ref_bone_pose(ref, b, L).rotation
        q = APE.get_bone_pose(f0, b, L).rotation
        c.set_rotation_offset_for_retarget_pose_bone(b, r.inversed() * q, rt.SOURCE)
        n += 1
    c.auto_align_all_bones(rt.TARGET)
    eal.save_loaded_asset(rtg)
    print('  source retarget pose: %d bones set from %s frame 0; target re-aligned' % (n, anim.get_name()))


def retarget_clips(items, log=None):
    """Retarget already-imported A_<name>_Src clips again (after a retargeter change) and calibrate them."""
    mesh = source_mesh()
    rtg = retargeter()
    tm = unreal.load_asset(rt.TARGET_MESH)
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    out = []
    for n, (key, name, fbx) in enumerate(items):
        raw = '%s/A_%s_Src' % (SRC, name)
        dst = '%s/A_%s' % (CLIPS, name)
        if eal.does_asset_exist(dst):
            eal.delete_asset(dst)
        made = rt.duplicate_and_retarget([ar.get_asset_by_object_path(raw + '.A_%s_Src' % name)], mesh, tm, rtg, '_Src')
        if str(made[0].package_name) != dst:
            eal.rename_asset(str(made[0].package_name), dst)
        anim = unreal.load_asset(dst)
        r = fix_clip_root(anim)
        if os.path.exists(_contact_backup(name)):
            os.remove(_contact_backup(name))      # the arms are new
        fix_hand_contacts(anim)
        out.append(anim)
        if log:
            log('%d/%d %s spine %s' % (n + 1, len(items), name, '/'.join('%.0f' % t for t in r[0])))
    return out


def import_clips(items, retarget=True, root=True):
    """items: (key, name, fbx) from list_fbx. Imports each onto SK_Trainer's skeleton as A_<name>_Src, retargets it
    to /Game/Signs/Clips/A_<name> and fixes its root. Existing clips are replaced."""
    mesh = source_mesh()
    skeleton = mesh.get_editor_property('skeleton')
    rtg = retargeter() if retarget else None
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    done = []
    for key, name, fbx in items:
        src_name = 'A_%s_Src' % name
        _legacy_fbx(lambda: rt._import(fbx, SRC, src_name, skeleton))
        raw = unreal.load_asset('%s/%s' % (SRC, src_name))
        if not retarget:
            done.append(raw)
            continue
        dst = '%s/A_%s' % (CLIPS, name)
        if eal.does_asset_exist(dst):
            eal.delete_asset(dst)
        made = rt.duplicate_and_retarget([ar.get_asset_by_object_path(raw.get_path_name())], mesh,
                                         unreal.load_asset(rt.TARGET_MESH), rtg, '_Src')
        d = made[0]
        if str(d.package_name) != dst:
            eal.rename_asset(str(d.package_name), dst)
        anim = unreal.load_asset(dst)
        if root:
            fix_clip_root(anim)
            if os.path.exists(_contact_backup(name)):
                os.remove(_contact_backup(name))  # the arms are new
            fix_hand_contacts(anim)
        done.append(anim)
    return done


def _set_root_yaw(anim, yaw, keys):
    h = math.radians(yaw) / 2
    anim.get_editor_property('controller').set_bone_track_keys(
        'root', [unreal.Vector(0, 0, 0)] * keys, [unreal.Quat(0, 0, math.sin(h), math.cos(h))] * keys,
        [unreal.Vector(1, 1, 1)] * keys, False)


LOWER_BODY = ('thigh', 'calf', 'foot', 'ball', 'toe')
SPINE = ('spine_01', 'spine_02', 'spine_03', 'spine_04', 'spine_05', 'neck_01', 'neck_02', 'head')
CALIBRATE = (0.15, 0.45)   # s after the leading T-pose: the trainer stands still, hands down, before signing


def _qmul(a, b):
    """Hamilton product of (..., 4) xyzw quaternions (FQuat a * b: b applied first)."""
    np = _np()
    ax, ay, az, aw = np.moveaxis(a, -1, 0)
    bx, by, bz, bw = np.moveaxis(b, -1, 0)
    return np.stack([aw * bx + ax * bw + ay * bz - az * by,
                     aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw,
                     aw * bw - ax * bx - ay * by - az * bz], -1)


def _qinv(q):
    return q * _np().array([-1, -1, -1, 1.0])


def _tpose_lead(anim, frames=60):
    """Leading T-pose keys (Rokoko starts each clip in one)."""
    W = _wrists(anim, ('hand_l', 'hand_r', 'spine_03'), frames)
    side = _np().abs(W[:, :2, 0] - W[:, 2:3, 0])
    n = 0
    while n < len(W) and (side[n] > TPOSE_SIDE).all():
        n += 1
    return n


def fix_clip_root(anim, save=True):
    """Calibrate a retargeted clip to Vivian's rest pose. Safe to run again (it then changes nothing).
    - Pelvis and legs stand in the rest pose for the whole clip: the retarget left her hips low and pushed forward
      with bent knees (Vivian's legs are longer than the trainer's), and legs carry nothing in a sign.
    - Spine, neck and head get one constant correction each, so that where the trainer stands still before signing
      they match the rest pose: the Mixamo spine chain comes out bent back about 30 degrees at spine_01. Arms and
      hands are not touched.
    - Root: translation zero, yaw so the median shoulder line faces the camera."""
    np = _np()
    keys = AL.get_num_frames(anim) + 1
    fps = (keys - 1) / anim.get_play_length()
    rest = unreal.load_asset(REST)
    names = _track_names(anim)
    low = [n for n in names if n == 'pelvis' or any(k in n for k in LOWER_BODY)]
    ctrl = anim.get_editor_property('controller')
    ctrl.open_bracket('Sign clip calibration', False)
    _set_root_yaw(anim, 0.0, keys)
    for b, p in zip(low, AL.get_bone_poses_for_frame(rest, low, 0, False)):
        ctrl.set_bone_track_keys(b, [p.translation] * keys, [p.rotation] * keys, [p.scale3d] * keys, False)
    lead = _tpose_lead(anim)
    w0, w1 = lead + int(CALIBRATE[0] * fps), lead + int(CALIBRATE[1] * fps)
    spine = [b for b in SPINE if b in names]
    P = [AL.get_bone_poses_for_frame(anim, spine, f, False) for f in range(keys)]
    Q = np.array([[(x.rotation.x, x.rotation.y, x.rotation.z, x.rotation.w) for x in fr] for fr in P])
    R = np.array([(x.rotation.x, x.rotation.y, x.rotation.z, x.rotation.w) for x in AL.get_bone_poses_for_frame(rest, spine, 0, False)])
    turn = []
    for j, b in enumerate(spine):
        win = Q[w0:w1 + 1, j]
        win = win * np.sign(np.sum(win * win[:1], -1, keepdims=True))
        m = win.mean(0)
        m /= np.linalg.norm(m)
        off = _qmul(_qinv(m), R[j])
        q = _qmul(Q[:, j], np.broadcast_to(off, Q[:, j].shape))
        q /= np.linalg.norm(q, axis=-1, keepdims=True)
        turn.append(2 * math.degrees(math.acos(min(1.0, abs(off[3])))))
        ctrl.set_bone_track_keys(b, [x[j].translation for x in P], [unreal.Quat(*v) for v in q.tolist()],
                                 [x[j].scale3d for x in P], False)
    facing = rt._median_facing(anim)
    _set_root_yaw(anim, -facing, keys)
    ctrl.close_bracket(False)
    after = rt._median_facing(anim)
    if save:
        eal.save_loaded_asset(anim)
    print('  %s: T-pose keys %d, spine corrections %s deg, facing %.1f -> %.1f' % (
        anim.get_name(), lead, '/'.join('%.0f' % t for t in turn), facing, after))
    return turn, facing


# --- Rest pose ---------------------------------------------------------------------------------------------------
# --- Hand contacts ---------------------------------------------------------------------------------------------------
# The retarget copies joint angles (FK). The trainer's shoulders are 38 cm apart and Vivian's 29, so the same angles put
# her hands 5-11 cm from where the trainer's met: two-handed letters (B, D, M, P, T, X...) passed through each other
# and missed their contacts (user, 2026-11-28: "the individual letters are clipping TOO much"). fix_hand_contacts gives
# Vivian's wrists the trainer's right-to-left wrist offset (in a body frame, scaled to her hand size) wherever the
# trainer's hands are close, moving both wrists half way so the pair stays where FK put it. Elbows are re-solved with
# two-bone IK; hand rotations and fingers are untouched.
CONTACT_NEAR = (22.0, 38.0)   # cm between the trainer's wrists (scaled): fully corrected below the first, not past the second
CONTACT_SMOOTH = 1.5          # frames, Gaussian sigma on the correction (mocap jitter)
CONTACT_FOCUS = 4.0           # cm: point pairs (one per hand) are weighted exp(-trainer distance / this), so the points
#                               that touch decide where the hands go (matching wrists alone left fingertips 4 cm off)
_HAND_SRC = ('Hand', 'HandThumb3', 'HandIndex3', 'HandMiddle3', 'HandPinky3')
_HAND_DST = ('hand', 'thumb_03', 'index_03', 'middle_03', 'pinky_03')
_SRC_PTS = ('LeftArm', 'RightArm', 'Hips', 'Neck') + tuple('Left' + b for b in _HAND_SRC) + tuple('Right' + b for b in _HAND_SRC)
_hand_ratio_cache = {}


def _contact_backup(name):
    return os.path.join(_project_dir(), 'Saved', 'Signs', 'arms_before_contacts', '%s.npz' % name)


def _ref_dist(skeleton, a, b):
    ref = APE.get_reference_pose(skeleton)
    W = unreal.AnimPoseSpaces.WORLD
    p, q = APE.get_bone_pose(ref, a, W).translation, APE.get_bone_pose(ref, b, W).translation
    return math.dist((p.x, p.y, p.z), (q.x, q.y, q.z))


def hand_ratio():
    """Vivian's hand length over the trainer's (wrist to middle fingertip joint, both hands, bind pose)."""
    if 'r' not in _hand_ratio_cache:
        src = source_mesh().get_editor_property('skeleton')
        dst = unreal.load_asset(rt.TARGET_MESH).get_editor_property('skeleton')
        s = sum(_ref_dist(src, '%sHand' % x, '%sHandMiddle3' % x) for x in ('Left', 'Right'))
        d = sum(_ref_dist(dst, 'hand_%s' % x, 'middle_03_%s' % x) for x in 'lr')
        _hand_ratio_cache['r'] = d / s
    return _hand_ratio_cache['r']


def _src_points(src):
    """(K, 6, 3) component-space positions of _SRC_PTS on the trainer, every key of the source clip."""
    np = _np()
    o = unreal.AnimPoseEvaluationOptions()
    o.set_editor_property('evaluation_type', unreal.AnimDataEvalType.RAW)
    o.set_editor_property('optional_skeletal_mesh', source_mesh())
    W = unreal.AnimPoseSpaces.WORLD
    keys = AL.get_num_frames(src) + 1
    out = np.empty((keys, len(_SRC_PTS), 3))
    for f in range(keys):
        pose = APE.get_anim_pose_at_frame(src, f, o)
        for j, b in enumerate(_SRC_PTS):
            t = APE.get_bone_pose(pose, b, W).translation
            out[f, j] = (t.x, t.y, t.z)
    return out


def _body_frame(L, R, hips, neck):
    """(K, 3, 3): columns x (left shoulder to right), y, z (up the spine, square to x)."""
    np = _np()
    x = rt._unit(R - L)
    up = neck - hips
    z = rt._unit(up - np.sum(up * x, 1)[:, None] * x)
    return np.stack([x, np.cross(z, x), z], -1)


def fix_hand_contacts(anim, save=True):
    """Give the clip's wrists the trainer's hand-to-hand offset where the trainer's hands are close (see above).
    Starts from the arms saved before the first run, so re-running gives the same result. Returns stats."""
    np = _np()
    name = anim.get_name()[2:]
    src = unreal.load_asset('%s/A_%s_Src' % (SRC, name))
    fingers = [b + '_' + s for s in 'lr' for b in _HAND_DST[1:]]
    frames = rt._frames(anim, extra=fingers)
    K = len(frames['hand_l'][1])
    S = _src_points(src)
    if len(S) != K:     # never seen; resample by time just in case
        S = S[np.round(np.linspace(0, len(S) - 1, K)).astype(int)]
    arm_bones = [b for s in 'lr' for b in rt._ARMS[s][1:]]
    backup = _contact_backup(name)
    if os.path.exists(backup):
        saved = np.load(backup)
        loc = {b: saved[b] for b in arm_bones}
        if len(loc[arm_bones[0]]) != K:
            raise RuntimeError('%s does not match %s; delete it' % (backup, name))
    else:
        loc = {b: frames['_local'][b][0].copy() for b in arm_bones}
        if save:
            os.makedirs(os.path.dirname(backup), exist_ok=True)
            np.savez_compressed(backup, **loc)
    chains = {s: rt._chain(frames, s, {b: loc[b] for b in rt._ARMS[s][1:]}) for s in 'lr'}
    k = hand_ratio()
    Bs = _body_frame(S[:, 0], S[:, 1], S[:, 2], S[:, 3])
    Bv = _body_frame(chains['l'][0][1], chains['r'][0][1], frames['pelvis'][1], frames['neck_01'][1])
    n = len(_HAND_SRC)
    # Hand points in each body frame (Vivian's as FK puts them: fingers move rigidly with the wrist under the IK).
    Sl = np.einsum('kji,kpj->kpi', Bs, S[:, 4:4 + n]) * k
    Sr = np.einsum('kji,kpj->kpi', Bs, S[:, 4 + n:4 + 2 * n]) * k
    # Fingers as evaluated, moved with the wrist to where the starting (backed-up) arms put it: hand world rotations
    # are the same either way, so the fingers only shift.
    fr = lambda s: (np.stack([frames['%s_%s' % (b, s)][1] for b in _HAND_DST], 1) - frames['hand_' + s][1][:, None]
                    + chains[s][2][1][:, None])
    Vl = np.einsum('kji,kpj->kpi', Bv, fr('l'))
    Vr = np.einsum('kji,kpj->kpi', Bv, fr('r'))
    want = Sr[:, :, None] - Sl[:, None]               # (K, 5, 5, 3): every right point minus every left point
    have = Vr[:, :, None] - Vl[:, None]
    dist = np.linalg.norm(want, axis=-1)
    q = np.exp(-dist / CONTACT_FOCUS)
    # The right hand's translation relative to the left that best reproduces the trainer's closest point pairs.
    fit = np.sum(q[..., None] * (want - have), (1, 2)) / np.sum(q, (1, 2))[:, None]
    d = dist.min(axis=(1, 2)) + 10.0                 # nearest point pair, as a wrist-like distance
    u = np.clip((CONTACT_NEAR[1] - d) / (CONTACT_NEAR[1] - CONTACT_NEAR[0]), 0, 1)
    w = u * u * (3 - 2 * u)
    delta = rt._gauss(np.einsum('kij,kj->ki', Bv, w[:, None] * fit), CONTACT_SMOOTH)
    local, new = {}, {}
    for s, half in (('r', 0.5), ('l', -0.5)):
        new[s] = rt._ik(chains[s], half * delta)
        local.update(rt._local_rot(frames, s, new[s]))
    # Error of the closest pair (the contact) before and after, where the hands are close.
    moved = np.einsum('kji,kj->ki', Bv, (new['r'][2][1] - chains['r'][2][1]) - (new['l'][2][1] - chains['l'][2][1]))
    near = w > 0.5
    best = np.argmin(dist.reshape(K, -1), 1)
    e = (want - have).reshape(K, -1, 3)[np.arange(K), best]
    err0 = np.linalg.norm(e, axis=1)
    err1 = np.linalg.norm(e - moved, axis=1)
    stats = dict(name=name, near=float(near.mean()), moved=float(np.linalg.norm(delta, axis=1).max() / 2),
                 err_before=float(np.percentile(err0[near], 95)) if near.any() else 0.0,
                 err_after=float(np.percentile(err1[near], 95)) if near.any() else 0.0)
    if save:
        rt._write_arms(anim, frames, local, 'ISL hand contacts')
    return stats


def fix_all_hand_contacts(names=None, log=print):
    """fix_hand_contacts on every clip in /Game/Signs/Clips (or the given names)."""
    import time
    names = names or sorted(str(a.asset_name)[2:] for a in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path(CLIPS))
    out = []
    for n, name in enumerate(names):
        t = time.time()
        try:
            r = fix_hand_contacts(unreal.load_asset('%s/A_%s' % (CLIPS, name)))
            out.append(r)
            log('%d/%d %s: hands close %.0f%% of frames, wrist offset error p95 %.1f -> %.1f cm, wrists moved <= %.1f cm (%.1f s)'
                % (n + 1, len(names), name, r['near'] * 100, r['err_before'], r['err_after'], r['moved'], time.time() - t))
        except Exception as e:
            log('%d/%d %s: FAILED %s' % (n + 1, len(names), name, e))
    return out


REST = ROOT + '/A_ISL_Rest'          # one-frame rest pose (hands down, palms to the thighs), used by ABP_ISL too
REST_SOURCE = ('/Game/OldRetarget/greedy_Anim', 3.16)


def make_rest(source=REST_SOURCE):
    """A_ISL_Rest: the pose of source (anim, seconds) as a 2-key AnimSequence on Vivian's skeleton, no curves."""
    path, t = source
    src = unreal.load_asset(path)
    if eal.does_asset_exist(REST):
        eal.delete_asset(REST)
    rest = eal.duplicate_asset(path, REST)
    fps = AL.get_num_frames(src) / src.get_play_length()
    frame = int(round(t * fps))
    bones = [str(b) for b in _track_names(rest)]
    poses = AL.get_bone_poses_for_frame(src, bones, frame, False)
    ctrl = rest.get_editor_property('controller')
    ctrl.open_bracket('ISL rest pose', False)
    ctrl.set_number_of_frames(unreal.FrameNumber(1), False)
    for b, p in zip(bones, poses):
        ctrl.set_bone_track_keys(b, [p.translation] * 2, [p.rotation] * 2, [p.scale3d] * 2, False)
    ctrl.remove_all_curves_of_type(unreal.RawCurveTrackTypes.RCT_FLOAT, False)
    ctrl.close_bracket(False)
    eal.save_loaded_asset(rest)
    return rest


ARM_KEYS = ('clavicle', 'upperarm', 'lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky')


def _is_arm(b):
    return any(k in b for k in ARM_KEYS) and 'toe' not in b


def make_rest_upright():
    """A_ISL_Rest made upright: Vivian's bind pose for root, pelvis, legs, spine, neck and head (the old rest,
    greedy_Anim's, had bent knees and a slumped spine, and the sign clips are calibrated to this pose), the old
    rest's hanging arms (palms to the thighs) kept. Re-run fix_clip_root on the clips afterwards."""
    APE = rt.APE
    rest = unreal.load_asset(REST)
    bones = _track_names(rest)
    old = dict(zip(bones, AL.get_bone_poses_for_frame(rest, bones, 0, False)))
    ref = APE.get_reference_pose(unreal.load_asset(rt.TARGET_MESH).get_editor_property('skeleton'))
    ctrl = rest.get_editor_property('controller')
    ctrl.open_bracket('ISL rest pose upright', False)
    for b in bones:
        p = old[b] if _is_arm(b) else APE.get_ref_bone_pose(ref, b, unreal.AnimPoseSpaces.LOCAL)
        ctrl.set_bone_track_keys(b, [p.translation] * 2, [p.rotation] * 2, [p.scale3d] * 2, False)
    ctrl.close_bracket(False)
    eal.save_loaded_asset(rest)
    _rest_wrists.clear()
    W = _wrists(rest, ('pelvis', 'neck_01', 'head', 'hand_l', 'hand_r', 'foot_l'))[0]
    print('  rest upright: pelvis %.0f, neck %.0f, head %.0f, hands %.0f/%.0f, foot %.0f cm high' % tuple(W[:, 2]))
    return rest


def _track_names(anim):
    return [str(b) for b in AL.get_animation_track_names(anim)]


# --- Clip analysis -------------------------------------------------------------------------------------------------
INDEX_FILE = os.path.join(_project_dir(), 'Content', 'SignData', 'sign_index.json')
LEAVE_REST = 5.0         # cm a wrist moves from the rest pose before the motion counts as started
SIGN_SPACE = 0.6         # fraction of the clip's largest wrist distance from rest where the sign proper starts/ends
TPOSE_SIDE = 45.0        # cm a wrist sideways from the spine: a T-pose frame (Rokoko starts some clips in one)
STILL = 12.0             # cm/s: wrists and fingertips all slower than this are holding the sign, not making it
HOLD_KEEP = 0.30         # s of a hold kept after the last movement (the final handshape needs to be seen)
LETTER_KEEP = 0.45       # s a letter with no movement at all is shown for
_TIPS = ('index_03', 'thumb_03', 'pinky_03')


def _np():
    return rt._np()


def _wrists(anim, bones=('hand_l', 'hand_r', 'spine_03'), frames=None):
    """(K, len(bones), 3) component-space positions of bones on Vivian, every key of the clip (or the first frames)."""
    np = _np()
    opts = unreal.AnimPoseEvaluationOptions()
    opts.set_editor_property('evaluation_type', unreal.AnimDataEvalType.RAW)
    opts.set_editor_property('optional_skeletal_mesh', unreal.load_asset(rt.TARGET_MESH))
    keys = AL.get_num_frames(anim) + 1
    if frames:
        keys = min(keys, frames)
    out = np.empty((keys, len(bones), 3))
    for f in range(keys):
        pose = rt.APE.get_anim_pose_at_frame(anim, f, opts)
        for j, b in enumerate(bones):
            t = rt.APE.get_bone_pose(pose, b, unreal.AnimPoseSpaces.WORLD).translation
            out[f, j] = (t.x, t.y, t.z)
    return out


_rest_wrists = {}


def rest_wrists():
    if 'w' not in _rest_wrists:
        _rest_wrists['w'] = _wrists(unreal.load_asset(REST))[0]
    return _rest_wrists['w']


def analyse(anim):
    """Marks of one clip in seconds: motion start (a wrist leaves the rest pose), sign start (it reaches signing
    space, SIGN_SPACE of its largest distance from rest), sign end and motion end; plus checks."""
    np = _np()
    W = _wrists(anim, ('hand_l', 'hand_r', 'spine_03') + tuple('%s_%s' % (t, h) for h in 'lr' for t in _TIPS))
    keys = len(W)
    fps = (keys - 1) / anim.get_play_length()
    side = np.abs(W[:, :2, 0] - W[:, 2:3, 0])                          # sideways from spine_03 (X is her side)
    tpose = (side > TPOSE_SIDE).all(axis=1)
    lead = int(np.argmin(tpose)) if tpose.any() else 0
    # The clip's own rest: where the trainer stands still before signing (fix_clip_root's calibration window).
    w0, w1 = lead + int(CALIBRATE[0] * fps), lead + int(CALIBRATE[1] * fps)
    rest = W[w0:w1 + 1].mean(axis=0)
    d = np.linalg.norm(W[:, :2] - rest[None, :2], axis=2)            # (K, 2) per hand
    d[tpose] = 0.0
    k = max(1, int(round(0.05 * fps)))
    ds = np.stack([np.convolve(np.pad(d[:, h], k, mode='edge'), np.ones(2 * k + 1) / (2 * k + 1), 'valid') for h in range(2)], 1)
    peak = ds.max(axis=0)
    dom = int(np.argmax(peak))
    active = [h for h in range(2) if peak[h] >= 0.5 * peak[dom]]
    D = ds[:, active].max(axis=1)
    dmax = D.max()
    inside = np.nonzero(D >= SIGN_SPACE * dmax)[0]
    s0, s1 = inside[0], inside[-1]
    moving = np.nonzero(D >= min(LEAVE_REST, 0.3 * dmax))[0]
    m0 = moving[0] if len(moving) else s0
    m1 = moving[-1] if len(moving) else s1
    m0 = max(m0, lead + 1)      # never inside the leading T-pose
    m1 = min(m1, keys - 1)
    # Holds: the trainer forms the sign, then holds it ~1-3 s before lowering her hands (a dictionary recording).
    # c0..c1 is the sign itself: from where the hands start making it to the end of its last movement plus
    # HOLD_KEEP; d0 is where the hands start down again. Held stretches (s0..c0, c1..d0) are skipped in playback.
    pts = []
    for h in active:
        pts += [h] + [3 + 3 * h + i for i in range(3)]
    V = np.linalg.norm(np.diff(W[:, pts], axis=0), axis=2) * fps          # (K-1, P) cm/s
    V = np.vstack([V[:1], V])
    k2 = max(1, int(round(0.04 * fps)))
    Vs = np.stack([np.convolve(np.pad(V[:, j], k2, mode='edge'), np.ones(2 * k2 + 1) / (2 * k2 + 1), 'valid') for j in range(V.shape[1])], 1)
    moving_now = Vs.max(axis=1) > STILL
    moving_now[tpose] = True
    keep = int(round(HOLD_KEEP * fps))
    # The final hold: the last still stretch (>= 0.2 s) that starts inside signing space. The sign ends HOLD_KEEP
    # into it; the hands start down where it ends.
    c0, c1, d0 = s0, s1, s1
    i = s0
    runs = []
    while i <= m1:
        if not moving_now[i]:
            j = i
            while j + 1 <= m1 and not moving_now[j + 1]:
                j += 1
            if j - i >= int(0.2 * fps) and i < s1:
                runs.append((i, j))
            i = j + 1
        else:
            i += 1
    if runs:
        h0, h1 = runs[-1]
        c1 = max(s0 + int(round(LETTER_KEEP * fps)), min(h0 + keep, h1))
        d0 = max(c1, h1)
    else:
        # No still hold (the signer flows into the drop): the sign ends at the last slow-down before the drop, a
        # speed minimum under half the drop's peak speed. Otherwise s1 would be used, with the hands already 40%
        # of the way down.
        v = Vs.max(axis=1)
        drop_peak = v[max(s0, s1 - int(0.2 * fps)):m1 + 1].max() if m1 > s0 else v.max()
        lo_i = s0 + int(round(LETTER_KEEP * fps))
        cands = [i for i in range(max(lo_i, 1), min(s1, keys - 2) + 1)
                 if v[i] <= v[i - 1] and v[i] <= v[i + 1] and v[i] < 0.5 * drop_peak]
        if cands:
            c1 = d0 = cands[-1]
    # The clip ends in a T-pose too: nothing after the last frame before it is played.
    last = keys - 1
    while last > 0 and tpose[last]:
        last -= 1
    m1 = min(m1, last)
    d0 = min(d0, m1)
    c1 = min(c1, d0)
    return dict(m0=m0 / fps, s0=s0 / fps, c0=c0 / fps, c1=c1 / fps, d0=d0 / fps, s1=s1 / fps, m1=m1 / fps,
                length=last / fps, fps=round(fps), reach=round(float(dmax), 1), hands=''.join('lr'[h] for h in active),
                tpose=int(tpose.sum()))


# --- Baking a plan into one animation ---------------------------------------------------------------------------------
_clip_cache = {}
HEAD_BONES = ('neck_01', 'neck_02', 'head')
HEAD_KEEP = 0.4


def _clip_data(path, bones, curves):
    """Local transforms (K, B, 10: quat xyzw, translation, scale) of bones and float curves (K, C) of a clip at its
    keys, and its key rate. Curves the clip lacks are 0. Cached per clip path."""
    np = _np()
    if path in _clip_cache:
        return _clip_cache[path]
    anim = unreal.load_asset(path)
    keys = AL.get_num_frames(anim) + 1
    fps = (keys - 1) / anim.get_play_length() if anim.get_play_length() > 0 else 60.0
    X = np.empty((keys, len(bones), 10))
    # One pose evaluation per key, then per-bone reads (get_bone_poses_for_frame with all 342 bones is far slower).
    opts = unreal.AnimPoseEvaluationOptions()
    opts.set_editor_property('evaluation_type', unreal.AnimDataEvalType.RAW)
    LOC = unreal.AnimPoseSpaces.LOCAL
    get = rt.APE.get_bone_pose
    for f in range(keys):
        pose = rt.APE.get_anim_pose_at_frame(anim, f, opts)
        row = X[f]
        for j, b in enumerate(bones):
            p = get(pose, b, LOC)
            q, t, s = p.rotation, p.translation, p.scale3d
            row[j] = (q.x, q.y, q.z, q.w, t.x, t.y, t.z, s.x, s.y, s.z)
    C = np.zeros((keys, len(curves)))
    have = set(str(c) for c in AL.get_animation_curve_names(anim, unreal.RawCurveTrackTypes.RCT_FLOAT))
    times = np.arange(keys) / fps
    for j, c in enumerate(curves):
        if c in have:
            kt, kv = AL.get_float_keys(anim, c)
            if len(kt):
                C[:, j] = np.interp(times, np.array(kt), np.array(kv))
    _clip_cache[path] = (X, C, fps)
    print('    read %s (%d keys), %d clips cached' % (path.rsplit('/', 1)[1], keys, len(_clip_cache)))
    return _clip_cache[path]


def _smooth(x):
    """Quintic ease 0..1 (zero velocity and acceleration at both ends)."""
    np = _np()
    x = np.clip(x, 0.0, 1.0)
    return x * x * x * (x * (6 * x - 15) + 10)


def _sample(X, C, fps, u):
    """Clip transforms and curves at clip seconds u (array), linearly between keys (quaternions nlerped)."""
    np = _np()
    f = np.clip(u * fps, 0, len(X) - 1)
    i0 = np.floor(f).astype(int)
    i1 = np.minimum(i0 + 1, len(X) - 1)
    a = (f - i0)[:, None, None]
    A, B = X[i0], X[i1]
    q1 = B[..., :4] * np.sign(np.sum(A[..., :4] * B[..., :4], axis=-1, keepdims=True) + 1e-12)
    out = A * (1 - a) + np.concatenate([q1, B[..., 4:]], -1) * a
    out[..., :4] /= np.linalg.norm(out[..., :4], axis=-1, keepdims=True)
    c = C[i0] * (1 - a[:, :, 0]) + C[i1] * a[:, :, 0]
    return out, c


def bake(segments, out_path, length_s, clip_paths, fps=None, template=None, steady_height=False):
    """segments: isl_schedule.segments output (key or None for rest, lesson t0, t1, clip seconds at t0, rate).
    clip_paths: {key: clip asset path}. Writes out_path, an AnimSequence of length_s on Vivian's skeleton holding
    the rest pose wherever no sign plays. Consecutive segments crossfade over their overlap.
    fps: the bake's key rate; None = the template clip's own rate (60 for the dictionary clips). On UE 5.9 the
    duplicated template keeps its own rate whatever set_frame_rate asks, so a 60 fps bake of a 30 fps clip came out
    twice as long (2026-12-15); a bake whose key count is off now raises.
    steady_height (owner Saranya, 2026-12-06): pelvis, spine, neck and head keep Vivian's own bone offsets in every frame.
    The clips carry the trainer's proportions (pelvis ~10 cm lower), so without this she sinks ~8 cm when a sign starts
    and pops back up in every pause."""
    np = _np()
    template = template or clip_paths[next(k for k, *_ in segments if k)]
    if eal.does_asset_exist(out_path):
        eal.delete_asset(out_path)
    anim = eal.duplicate_asset(template, out_path)
    if fps is None:
        fps = int(round(AL.get_num_frames(anim) / anim.get_play_length()))
    bones = [str(b) for b in _track_names(anim)]
    curves = sorted({str(c) for k, *_ in segments if k for c in
                     AL.get_animation_curve_names(unreal.load_asset(clip_paths[k]), unreal.RawCurveTrackTypes.RCT_FLOAT)})
    N = int(round(length_s * fps)) + 1
    t = np.arange(N) / fps
    rX, rC, _ = _clip_data(REST, bones, curves)
    acc = np.zeros((N, len(bones), 10))
    accC = np.zeros((N, len(curves)))
    wsum = np.zeros(N)
    segs = sorted(segments, key=lambda s: s[1])
    # Close holes: a segment that ends before the next starts is held (clip time clamps) until the overlap.
    segs = [list(s) for s in segs]
    for k in range(len(segs) - 1):
        if segs[k][2] < segs[k + 1][1] + 0.05:
            segs[k][2] = segs[k + 1][1] + 0.05
    ref = np.tile(rX[0], (N, 1, 1))
    for k, (key, t0, t1, u0, rate, lo, hi) in enumerate(segs):
        i = np.nonzero((t >= t0) & (t <= t1))[0]
        if not len(i):
            continue
        w = np.ones(len(i))
        if k > 0 and segs[k - 1][2] > t0:
            w *= _smooth((t[i] - t0) / max(1e-3, segs[k - 1][2] - t0))
        if k + 1 < len(segs) and segs[k + 1][1] < t1:
            w *= 1 - _smooth((t[i] - segs[k + 1][1]) / max(1e-3, t1 - segs[k + 1][1]))
        if key is None:
            P, c = np.tile(rX[0], (len(i), 1, 1)), np.zeros((len(i), len(curves)))
        else:
            X, C, cf = _clip_data(clip_paths[key], bones, curves)
            P, c = _sample(X, C, cf, np.clip(u0 + (t[i] - t0) * rate, lo, hi))
        P = P.copy()
        P[..., :4] *= np.sign(np.sum(P[..., :4] * ref[i, :, :4], axis=-1, keepdims=True) + 1e-12)
        acc[i] += P * w[:, None, None]
        accC[i] += c * w[:, None]
        wsum[i] += w
    empty = wsum < 1e-6
    acc[empty] = rX[0]
    wsum[empty] = 1.0
    acc /= wsum[:, None, None]
    accC /= wsum[:, None]
    acc[..., :4] /= np.linalg.norm(acc[..., :4], axis=-1, keepdims=True)
    # Standing height: the clips' root is zeroed, but the rest pose (whose pelvis and legs they use) stands on a root
    # raised ~5 cm; without it she stood 5 cm low, knees bent.
    if 'root' in bones:
        acc[:, bones.index('root')] = rX[0, bones.index('root')]
    if steady_height:
        for j, b in enumerate(bones):
            if b == 'pelvis' or b.startswith(('spine_', 'neck_')) or b == 'head':
                acc[:, j, 4:7] = rX[0, j, 4:7]
    # Head: the trainer looks down at her hands in these dictionary recordings; keep HEAD_KEEP of the neck and head
    # movement (relative to the rest pose) so she mostly faces the viewer.
    for b in HEAD_BONES:
        if b in bones:
            j = bones.index(b)
            r = np.broadcast_to(rX[0, j, :4], acc[:, j, :4].shape)
            q = acc[:, j, :4] * np.sign(np.sum(acc[:, j, :4] * r, -1, keepdims=True) + 1e-12)
            q = r * (1 - HEAD_KEEP) + q * HEAD_KEEP
            acc[:, j, :4] = q / np.linalg.norm(q, axis=-1, keepdims=True)
    # Face: the trainer's phone capture looks down (at a screen) with half-open blinks, like Video 7's interpreter;
    # rokoko_take.face_curves recentres the gaze on the camera, closes blinks, sets a neutral brow and opens the jaw more.
    have = {c: j for j, c in enumerate(curves)}
    need = [n % s for n in ('eyeLookUp%s', 'eyeLookDown%s', 'eyeLookOut%s', 'eyeLookIn%s', 'eyeBlink%s', 'eyeSquint%s',
                            'browOuterUp%s', 'browDown%s') for s in ('Left', 'Right')] + ['browInnerUp', 'jawOpen']
    if all(n in have for n in need):
        fixed, notes = rt.face_curves({n: accC[:, have[n]].copy() for n in need})
        # Both eyes blink together: the phone capture closes them unevenly, which showed as a wink (2026-12-15).
        both = np.minimum(fixed['eyeBlinkLeft'], fixed['eyeBlinkRight'])
        fixed['eyeBlinkLeft'], fixed['eyeBlinkRight'] = both, both.copy()
        for n, v in fixed.items():
            if n in have:
                accC[:, have[n]] = v
        for n in notes:
            print('  face: ' + n)
    ctrl = anim.get_editor_property('controller')
    ctrl.open_bracket('ISL sign bake', False)
    ctrl.set_frame_rate(unreal.FrameRate(fps, 1), False)
    ctrl.set_number_of_frames(unreal.FrameNumber(N - 1), False)
    moving = 0
    for j, b in enumerate(bones):
        P = acc[:, j]
        if np.abs(P - P[:1]).max() < 1e-5:
            # A bone that never moves (most correctives and the legs): one key object, repeated.
            q, v, sc = P[0, :4].tolist(), P[0, 4:7].tolist(), P[0, 7:].tolist()
            ctrl.set_bone_track_keys(b, [unreal.Vector(*v)] * N, [unreal.Quat(*q)] * N, [unreal.Vector(*sc)] * N, False)
            continue
        moving += 1
        ctrl.set_bone_track_keys(b, [unreal.Vector(*v) for v in P[:, 4:7].tolist()], [unreal.Quat(*v) for v in P[:, :4].tolist()],
                                 [unreal.Vector(*v) for v in P[:, 7:].tolist()], False)
    ctrl.remove_all_curves_of_type(unreal.RawCurveTrackTypes.RCT_FLOAT, False)
    step = max(1, fps // 30)            # face curves keyed at 30 fps
    for j, c in enumerate(curves):
        if c.startswith('_') or np.abs(accC[:, j]).max() < 1e-3:
            continue
        rt._set_float_curve(anim, ctrl, c, t[::step].tolist(), accC[::step, j].tolist())
    print('  %d of %d bone tracks move' % (moving, len(bones)))
    ctrl.close_bracket(False)
    got = AL.get_num_frames(anim) + 1
    if got != N or abs(anim.get_play_length() - (N - 1) / fps) > 0.5 / fps:
        raise RuntimeError('bake: %s has %d keys over %.2f s, expected %d at %d fps (the engine kept another frame rate; '
                           'bake at the clip\'s own rate, fps=None)' % (out_path, got, anim.get_play_length(), N, fps))
    eal.save_loaded_asset(anim)
    print('  %s: %d keys at %d fps, %d bones, %d curves, %d segments' % (out_path, N, fps, len(bones), len(curves), len(segs)))
    return anim


# --- Sign index ------------------------------------------------------------------------------------------------------
def load_index():
    if not os.path.exists(INDEX_FILE):
        return {}
    with open(INDEX_FILE, encoding='utf-8') as stream:
        return json.load(stream)


def save_index(index):
    os.makedirs(os.path.dirname(INDEX_FILE), exist_ok=True)
    json.dump(index, open(INDEX_FILE, 'w', encoding='utf-8'), indent=1, sort_keys=True)


MIN_CLIP = 2.5     # s: shorter recordings are cut off mid-sign (Talk 0.72 s, Clip 0.53 s, Action_v1 0.87 s, About 2.45 s)


def _default_variant(clips):
    """clips: {name: marks}. Re-recordings first (the trainer redid those: _Talk_1, Shoe_Updated), then the plain
    recording, numbered takes (Not_1), copies (After_v1); recordings shorter than MIN_CLIP only if nothing else."""
    def rank(c):
        tail = c.split('_', 1)[1] if '_' in c else ''
        return (clips[c]['length'] < MIN_CLIP, 'redo' not in tail, bool(tail), '_v' in '_' + tail, c)
    return sorted(clips, key=rank)[0]


def analyse_all(items=None, log=None, reset_use=False):
    """Marks of every clip in /Game/Signs/Clips into sign_index.json:
    {key: {'use': clip name, 'clips': {name: marks}}}. 'use' picks the variant that is signed; edit it to choose
    another. Choices already made are kept."""
    index = load_index()
    items = items or list_fbx()
    for n, (key, name, fbx) in enumerate(items):
        path = '%s/A_%s' % (CLIPS, name)
        if not eal.does_asset_exist(path):
            continue
        m = analyse(unreal.load_asset(path))
        m['path'] = path
        e = index.setdefault(key, {'clips': {}})
        e['clips'][name] = m
        if log:
            log('%d/%d %s %s' % (n + 1, len(items), name, m))
    for key, e in index.items():
        if reset_use or e.get('use') not in e['clips']:
            e['use'] = _default_variant(e['clips'])
    save_index(index)
    return index


def marks(index=None):
    """{key: (motion start, sign start, core start, core end, drop start, motion end, length)} of the chosen
    variants, and {key: path}."""
    index = index or load_index()
    m, paths = {}, {}
    for key, e in index.items():
        c = e['clips'][e['use']]
        m[key] = (c['m0'], c['s0'], c['c0'], c['c1'], c['d0'], c['m1'], c['length'])
        paths[key] = c['path']
    return m, paths


# --- A lesson, signed ------------------------------------------------------------------------------------------------
def lesson_folder(take):
    return '%s/%s' % (ROOT, take)


def _reload(mod):
    import importlib
    return importlib.reload(mod)


def plan_lesson(take='Video7', youtube_id='aN1dAHdHsLg', *, bounds=None):
    """Plan the paired dataset lesson. Bounds are inclusive, one-based cue positions for review."""
    matches = [row for row in lessons() if row[2] == youtube_id]
    if len(matches) != 1 or not all(matches[0][3:]):
        raise ValueError('Expected a single dataset lesson with a subtitle and a local video')
    n, _, _, srt, video = matches[0]
    return plan_srt(srt, video, mode='bilingual', number=n, bounds=bounds)


def sign_lesson(take='Video7', youtube_id='aN1dAHdHsLg', clipping=True, sequence=True):
    """Plan the lesson's gloss, bake it to /Game/Signs/<take>/A_<take>_Signs, keep the hands out of her body and
    build LS_<take>_Signs (lesson audio, a marker per gloss line, StudioCam). Writes Saved/Signs/<take>_plan.json."""
    p = plan_lesson(take, youtube_id)
    anim = bake(p['segments'], '%s/A_%s_Signs' % (lesson_folder(take), take), p['length'], p['paths'])
    if clipping:
        fix_baked_clipping(anim)
    write_plan(take, p)
    _summary(p['signs'], p['report'])
    if sequence:
        build_sign_sequence(take, anim, p['blocks'], p['length'])
    return anim, p


def write_plan(take, p):
    out = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'Signs')
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, '%s_plan.json' % take)
    record = dict(srt=p['srt'], video=p['video'], length=p['length'], lesson=p.get('lesson'),
                   signs=[dict(key=s.key, word=s.word, kind=s.kind, block=s.block, t0=s.t0, t1=s.t1, rate=s.rate) for s in p['signs']],
                   blocks=[dict(start=b[0], end=b[1], english=b[2], gloss=b[3], **{k: v for k, v in r.items() if k not in ('block', 'start')})
                           for b, r in zip(p['blocks'], p['report'])],
                   segments=p['segments'])
    with open(path, 'w', encoding='utf-8') as stream:
        json.dump(record, stream, indent=1)
    return path


def _summary(signs, report):
    rated = [r for r in report if r['rate']]
    lags = [r['lag'] for r in rated]
    rates = [s.rate for s in signs]
    print('  %d signs in %d blocks; rate mean %.2f, max %.2f; core start behind its block: mean %.2f s, max %.2f s' % (
        len(signs), len(rated), sum(rates) / len(rates), max(rates), sum(lags) / len(lags), max(lags)))
    skipped = {}
    for r in report:
        for w in r['skipped']:
            skipped[w] = skipped.get(w, 0) + 1
    print('  skipped: %s' % sorted(skipped.items(), key=lambda x: -x[1]))


def fix_baked_clipping(anim):
    """rokoko_take's clipping fix (rest, hand and elbow passes) on a baked lesson, starting from the bake itself
    (a bake is remade whole, so there is no saved original to go back to)."""
    body = rt._body()
    frames = rt._frames(anim, body.hand_bones)
    orig = {b: frames['_local'][b][0].copy() for s in 'lr' for b in rt._ARMS[s][1:]}
    r = rt._fix(body, frames, orig)
    rt._report(anim.get_name(), body, frames, r)
    rt._write_arms(anim, frames, r['local'], 'ISL sign clipping fix')
    return r


# --- One new trainer recording as its own short video (owner Saranya, 2026-12-15) -------------------------------------
# Neutral stance -> blend into the formed sign -> the sign at its recorded speed -> hold -> blend back -> neutral stance,
# as in alphabet_plan (the clip's own lift and drop looked like a punch, 2026-12-05). Vivian keeps one height
# (steady_height) and HEAD_KEEP of the head movement, like the lesson bakes.
ONE_START = 1.5      # s of neutral stance before the sign starts blending in
ONE_IN = 0.9         # s blend from the neutral stance into the formed sign
ONE_HOLD = 0.6       # s the last formed shape is held
ONE_OUT = 0.9        # s blend back to the neutral stance
ONE_END = 1.5        # s of neutral stance at the end
ONE_NEAR = 8.0       # cm: the sign is formed where every signing wrist is within this of its highest point (alphabet_plan)
NEUTRAL_EASE = 0.6   # s the arms ease into / out of the untouched neutral stance around each neutral stretch


def import_one(take, fbx, folder=None):
    """One trainer FBX (Mixamo skeleton, any frame rate) -> /Game/Signs/Source/A_<take>_Src and
    <folder>/A_<take> (default /Game/Signs/<take>; retargeted to Vivian, calibrated, two-handed contacts fixed).
    /Game/Signs/Clips and sign_index.json are not touched."""
    folder = folder or lesson_folder(take)
    if not eal.does_directory_exist(folder):
        eal.make_directory(folder)
    mesh = source_mesh()
    src = 'A_%s_Src' % take
    _legacy_fbx(lambda: rt._import(fbx, SRC, src, mesh.get_editor_property('skeleton')))
    raw = unreal.load_asset('%s/%s' % (SRC, src))
    dst = '%s/A_%s' % (folder, take)
    if eal.does_asset_exist(dst):
        eal.delete_asset(dst)
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    made = rt.duplicate_and_retarget([ar.get_asset_by_object_path(raw.get_path_name())], mesh,
                                     unreal.load_asset(rt.TARGET_MESH), retargeter(), '_Src')
    if str(made[0].package_name) != dst:
        eal.rename_asset(str(made[0].package_name), dst)
    anim = unreal.load_asset(dst)
    fix_clip_root(anim)
    if os.path.exists(_contact_backup(take)):
        os.remove(_contact_backup(take))      # the arms are new
    fix_hand_contacts(anim)
    return anim


def formed_window(anim, m=None):
    """(start, end) clip seconds where the sign is formed: inside signing space (analyse's s0..s1), every signing
    wrist within ONE_NEAR of its highest point there (alphabet_plan.formed_cores)."""
    np = _np()
    m = m or analyse(anim)
    W = _wrists(anim)
    fps = (len(W) - 1) / anim.get_play_length()
    hs = ['lr'.index(h) for h in m['hands']]
    f0, f1 = int(round(m['s0'] * fps)), int(round(m['s1'] * fps))
    z = W[f0:f1 + 1][:, hs, 2] - W[f0:f1 + 1][:, 2:3, 2]      # height above spine_03
    idx = np.nonzero(np.all(z >= z.max(axis=0) - ONE_NEAR, axis=1))[0]
    return (f0 + idx[0]) / fps, max((f0 + idx[-1]) / fps, (f0 + idx[0]) / fps + 0.3)


def _neutral_stance(anim, neutral, r, frames, idle=None):
    """In each neutral stretch the arms go back to the bake's own neutral stance (A_ISL_Rest, as before the clipping
    fix), eased over NEUTRAL_EASE: the rest pass swings hanging arms out, which looked like a boxer's stance.
    idle: {'l' or 'r': [(start, end)]} extra stretches for one arm only (the hand a one-handed sign doesn't use)."""
    np = _np()
    loc = r['local']
    t = np.arange(len(next(iter(loc.values())))) / frames['_fps']

    def weight(stretches):
        w = np.zeros(len(t))
        for a, b, *top in stretches:          # optional third value: how far towards the neutral stance (0..1)
            x = np.minimum(np.clip((t - (a - NEUTRAL_EASE)) / NEUTRAL_EASE, 0, 1),
                           np.clip(((b + NEUTRAL_EASE) - t) / NEUTRAL_EASE, 0, 1))
            w = np.maximum(w, x * x * (3 - 2 * x) * (top[0] if top else 1.0))
        return w
    w = weight(neutral)
    # An idle arm (one-handed sign) goes towards the neutral stance only as far as its hand stays out of her body: per
    # stretch the largest of top, 0.8 top ... 0 whose hand is no deeper than CLIP_MARGIN (rule 1: never inside her).
    idle = {s: list(v) for s, v in (idle or {}).items()}
    body = rt._body()
    for s in 'lr':
        for i, (a, b, *top) in enumerate(idle.get(s, [])):
            top = top[0] if top else 1.0
            fr = np.nonzero((t >= a - NEUTRAL_EASE) & (t <= b + NEUTRAL_EASE))[0]
            sub = rt._take(frames, fr)
            for f in (1.0, 0.8, 0.6, 0.4, 0.2, 0.0):
                ws = np.maximum(w, weight([(a, b, top * f)]))[fr]
                rot = {bn: rt._slerp(loc[bn][fr], frames['_local'][bn][0][fr], ws) for bn in rt._ARMS[s][1:]}
                deep = rt._hand_depth(body, sub, rt._chain(sub, s, rot), r['rel'][s][fr]).max()
                if f == 1.0:
                    deep_full = deep
                if deep <= rt.CLIP_MARGIN or f == 0.0:
                    break
            if f < 1.0:
                print('  idle %s arm %.2f-%.2f s: towards the neutral stance %.2f instead of %.2f (hand %.1f cm deep at %.2f, %.1f now)' % (
                    s, a, b, top * f, top, deep_full, top, deep))
            idle[s][i] = (a, b, top * f)
    side_w = {s: np.maximum(w, weight(idle.get(s, []))) for s in 'lr'}
    for b, q in loc.items():
        s = next((s for s in 'lr' if b in rt._ARMS[s]), None)
        loc[b] = rt._slerp(q, frames['_local'][b][0], side_w[s] if s else w)
    rt._write_arms(anim, frames, loc, 'ISL sign clipping fix + neutral stance')


def sign_one_clip(take, fbx, window=None, sequence=True):
    """One new trainer FBX as its own take: import_one, bake neutral -> sign -> neutral on Vivian's skeleton
    (/Game/Signs/<take>/A_<take>_Signs), clipping fix with the neutral stance kept, LS_<take>_Signs.
    window: (start, end) clip seconds of the formed sign, else formed_window. Render with render_many([take], 8)."""
    clip = import_one(take, fbx)
    m = analyse(clip)
    c0, c1 = window or formed_window(clip, m)
    print('  %s marks %s; formed %.2f-%.2f s' % (take, {k: round(v, 2) if isinstance(v, float) else v for k, v in m.items()}, c0, c1))
    t0 = ONE_START + ONE_IN                   # formed shape reached
    t1 = t0 + (c1 - c0)                       # the sign plays at its recorded speed
    total = t1 + ONE_HOLD + ONE_OUT + ONE_END
    key, path = take.lower(), clip.get_path_name().split('.')[0]
    segs = [(None, -1.0, t0, 0.0, 1.0, 0.0, 1e9),
            (key, ONE_START, t1 + ONE_HOLD + ONE_OUT, c0 - ONE_IN, 1.0, c0, c1),
            (None, t1 + ONE_HOLD, total + 1.0, 0.0, 1.0, 0.0, 1e9)]
    _clip_cache.pop(path, None)
    anim = bake(segs, '%s/A_%s_Signs' % (lesson_folder(take), take), total, {key: path}, steady_height=True)
    body = rt._body()
    frames = rt._frames(anim, body.hand_bones)
    orig = {b: frames['_local'][b][0].copy() for s in 'lr' for b in rt._ARMS[s][1:]}
    r = rt._fix(body, frames, orig)
    rt._report(anim.get_name(), body, frames, r)
    _neutral_stance(anim, [(0.0, ONE_START), (t1 + ONE_HOLD + ONE_OUT, total)], r, frames)
    print('  after the neutral stance:')
    rt.measure_clipping(anim)
    if sequence:
        build_sign_sequence(take, anim, [], total)
    return anim, dict(marks=m, window=(c0, c1), segments=segs, length=total)


def sign_clips(take, items, gap=1.0, sequence=True, idle_weight=1.0, reimport=True, hands_apart=True):
    """Several new trainer FBXs signed one after another in one take (owner Saranya, 2026-12-18: NEW ALPHABETS A-H).
    items: [(label, fbx)] in signing order; each is imported as <take><label> into /Game/Signs/<take>/.
    Each sign is placed as in sign_one_clip (blend in ONE_IN, formed sign at recorded speed, hold ONE_HOLD, blend out
    ONE_OUT) with `gap` s of full neutral stance between signs and ONE_START / ONE_END at the ends. One bake,
    clipping fix, neutral stance in every neutral stretch, LS_<take>_Signs.
    Returns (anim, info); info['signs'] = [(label, blend-in start, formed start, formed end, blend-out end)] s."""
    folder = lesson_folder(take)
    clips, signs, segs, neutral, idle = {}, [], [], [], {'l': [], 'r': []}
    t = ONE_START
    prev_out = None                            # (rest segment start) of the previous sign's blend-out
    for n, (label, fbx) in enumerate(items):
        name = '%s%s' % (take, label)
        clip = import_one(name, fbx, folder) if reimport else unreal.load_asset('%s/A_%s' % (folder, name))
        m = analyse(clip)
        c0, c1 = formed_window(clip, m)
        print('  %s marks %s; formed %.2f-%.2f s' % (name, {k: round(v, 2) if isinstance(v, float) else v
                                                         for k, v in m.items()}, c0, c1))
        key, path = name.lower(), clip.get_path_name().split('.')[0]
        _clip_cache.pop(path, None)
        clips[key] = path
        t_in = t                               # blend in starts
        t0 = t_in + ONE_IN                     # formed shape reached
        t1 = t0 + (c1 - c0)
        t_out = t1 + ONE_HOLD + ONE_OUT        # back in the neutral stance
        rest_from = -1.0 if prev_out is None else prev_out
        segs.append((None, rest_from, t0, 0.0, 1.0, 0.0, 1e9))
        neutral.append((0.0 if prev_out is None else prev_out + ONE_OUT, t_in))
        segs.append((key, t_in, t_out, c0 - ONE_IN, 1.0, c0, c1))
        signs.append((label, t_in, t0, t1 + ONE_HOLD, t_out))
        for s in 'lr':
            if s not in m['hands']:            # one-handed sign: the other arm stays in the neutral stance
                idle[s].append((t_in, t_out, idle_weight))
        prev_out = t1 + ONE_HOLD
        t = t_out + (gap if n + 1 < len(items) else ONE_END)
    total = t
    segs.append((None, prev_out, total + 1.0, 0.0, 1.0, 0.0, 1e9))
    neutral.append((prev_out + ONE_OUT, total))
    anim = bake(segs, '%s/A_%s_Signs' % (folder, take), total, clips, steady_height=True)
    body = rt._body()
    frames = rt._frames(anim, body.hand_bones)
    orig = {b: frames['_local'][b][0].copy() for s in 'lr' for b in rt._ARMS[s][1:]}
    r = rt._fix(body, frames, orig)
    rt._report(anim.get_name(), body, frames, r)
    _neutral_stance(anim, neutral, r, frames, idle)
    print('  idle arm towards the neutral stance: %s' % ({s: [tuple(round(float(x), 2) for x in st) for st in v]
                                                          for s, v in idle.items() if v},))
    overlap = None
    if hands_apart:
        # Apart, then out of her body, again: the body pass can take a hand back towards the other.
        for n in range(OVERLAP_ROUNDS):
            print('  one hand through the other (round %d):' % (n + 1))
            overlap = hand_overlap(anim, signs=signs)
            if (overlap['after'] <= OVERLAP_TOL).all():
                break
    print('  after the neutral stance%s:' % (' and the hand overlap fix' if hands_apart else ''))
    rt.measure_clipping(anim)
    if sequence:
        build_sign_sequence(take, anim, [], total)
    return anim, dict(signs=signs, segments=segs, neutral=neutral, length=total, overlap=overlap)


# One hand through the other (owner Saranya, 2026-12-18: "just ensure that one hand does not go through the other";
# fingers must not be bent). Each hand is modelled as capsules, one per finger bone (to the next joint; the last
# phalanx to an estimated tip) plus the palm, each as thick as Vivian's own skin points on that bone (median distance).
# The other hand's skin points (rt hand test points) deeper than OVERLAP_TOL inside a capsule are "through"; touching
# (skin on skin, within the tolerance) is a contact and is kept, as two-handed letters touch on purpose.
# The fix moves the two wrists apart, half each (two-bone IK; hand rotation and every finger joint untouched), by the
# smallest shift that clears, held OVERLAP_HOLD around each frame that needs it and Gaussian-eased (OVERLAP_EASE).
OVERLAP_TOL = 0.3        # cm a skin point may sit inside the other hand (capsule radii are medians: skin noise)
OVERLAP_MARGIN = 0.1     # cm beyond the tolerance the fix aims for
OVERLAP_NEAR = 40.0      # cm: wrists further apart than this cannot touch (hand ~18 cm)
OVERLAP_HOLD = 0.2       # s a push is held either side of the frames that need it
OVERLAP_EASE = 0.08      # s Gaussian sigma of the push over time
OVERLAP_ROUNDS = 4       # apart-then-body rounds at most
_TIP = 0.85              # last phalanx length as a fraction of the middle one (no tip bone)


def _hand_capsules(frames, side, hand_set, pts):
    """[(A (K,3), B (K,3), radius)] for one hand. pts: the hand's own posed skin points (K, N, 3) in hand_set order."""
    np = rt._np()
    n = lambda b: '%s_%s' % (b, side)
    P = lambda b: frames[n(b)][1]
    segs = {('hand_' + side): (frames['hand_' + side][1], P('middle_01'))}
    for f in ('index', 'middle', 'ring', 'pinky'):
        segs[n(f + '_metacarpal')] = (P(f + '_metacarpal'), P(f + '_01'))
        segs[n(f + '_01')] = (P(f + '_01'), P(f + '_02'))
        segs[n(f + '_02')] = (P(f + '_02'), P(f + '_03'))
        segs[n(f + '_03')] = (P(f + '_03'), P(f + '_03') + _TIP * (P(f + '_03') - P(f + '_02')))
    segs[n('thumb_01')] = (P('thumb_01'), P('thumb_02'))
    segs[n('thumb_02')] = (P('thumb_02'), P('thumb_03'))
    segs[n('thumb_03')] = (P('thumb_03'), P('thumb_03') + _TIP * (P('thumb_03') - P('thumb_02')))
    sample = slice(0, min(len(pts), 300), 10)
    # The palm is flat: its capsules (hand, metacarpals) take the palm's half thickness (skin points' distance along the
    # palm normal), not their distance in every direction, which counts the palm's width and covered fingers resting on it.
    H = frames['hand_' + side][1][sample]
    normal = rt._unit(np.cross(P('index_01')[sample] - H, P('pinky_01')[sample] - H))[:, None, :]
    palm = {'hand_' + side} | {n(f + '_metacarpal') for f in ('index', 'middle', 'ring', 'pinky')}
    radius, start = {}, 0
    for bone, loc, _ in hand_set:
        k = len(loc)
        if bone in segs:
            A, B = segs[bone]
            p = pts[sample, start:start + k]
            d, c = rt._seg_dist(p, A[sample], B[sample])
            if bone in palm:
                d = np.abs(np.sum((p - c) * normal, -1))
            radius[bone] = float(np.median(d))
        start += k
    return [(A, B, float(np.clip(radius.get(b, 0.8), 0.5, 2.0))) for b, (A, B) in segs.items()]


def _sink(P, caps):
    """How deep points P (k, N, 3) sit inside the capsules (cm, negative outside) and the way out of the deepest one."""
    np = rt._np()
    best = np.full(P.shape[:2], -np.inf)
    out = np.zeros(P.shape)
    for A, B, r in caps:
        d, c = rt._seg_dist(P, A, B)
        dep = r - d
        better = dep > best
        best = np.where(better, dep, best)
        out = np.where(better[..., None], (P - c) / np.maximum(d, 1e-6)[..., None], out)
    return best, out


def _overlap(pts, caps, idx, d):
    """Per frame in idx, with the left hand shifted by +d/2 and the right by -d/2 (d (len(idx), 3)): the deepest point
    of either hand inside the other (cm) and the direction that separates them (for the left hand; the right goes the
    other way)."""
    np = rt._np()
    capsh = {s: [(A[idx] + sg * d / 2, B[idx] + sg * d / 2, r) for A, B, r in caps[s]] for s, sg in (('l', 1), ('r', -1))}
    dl, nl = _sink(pts['l'][idx] + d[:, None] / 2, capsh['r'])      # left points in the right hand
    dr, nr = _sink(pts['r'][idx] - d[:, None] / 2, capsh['l'])      # right points in the left hand
    wl = np.maximum(dl - OVERLAP_TOL, 0)[..., None]
    wr = np.maximum(dr - OVERLAP_TOL, 0)[..., None]
    way = rt._unit(np.sum(wl * nl, 1) - np.sum(wr * nr, 1))
    return np.maximum(dl.max(1), dr.max(1)), way


def _clearing_shift(pts, caps, idx, base, reach=6.0, ndir=60, steps=8):
    """For frames idx already shifted by base (len(idx), 3): the shortest extra shift that clears them, searched over
    ndir directions (Fibonacci sphere) by bisection up to `reach` cm; frames nothing clears get the best found."""
    np = rt._np()
    g = np.arange(ndir) + 0.5
    phi, th = np.arccos(1 - 2 * g / ndir), np.pi * (1 + 5 ** 0.5) * g
    dirs = np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], 1)
    best, best_len = np.zeros((len(idx), 3)), np.full(len(idx), np.inf)
    for u in dirs:
        far, _ = _overlap(pts, caps, idx, base + u * reach)
        if not (far <= OVERLAP_TOL).any():
            continue
        lo, hi = np.zeros(len(idx)), np.full(len(idx), reach)
        for _ in range(steps):
            mid = (lo + hi) / 2
            dd, _ = _overlap(pts, caps, idx, base + u[None] * mid[:, None])
            clear = dd <= OVERLAP_TOL
            hi, lo = np.where(clear, mid, hi), np.where(clear, lo, mid)
        length = np.where(far <= OVERLAP_TOL, hi + OVERLAP_MARGIN, np.inf)
        take = length < best_len
        best[take], best_len[take] = u * length[take, None], length[take]
    return best


def hand_overlap(anim, fix=True, signs=None, chunk=400):
    """Report (and with fix, remove) one hand going through the other, moving only the wrists apart (see above).
    signs: [(label, blend-in start, formed start, formed end, blend-out end)] for a per-letter report.
    Returns dict(before=depth per frame, after=depth per frame, moved={'l','r': cm per frame})."""
    np = rt._np()
    from scipy.ndimage import gaussian_filter1d
    body = rt._body()
    frames = rt._frames(anim, body.hand_bones)
    fps = frames['_fps']
    chain = {s: rt._chain(frames, s, {b: frames['_local'][b][0] for b in rt._ARMS[s][1:]}) for s in 'lr'}
    rel = {s: rt._hand_rel(frames, s, body.hands[s]) for s in 'lr'}
    pts = {s: rt._hand_pts(rel[s], chain[s]) for s in 'lr'}
    caps = {s: _hand_capsules(frames, s, body.hands[s], pts[s]) for s in 'lr'}
    K = len(pts['l'])
    near = np.nonzero(np.linalg.norm(chain['l'][2][1] - chain['r'][2][1], axis=1) < OVERLAP_NEAR)[0]

    def measure(d):
        depth, way = np.full(K, -np.inf), np.zeros((K, 3))
        for i in range(0, len(near), chunk):
            idx = near[i:i + chunk]
            depth[idx], way[idx] = _overlap(pts, caps, idx, d[idx])
        return depth, way

    before, _ = measure(np.zeros((K, 3)))
    d = np.zeros((K, 3))
    if fix and (before > OVERLAP_TOL).any():
        hold = max(1, int(round(OVERLAP_HOLD * fps)))
        need = np.zeros((K, 3))
        for _round in range(8):
            for _it in range(12):                      # per frame: step out along the separating direction
                depth, way = measure(need)
                bad = depth > OVERLAP_TOL
                if not bad.any():
                    break
                need[bad] += way[bad] * (depth[bad] - OVERLAP_TOL + OVERLAP_MARGIN)[:, None]
            depth, _ = measure(need)
            bad = np.nonzero(depth > OVERLAP_TOL)[0]
            if len(bad):                               # hooked fingers: no single way out; search for the shortest
                need[bad] += _clearing_shift(pts, caps, bad, need[bad])
            # Over time: each frame takes the largest push within +-hold, then a Gaussian ease.
            mag = np.linalg.norm(need, axis=1)
            held, hm = need.copy(), mag.copy()
            for o in range(-hold, hold + 1):
                sh = np.roll(need, o, 0)
                sm = np.roll(mag, o, 0)
                if o > 0:
                    sm[:o] = 0
                elif o < 0:
                    sm[o:] = 0
                take = sm > hm
                held[take], hm[take] = sh[take], sm[take]
            d = gaussian_filter1d(held, OVERLAP_EASE * fps, axis=0, mode='nearest')
            depth, _ = measure(d)
            if not (depth > OVERLAP_TOL).any():
                break
            need = d.copy()                            # the eased push left some frames short: grow from there
    final = chain
    if fix and np.abs(d).max() > 1e-4:
        moved_frames = np.nonzero(np.linalg.norm(d, axis=1) > 1e-4)[0]
        apart = {}
        for s, sg in (('l', 0.5), ('r', -0.5)):
            new = [(R.copy(), t.copy()) for R, t in chain[s]]
            part = rt._ik(rt._arm_at(chain[s], moved_frames), sg * d[moved_frames])
            for j, (R, t) in enumerate(part):
                new[j][0][moved_frames], new[j][1][moved_frames] = R, t
            apart[s] = new
        # Moving the hands apart can take one into her body: the body pass again on top (close wrists share its push,
        # so the hands keep their relation; rule 1: never inside her).
        res, _ = rt._fix_hands(body, frames, apart, rel)
        final = {s: res[s][2] for s in 'lr'}
        print('     body after the hands moved apart: left %.1f cm -> %.1f, right %.1f cm -> %.1f (deepest)' % (
            max(0.0, res['l'][0].max()), max(0.0, res['l'][1].max()), max(0.0, res['r'][0].max()), max(0.0, res['r'][1].max())))
        local = {}
        for s in 'lr':
            local.update(rt._local_rot(frames, s, final[s]))
        rt._write_arms(anim, frames, local, 'ISL hand overlap fix')
    # The result as written: hands only translate (rotation and fingers kept), so points and capsules shift rigidly.
    shift = {s: final[s][2][1] - chain[s][2][1] for s in 'lr'}
    pts = {s: pts[s] + shift[s][:, None] for s in 'lr'}
    caps = {s: [(A + shift[s], B + shift[s], r) for A, B, r in caps[s]] for s in 'lr'}
    after, _ = measure(np.zeros((K, 3)))
    moved = {s: np.linalg.norm(shift[s], axis=1) for s in 'lr'}

    def stats(x):
        bad = x > OVERLAP_TOL
        i = int(np.argmax(x))
        return '%5.1f%% of frames > %.1f cm, deepest %.1f cm at %.2f s' % (100 * bad.mean(), OVERLAP_TOL, max(0.0, x[i]), i / fps)
    print('  %s hand through hand before: %s' % (anim.get_name(), stats(before)))
    print('  %s hand through hand after:  %s' % (anim.get_name(), stats(after)))
    for s in 'lr':
        m = moved[s]
        if (m > 0.05).any():
            print('     %s wrist moved: max %.1f cm, p95 of moved frames %.1f cm, in %.1f%% of frames (rotation, fingers untouched)' % (
                'left' if s == 'l' else 'right', m.max(), np.percentile(m[m > 0.05], 95), 100 * np.mean(m > 0.05)))
    if signs:
        for label, t_in, t0, t1, t_out in signs:
            a, b = int(t_in * fps), min(K, int(t_out * fps) + 1)
            if b > a:
                print('     %-18s before %4.1f cm, after %4.1f cm; wrists moved max L %.1f, R %.1f cm' % (
                    label, max(0.0, before[a:b].max()), max(0.0, after[a:b].max()), moved['l'][a:b].max(), moved['r'][a:b].max()))
    return dict(before=before, after=after, moved=moved, capsules={s: [r for _, _, r in caps[s]] for s in 'lr'})


def build_sign_sequence(take, anim, blocks, length):
    """LS_<take>_Signs: Vivian's Body plays the bake from 0 on the lesson clock, with the lesson audio, a marker
    per gloss line and the StudioCam cut."""
    folder = lesson_folder(take)
    path = '%s/LS_%s_Signs' % (folder, take)
    avatar = rt._level_actor(rt.AVATAR_LABEL)
    if avatar is None:
        raise RuntimeError('No %s in the open level; open Main first' % rt.AVATAR_LABEL)
    body = [c for c in avatar.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name() == 'Body'][0]
    unreal.LevelSequenceEditorBlueprintLibrary.close_level_sequence()
    if eal.does_asset_exist(path):
        seq = unreal.load_asset(path)
        for t in list(seq.get_tracks()):
            seq.remove_track(t)
        for b in sorted(seq.get_bindings(), key=lambda b: b.get_parent() is None):
            b.remove()
        seq.delete_marked_frames()
    else:
        seq = rt._tools().create_asset(path.rsplit('/', 1)[1], folder, unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    fps = 60
    seq.set_display_rate(unreal.FrameRate(fps, 1))
    tick = seq.get_tick_resolution()
    tps = tick.numerator / tick.denominator
    end = int(round(length * fps))
    seq.add_possessable(avatar)
    track = seq.add_possessable(body).add_track(unreal.MovieSceneSkeletalAnimationTrack)
    track.set_display_name('Signs (word clips)')
    sec = track.add_section()
    sec.set_range(0, end)
    params = sec.get_editor_property('params')
    params.set_editor_property('animation', anim)
    sec.set_editor_property('params', params)
    sec.set_completion_mode(unreal.MovieSceneCompletionMode.RESTORE_STATE)
    sound = '%s/Lesson/SW_%s_Lesson' % (folder, take)
    if not eal.does_asset_exist(sound):
        sound = '/Game/Rokoko/%s/Lesson/SW_%s_Lesson' % (take, take)
    if eal.does_asset_exist(sound):
        a = seq.add_track(unreal.MovieSceneAudioTrack)
        a.set_display_name('Lesson audio')
        s = a.add_section()
        s.set_sound(unreal.load_asset(sound))
        s.set_range(0, end)
    for t0, _, english, gloss in blocks:
        mark = unreal.MovieSceneMarkedFrame()
        mark.set_editor_property('frame_number', unreal.FrameNumber(int(t0 * tps)))
        mark.set_editor_property('label', gloss if len(gloss) <= 48 else gloss[:47] + '...')
        seq.add_marked_frame(mark)
    camera = rt._level_actor(rt.CAMERA_LABEL)
    if camera:
        cut = seq.add_track(unreal.MovieSceneCameraCutTrack).add_section()
        cut.set_range(0, end)
        cut.set_camera_binding_id(seq.get_binding_id(seq.add_possessable(camera)))
    seq.set_playback_start(0)
    seq.set_playback_end(end)
    seq.set_work_range_start(0)
    seq.set_work_range_end(length)
    seq.set_view_range_start(-1)
    seq.set_view_range_end(length + 1)
    eal.save_loaded_asset(seq)
    print('  %s: %.1f s' % (path, length))
    return seq


# --- Runtime montages ------------------------------------------------------------------------------------------------
MONTAGES = ROOT + '/Montages'


def montage_name(key):
    """AM_<key> with only letters and digits, as the runtime looks signs up (ISLSubtitles::ToSignName): i'm -> AM_im."""
    return 'AM_' + (re.sub(r'[^a-z0-9]', '', key.lower()) or 'comma')


def make_montages(index=None):
    """One montage per sign key, of its chosen variant, in /Game/Signs/Montages (BP_ISLController's MontageFolder)."""
    index = index or load_index()
    made = 0
    for key, e in sorted(index.items()):
        clip = unreal.load_asset(e['clips'][e['use']]['path'])
        name = montage_name(key)
        path = '%s/%s' % (MONTAGES, name)
        if eal.does_asset_exist(path):
            eal.delete_asset(path)
        f = unreal.AnimMontageFactory()
        f.set_editor_property('source_animation', clip)
        f.set_editor_property('target_skeleton', clip.get_editor_property('skeleton'))
        m = rt._tools().create_asset(name, MONTAGES, unreal.AnimMontage, f)
        eal.save_loaded_asset(m)
        made += 1
    print('  %d montages in %s' % (made, MONTAGES))
    return made


# --- Every lesson -----------------------------------------------------------------------------------------------------
from signsaathi_paths import DATASET   # Config/SignSaathiPaths.json


def lessons():
    """[(dataset number, take name, YouTube id, SRT path, video path or None)]. Takes are named by playlist index,
    one more than the dataset number (dataset 06 = Video7), as the Rokoko takes are."""
    import glob
    out = []
    with open(os.path.join(DATASET, 'Video Links.txt'), encoding='utf-8-sig') as stream:
        lines = stream.readlines()
    for line in lines:
        m = re.match(r'\s*(\d+)\s*-\s*\S*/([\w-]{11})', line)
        if not m:
            continue
        n, yid = int(m.group(1)), m.group(2)
        srt = glob.glob(os.path.join(DATASET, 'SRT Files', '%02d - *.srt' % n))
        vid = [p for p in glob.glob(os.path.join(DATASET, 'Videos', '*.mp4')) if '[%s]' % yid in os.path.basename(p)]
        out.append((n, 'Video%d' % (n + 1), yid, srt[0] if len(srt) == 1 else None, vid[0] if len(vid) == 1 else None))
    return out


def lesson_wav(take):
    return os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'Temp', 'rokoko_take',
                        'SW_%s_Lesson.wav' % take)


def import_lesson_audio(take, video):
    """The lesson's audio as /Game/Signs/<take>/Lesson/SW_<take>_Lesson (and the WAV the MP4 encode muxes in)."""
    import subprocess
    wav = lesson_wav(take)
    os.makedirs(os.path.dirname(wav), exist_ok=True)
    subprocess.run([rt._ffmpeg(), '-v', 'error', '-y', '-i', video, '-vn', '-ac', '1', '-ar', '24000', '-acodec', 'pcm_s16le', wav],
                   check=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    task = unreal.AssetImportTask()
    task.set_editor_property('filename', wav)
    task.set_editor_property('destination_path', '%s/Lesson' % lesson_folder(take))
    task.set_editor_property('replace_existing', True)
    task.set_editor_property('automated', True)
    task.set_editor_property('save', True)
    rt._tools().import_asset_tasks([task])


def plan_srt(srt, video=None, *, mode, number=None, bounds=None, protect=(), gloss_file=None):
    """Plan explicitly identified manual gloss against selected animation clips installed in this editor."""
    import isl_schedule as S
    import isl_lesson as L
    _reload(S)
    _reload(L)
    m, paths = L.dictionary(load_index(), eal.does_asset_exist)
    p = L.require_complete(L.prepare(srt, m, mode, number, bounds, protect, gloss_file))
    segs = S.segments(p['signs'])
    length = max(p['blocks'][-1][1], segs[-1][2]) + 1.0
    p.update(segments=segs, length=length, video=video, srt=str(srt), paths=paths)
    return p


def sign_all(log=print, only=None, redo=False, limit=None):
    """Every lesson with its video on disk: audio, plan, bake, clipping fix, sequence. Skips lessons already done
    (Saved/Signs/<take>_plan.json newer than the planner and the sign index) unless redo. Returns the takes done."""
    import time
    import isl_schedule as S
    done = []
    import isl_lesson as L
    newest = max(os.path.getmtime(path) for path in (S.__file__, L.__file__, INDEX_FILE, __file__))
    for n, take, yid, srt, video in lessons():
        if only and take not in only:
            continue
        if not srt or not video:
            log('%s: no %s, skipped' % (take, 'SRT' if not srt else 'video'))
            continue
        plan_file = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'Signs', '%s_plan.json' % take)
        if (not redo and os.path.exists(plan_file) and os.path.getmtime(plan_file) > max(newest, os.path.getmtime(srt))
                and eal.does_asset_exist('%s/LS_%s_Signs' % (lesson_folder(take), take))):
            log('%s: already done' % take)
            done.append(take)
            continue
        if limit is not None and limit <= 0:
            log('%s: left for the next session' % take)
            continue
        if limit is not None:
            limit -= 1
        t = time.time()
        try:
            p = plan_srt(srt, video, mode='bilingual', number=n)
            import_lesson_audio(take, video)
            anim = bake(p['segments'], '%s/A_%s_Signs' % (lesson_folder(take), take), p['length'], p['paths'])
            fix_baked_clipping(anim)
            build_sign_sequence(take, anim, p['blocks'], p['length'])
            write_plan(take, p)
            rated = [r for r in p['report'] if r['rate']]
            log('%s (dataset %02d, %s): %d signs, %.0f s, lag mean %.1f max %.1f s, done in %.0f s' % (
                take, n, yid, len(p['signs']), p['length'], sum(r['lag'] for r in rated) / max(1, len(rated)),
                max([r['lag'] for r in rated] or [0]), time.time() - t))
            done.append(take)
        except Exception:
            import traceback
            log('%s FAILED: %s' % (take, traceback.format_exc()))
        # Each bake keeps ~3 GB in the editor (the asset and its edits); let go of what can be released.
        import gc
        anim = p = None
        gc.collect()
        unreal.SystemLibrary.collect_garbage()
    return done


def render_many(takes, temporal_samples=2):
    """One Movie Render Queue job per take (LS_<take>_Signs, 720p, 30 fps, PNG) into Saved/MovieRenders/<take>_signs.
    The MP4s are made outside the editor (isl_demo_video.py encode)."""
    unreal.LevelSequenceEditorBlueprintLibrary.close_level_sequence()
    sub = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
    queue = sub.get_queue()
    queue.delete_all_jobs()
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name()
    root = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'MovieRenders')
    for take in takes:
        seq = unreal.load_asset('%s/LS_%s_Signs' % (lesson_folder(take), take))
        job = queue.allocate_new_job(unreal.MoviePipelineExecutorJob)
        job.sequence = unreal.SoftObjectPath(seq.get_path_name())
        job.map = unreal.SoftObjectPath(world)
        job.job_name = '%s_signs' % take
        cfg = job.get_configuration()
        o = cfg.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
        o.output_resolution = unreal.IntPoint(1280, 720)
        o.use_custom_frame_rate = True
        o.output_frame_rate = unreal.FrameRate(30, 1)
        o.output_directory = unreal.DirectoryPath(os.path.join(root, '%s_signs' % take))
        o.file_name_format = '%s_signs_{frame_number}' % take
        cfg.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase)
        cfg.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
        aa = cfg.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting)
        aa.temporal_sample_count = temporal_samples
        aa.engine_warm_up_count = 60
        aa.render_warm_up_count = 30
    sub.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)
    print('isl_signs: rendering %d lessons: %s' % (len(takes), ', '.join(takes)))
