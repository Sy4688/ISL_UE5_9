"""Top of Vivian's head in output pixels (1280x720) per frame of A_AlphabetAZ_Signs, through StudioCam.
Editor Python. Writes Saved/Temp/alphabetaz_head.json {'top': [[x, y], ...], 'fps': 30}."""
import json, os
import unreal

ANIM = '/Game/Signs/AlphabetAZ/A_AlphabetAZ_Signs'
CROWN = 23.0          # cm above the head bone to the top of her hair (checked on a preview frame)
W, H = 1280, 720
PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJ, 'Saved', 'Temp', 'alphabetaz_head.json')

APE, AL = unreal.AnimPoseExtensions, unreal.AnimationLibrary
actors = {a.get_actor_label(): a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()}
body = [c for c in actors['BP_Vivian'].get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name() == 'Body'][0]
xf = body.get_world_transform()
cc = actors['StudioCam'].get_cine_camera_component()
C = cc.get_world_location()
rot = cc.get_world_rotation()
F, R, U = rot.get_forward_vector(), rot.get_right_vector(), rot.get_up_vector()
f_px = cc.get_editor_property('current_focal_length') / cc.get_editor_property('filmback').sensor_width * W

anim = unreal.load_asset(ANIM)
opts = unreal.AnimPoseEvaluationOptions()
opts.set_editor_property('evaluation_type', unreal.AnimDataEvalType.RAW)
opts.set_editor_property('optional_skeletal_mesh', body.get_editor_property('skinned_asset'))
top = []
for f in range(AL.get_num_frames(anim) + 1):
    pose = APE.get_anim_pose_at_frame(anim, f, opts)
    p = xf.transform_location(APE.get_bone_pose(pose, 'head', unreal.AnimPoseSpaces.WORLD).translation)
    p = unreal.Vector(p.x, p.y, p.z + CROWN)
    v = p - C
    z = v.dot(F)
    top.append([W / 2 + f_px * v.dot(R) / z, H / 2 - f_px * v.dot(U) / z])
json.dump(dict(top=top, fps=round(AL.get_num_frames(anim) / anim.get_play_length()), crown_cm=CROWN), open(OUT, 'w'))
'%d frames; first %s, min y %.0f, max y %.0f' % (len(top), [round(c) for c in top[0]], min(t[1] for t in top), max(t[1] for t in top))
