"""Read-only inspection in UE 5.9 with Main open. Return value for the MCP Python tool."""
import json
import os
import re
import unreal


def snapshot():
    directory = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
    with open(os.path.join(directory, 'Content', 'SignData', 'sign_index.json'), encoding='utf-8') as stream:
        index = json.load(stream)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    controllers = [a for a in actors if isinstance(a, unreal.ISLController)]
    if len(controllers) != 1:
        raise RuntimeError("Open Main and check the number of ISL controllers")
    ctrl = controllers[0]
    prop = ctrl.get_editor_property
    montages = dict(prop("montage_map"))
    paths = {str(a.package_name) for a in unreal.AssetRegistryHelpers.get_asset_registry()
             .get_assets_by_path('/Game/Signs/Clips', recursive=True) or []}
    targets, durations, unsupported = {}, {}, []
    for key, montage in montages.items():
        if not montage:
            unsupported.append(key)
            continue
        tracks = montage.get_editor_property("slot_anim_tracks")
        if len(tracks) != 1 or len(tracks[0].anim_track.anim_segments) != 1:
            unsupported.append(key)
            continue
        segment = tracks[0].anim_track.anim_segments[0]
        clip = segment.anim_reference
        if not clip or segment.anim_start_time != 0 or segment.anim_play_rate != 1 or (
                abs(segment.anim_end_time - clip.get_play_length()) > 0.001 or
                montage.get_editor_property("rate_scale") != 1):
            unsupported.append(key)
            continue
        targets[key] = unreal.SystemLibrary.get_path_name(clip).split('.')[0]
        durations[key] = ctrl.get_sign_duration(key)
    missing, absent_keys, different, matches = [], [], {}, 0
    for key, entry in index.items():
        runtime_key = re.sub('[^a-z0-9]', '', key.lower()) or 'comma'
        path = entry['clips'][entry['use']]['path']
        if path not in paths:
            missing.append(key)
        if runtime_key not in montages:
            absent_keys.append(key)
        elif runtime_key in targets:
            if targets[runtime_key] != path:
                different[key] = [path, targets[runtime_key]]
            else:
                matches += 1
    return dict(engine=unreal.SystemLibrary.get_engine_version(),
                world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(),
                actors=len(actors), clips=len(paths), montages=len(montages),
                unsupported=unsupported, matching_keys=matches, selected_missing=missing,
                missing_keys=absent_keys, variant_differences=different,
                short_cores_s={k: v for k, v in durations.items() if v < prop("blend_time")},
                rate_ceiling_setting=prop("max_play_rate"), catchup=prop("catch_up_per_queued_sign"),
                queue_limit=prop("max_queued_signs"), blend_s=prop("blend_time"),
                test_file_exists=os.path.isfile(prop("test_subtitle_file").file_path),
                demo=list(prop('test_sentences')), my_duration=ctrl.get_sign_duration("my"))


snapshot()
