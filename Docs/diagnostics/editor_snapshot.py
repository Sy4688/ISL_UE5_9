"""Read-only inspection in UE 5.9. Explicit export_for_doctor() writes only a local report."""
import hashlib
import json
import os
import re
import time
import unreal


def snapshot(details=False):
    directory = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
    with open(os.path.join(directory, 'Content', 'SignData', 'sign_index.json'), 'rb') as stream:
        raw = stream.read()
    index = json.loads(raw)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    controllers = [a for a in actors if isinstance(a, unreal.ISLController)]
    if len(controllers) != 1:
        raise RuntimeError("Open Main and check the number of ISL controllers")
    ctrl = controllers[0]
    prop = ctrl.get_editor_property
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    if registry.is_loading_assets():
        raise RuntimeError("Wait for asset discovery to finish")
    # Resolve by reflected name after Live Coding replaces the native Python class wrapper.
    mesh = ctrl.call_method("GetAvatarMesh")
    body = mesh.get_editor_property('skinned_asset') if mesh else None
    skeleton = body.get_editor_property('skeleton') if body else None
    montages = dict(prop("montage_map"))
    paths = {str(a.package_name) for a in unreal.AssetRegistryHelpers.get_asset_registry()
             .get_assets_by_path('/Game/Signs/Clips', recursive=True) or []}
    targets, durations, unsupported, lengths = {}, {}, [], {}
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
        if not clip or not skeleton or str(tracks[0].slot_name) != 'DefaultSlot' or (
                clip.get_editor_property('skeleton') != skeleton or
                montage.get_editor_property('skeleton') != skeleton or
                segment.looping_count != 1 or segment.start_pos != 0 or
                segment.anim_start_time != 0 or segment.anim_play_rate != 1 or
                abs(segment.anim_end_time - clip.get_play_length()) > 0.001 or
                montage.get_editor_property("rate_scale") != 1):
            unsupported.append(key)
            continue
        targets[key] = unreal.SystemLibrary.get_path_name(clip).split('.')[0]
        lengths[key] = clip.get_play_length()
        durations[key] = ctrl.call_method("GetSignDuration", (key,))
    if details:
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        level = unreal.SystemLibrary.get_path_name(world).split('.')[0]
        options = unreal.AssetRegistryDependencyOptions(
            include_hard_package_references=True, include_soft_package_references=False,
            include_game_package_references=True, include_editor_only_package_references=False)
        pending, seen = [level], set()
        while pending:
            package = pending.pop()
            if package in seen:
                continue
            seen.add(package)
            pending.extend(str(name) for name in registry.get_dependencies(package, options) or []
                           if str(name).startswith('/Game/'))
        anim_class = mesh.get_editor_property('anim_class') if mesh else None
        return dict(schema=1, captured=time.time(), index_sha256=hashlib.sha256(raw).hexdigest(),
                    level=level, engine=unreal.SystemLibrary.get_engine_version(),
                    actors=sorted(a.get_actor_label() for a in actors),
                    body=mesh.get_name() if mesh else None,
                    animation=unreal.SystemLibrary.get_path_name(anim_class) if anim_class else None,
                    targets=targets, durations=durations, lengths=lengths,
                    unsupported=unsupported, dependencies=sorted(seen))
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
                demo=list(prop('test_sentences')), my_duration=ctrl.call_method("GetSignDuration", ("my",)))


def export_for_doctor():
    """Call explicitly from editor Python when running the optional CLI integration."""
    data = snapshot(details=True)
    folder = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'Doctor')
    os.makedirs(folder, exist_ok=True)
    dest = os.path.join(folder, 'editor.json')
    with open(dest, 'w', encoding='utf-8') as stream:
        json.dump(data, stream, allow_nan=False)
    return dest


snapshot() if __name__ == '__main__' else None
