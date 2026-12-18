"""SignSaathi read-only preflight. With no arguments check lesson 06, cues 55-73."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from collections import Counter, defaultdict

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "Content/Python"))
import isl_schedule as schedule

SCOPES = ("authoring", "player", "lesson", "release")
MARKS = "m0 s0 c0 c1 d0 m1 length".split()
REST = "/Game/Signs/A_ISL_Rest"
REQUIRED = ("/Game/Main", REST, "/Game/ABP_ISL", "/Game/BP_ISLController",
            "/Game/MetaHumans/Vivian/BP_Vivian", "/Game/WBP_DemoMenu")
POINTER = b"version https://git-lfs.github.com/spec/"


class Report:
    def __init__(self):
        self.findings = []
        self.stats = {}

    def add(self, scope, code, items, action, severity="error"):
        if isinstance(items, str):
            items = [items]
        if items:
            self.findings.append(dict(scope=scope, id=code, severity=severity,
                                      items=sorted(set(items)), action=action))

    def result(self, scope=None):
        outcomes = {}
        for name in SCOPES:
            levels = {r["severity"] for r in self.findings if r["scope"] == name}
            outcomes[name] = "blocked" if "error" in levels else "review" if levels else "ok"
        # A lesson cannot pass with a broken player. Release also needs a passing lesson.
        needed = {"lesson": ("player", "lesson"), "release": ("player", "lesson", "release")}
        selected = needed.get(scope, (scope,) if scope else SCOPES)
        return dict(schema=1, checks=outcomes, evaluated=list(selected),
                    exit_code=int(any(outcomes[s] == "blocked" for s in selected)),
                    stats=self.stats, findings=self.findings)


def runtime_key(key):
    return re.sub("[^a-z0-9]", "", key.lower()) or "comma"


def package_file(package):
    if not re.fullmatch(r"/Game/[\w/]+", package):
        raise ValueError("Invalid package")
    return "Content/" + package[6:] + (".umap" if package == "/Game/Main" else ".uasset")


def file_state(path):
    if not path.is_file():
        return "missing"
    with path.open("rb") as f:
        head = f.read(48)
    if head.startswith(POINTER):
        return "pointer"
    return "local" if head.startswith(b"\xc1\x83\x2a\x9e") else "invalid"


def git(*args):
    result = subprocess.run(["git", "--no-optional-locks", *args], cwd=ROOT, text=True,
                            encoding="utf-8", errors="replace", capture_output=True, timeout=30)
    if result.returncode:
        raise ValueError("Git inspection failed")
    return result.stdout.strip()


def repository(report, files, dependencies):
    try:
        head = set(git("ls-tree", "-r", "--name-only", "HEAD", "Content").splitlines())
        candidates = set(git("ls-files", "--others", "--exclude-standard",
                             "Content/Signs").splitlines())
        report.stats["git"] = dict(revision=git("rev-parse", "--short", "HEAD"),
                                   tracked_sign_files=sum(p.startswith("Content/Signs/") for p in head),
                                   untracked_sign_files=len(candidates))
        attrs = git("check-attr", "filter", "lockable", "--", "Content/Main.umap",
                    "Content/Signs/A_ISL_Rest.uasset")
        if attrs.count("filter: lfs") != 2 or attrs.count("lockable: set") != 2:
            report.add("release", "LFS_RULES", "attributes", "Review LFS filters and asset locks.")
        report.add("release", "NOT_IN_HEAD", dependencies - head,
                   "Coordinate a reviewed LFS change or a verified content pack before sharing.")
        report.stats["git"]["candidate_bytes"] = sum((ROOT / p).stat().st_size
                                                      for p in candidates if p in files)
        report.stats["git"]["candidate_groups"] = dict(Counter(
            p.split("/")[2] for p in candidates if p in files))
        report.stats["git"]["untracked_candidates"] = [
            dict(package=p, size_bytes=(ROOT / p).stat().st_size, required_by_scan=p in dependencies)
            for p in sorted(candidates) if p in files]
    except (OSError, ValueError, subprocess.SubprocessError):
        report.add("release", "GIT_UNKNOWN", "HEAD", "Check Git and the repository checkout.")
        return
    try:
        report.stats["git"]["lfs"] = git("lfs", "version").split()[0]
        store = next(line.partition("=")[2] for line in git("lfs", "env").splitlines()
                     if line.startswith("LocalMediaDir="))
        missing = []
        for row in git("lfs", "ls-files", "--long", "HEAD").splitlines():
            oid, _, name = row.split(" ", 2)
            if name in dependencies and not (Path(store) / oid[:2] / oid[2:4] / oid).is_file():
                missing.append(name)
        report.add("release", "LFS_CACHE", missing,
                   "Verify the required objects in an editor-closed checkout. Remote status unknown.")
    except (OSError, ValueError, IndexError, StopIteration, subprocess.SubprocessError):
        report.add("release", "LFS_UNKNOWN", "git-lfs", "Install Git LFS and check its local object store.")


def catalog(report, index, files, editor=None):
    aliases, paths, usable, invalid = defaultdict(list), {}, {}, []
    for key, entry in index.items():
        aliases[runtime_key(key)].append(key)
        try:
            clip = entry["clips"][entry["use"]]
            path = clip["path"]
            if not re.fullmatch(r"/Game/Signs/Clips/\w+", path):
                raise ValueError()
            m = tuple(clip[field] for field in MARKS)
            fps = clip["fps"]
            if not all(type(x) in (int, float) and math.isfinite(x) for x in (*m, fps)):
                raise ValueError()
            if fps <= 0 or not (0 <= m[0] <= m[1] <= m[2] < m[3] <= m[4] <= m[5] <= m[6]):
                raise ValueError()
        except (KeyError, TypeError, ValueError, OverflowError):
            invalid.append(key)
            continue
        paths[key] = path
        if files.get(package_file(path)) == "local":
            usable[key] = m

    collisions = [name for name, keys in aliases.items() if len(keys) > 1]
    report.add("player", "ALIAS_COLLISION", collisions, "Resolve duplicate normalized sign names.")
    report.add("player", "BAD_MARKS", invalid, "Check selected variant, fps, path and ordered marks.")
    report.add("player", "ABSENT_SELECTION", paths.keys() - usable.keys(),
               "Recover the chosen recordings or review alternatives.", "warning")
    montage_keys = {Path(p).stem[3:] for p, state in files.items()
                    if p.startswith("Content/Signs/Montages/AM_") and state == "local"}
    if editor is not None:
        montage_keys = set(editor["targets"])
    missing = [k for k in paths if runtime_key(k) not in montage_keys]
    report.add("player", "UNMAPPED", missing, "Check montage bindings and approved aliases.", "warning")
    different, stale, short = [], [], []
    if editor is not None:
        for k, path in paths.items():
            key = runtime_key(k)
            if key not in montage_keys:
                continue
            if editor["targets"][key] != path:
                different.append(k)
            elif k in usable:
                fps = index[k]["clips"][index[k]["use"]]["fps"]
                if abs(editor["lengths"][key] - usable[k][-1]) > 1 / fps:
                    stale.append(k)
            duration = editor["durations"][key]
            if not math.isfinite(duration) or duration < 0.25:
                short.append(k)
    report.add("player", "VARIANT_MISMATCH", different, "Compare actual and selected takes.", "warning")
    report.add("player", "STALE_TIMING", stale, "Recheck lengths against original sample rates.", "warning")
    report.add("player", "SHORT_CORE", short, "Inspect duration versus the 250 ms blend.", "warning")
    report.stats["catalog"] = dict(index_keys=len(index), local_selections=len(usable),
                                   montage_keys=len(montage_keys), missing_keys=len(missing),
                                   variant_mismatches=len(different) if editor is not None else None)
    return usable, set(missing + different + stale + short)


def read_editor(report, path, digest):
    if path is None:
        report.add("player", "EDITOR_UNCHECKED", "scene", "Supply a fresh --editor snapshot.", "warning")
        return None
    try:
        data = json.loads(path.read_bytes())
        if data["schema"] != 1 or data["index_sha256"] != digest or not (
                0 <= time.time() - data["captured"] <= 3600):
            raise ValueError()
        if data["level"] != "/Game/Main" or not data["engine"].startswith("5.9."):
            raise ValueError()
        if not isinstance(data["targets"], dict) or not data["targets"]:
            raise ValueError()
        for key, target in data["targets"].items():
            package_file(target)
            if not all(math.isfinite(data[f][key]) for f in ("lengths", "durations")):
                raise ValueError()
        if (not isinstance(data["dependencies"], list) or len(data["dependencies"]) < len(data["targets"])
                or "/Game/Main" not in data["dependencies"] or REST not in data["dependencies"]
                or not set(data["targets"].values()).issubset(data["dependencies"])):
            raise ValueError()
        for package in data["dependencies"]:
            package_file(package)
        expected = {"BP_Vivian", "StudioCam", "Key", "Fill", "Rim_L", "Rim_R",
                    "Background_Pool", "Studio_PostProcess"}
        absent = expected - set(data["actors"])
        if data["body"] != "Body" or data["animation"] != "/Game/ABP_ISL.ABP_ISL_C":
            absent.add("Body/ABP_ISL")
        report.add("player", "SCENE", absent, "Restore the studio and Body animation binding.")
        report.add("player", "MONTAGE_LAYOUT", data["unsupported"],
                   "Check skeleton, DefaultSlot, rate, target and segment bounds.")
        return data
    except (KeyError, TypeError, ValueError, OSError, OverflowError):
        report.add("player", "EDITOR_INVALID", "snapshot",
                   "Capture Main again with the same index and UE 5.9 within one hour.")
        return None

def lesson_files(dataset, number):
    ids = defaultdict(list)
    for line in (dataset / "Video Links.txt").read_text(encoding="utf-8-sig").splitlines():
        match = re.fullmatch(r"\s*(\d+)\s*-\s*https://youtu\.be/([\w-]{11})\s*", line)
        if match:
            ids[int(match[1])].append(match[2])
    source, = ids[number]
    if sum(row.count(source) for row in ids.values()) != 1:
        raise ValueError()
    sub, = (dataset / "SRT Files").glob(f"{number:02} - *.srt")
    media, = [p for p in (dataset / "Videos").glob("*.mp4") if f"[{source}]" in p.name]
    if not media.stat().st_size:
        raise ValueError()
    return sub, media


def check_lesson(report, dataset, number, bounds, index, marks, unavailable, ffprobe):
    item = f"lesson-{number:02}"
    try:
        sub, media = lesson_files(dataset, number)
        raw = sub.read_text(encoding="utf-8-sig")
        blocks = schedule.read_srt(sub)
    except (OSError, ValueError, OverflowError):
        report.add("lesson", "SOURCE", item, "Check unique link ID, numbered UTF-8 SRT and local MP4.")
        return
    stamps = list(schedule._STAMP.finditer(raw))
    # read_srt discards invalid blocks. Never silently shift the requested cue numbers.
    if not blocks or len(blocks) != len(stamps) or len(stamps) != raw.count("-->"):
        report.add("lesson", "CUE_COUNT", item, "Resolve empty, malformed or non-positive cues first.")
        return
    first, last = bounds or (1, len(blocks))
    if not 1 <= first <= last <= len(blocks):
        report.add("lesson", "RANGE", item, "Choose valid inclusive cue positions.")
        return
    blocks = blocks[first - 1:last]
    skipped, unresolved, ambiguous, overlap, unsupported = [], [], [], [], []
    for i, (start, end, english, gloss) in enumerate(blocks):
        label = str(first + i)
        if i and start < blocks[i - 1][1] - .001:
            overlap.append(label)
        if not english:
            ambiguous.append(label)
        if (not schedule.words(gloss) or any(c.isalnum() and not c.isascii() for c in gloss)
                or re.search(r"[A-Za-z]\d|\d[A-Za-z]", gloss)):
            unsupported.append(label)
        for word, key, kind in schedule.match(gloss, index):
            if key and (key not in marks or key in unavailable):
                unresolved.append(f"{label}/{runtime_key(key)}")
            if kind == "skip" and word not in schedule.SKIP_WORDS:
                unsupported.append(label)
    report.add("lesson", "AMBIGUOUS", ambiguous, "Confirm English and interpreter gloss lines.")
    report.add("lesson", "OVERLAP", overlap, "Confirm the intended signing order.")
    report.add("lesson", "UNREPRESENTED", unsupported, "Check numbers, mixed scripts or unsupported text.")
    report.add("lesson", "REQUIRED_SIGN", unresolved,
               "Check the indicated cue/key before accepting any substitute or spelling.")
    signs, rows = schedule.plan(blocks, marks)
    for i, row in enumerate(rows):
        if row.get("skipped") or row.get("dropped"):
            skipped.append(str(first + i))
    report.add("lesson", "EXCLUSIONS", skipped, "Review skipped terms, especially teaching targets.", "warning")
    keys = {runtime_key(sign.key) for sign in signs}
    report.add("lesson", "FALLBACK_UNAVAILABLE",
               [runtime_key(s.key) for s in signs if s.key in unavailable],
               "Check montage bindings for spelling or fallback keys.")
    if not signs:
        report.add("lesson", "EMPTY_PLAN", item, "Check the local sign inventory and gloss.")
        return
    tail = round(max(0, signs[-1].t1 - blocks[-1][1]), 3)
    stats = dict(number=number, take=f"Video{number+1}", cues=[first, last],
                 start_s=round(blocks[0][0], 3), end_s=round(blocks[-1][1], 3),
                 events=len(signs), keys=sorted(keys), letter_events=sum(s.kind == "letter" for s in signs),
                 skipped_terms=sum(len(r.get("skipped", [])) for r in rows),
                 dropped_terms=sum(len(r.get("dropped", [])) for r in rows),
                 peak_rate=round(max(s.rate for s in signs), 3),
                 peak_onset_lag_s=round(max(r["lag"] + schedule.LAG for r in rows if r["signs"]), 3),
                 core_tail_s=tail)
    report.stats["simulation"] = stats
    if tail > 0:
        report.add("lesson", "TAIL", item, "Hold the final frame and verify the last sign.", "warning")
    if ffprobe:
        try:
            result = subprocess.run([str(ffprobe), "-v", "error", "-show_entries",
                                     "stream=codec_type,codec_name:format=duration", "-of", "json", str(media)],
                                    capture_output=True, timeout=20, check=True)
            data = json.loads(result.stdout)
            duration = float(data["format"]["duration"])
            codecs = {s["codec_type"]: s["codec_name"] for s in data["streams"]}
            if not math.isfinite(duration) or duration < blocks[-1][1] or not {"video", "audio"} <= codecs.keys():
                raise ValueError()
            stats["media"] = [codecs["video"], codecs["audio"]]
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
            report.add("lesson", "MEDIA", item, "Check both media streams, duration and ffprobe.")
    else:
        report.add("lesson", "MEDIA_UNCHECKED", item, "Install ffprobe for stream checks.", "warning")


def inspect(args):
    report = Report()
    project = json.loads((ROOT / "ISL_UE5_7.uproject").read_bytes())
    if project.get("EngineAssociation") != "5.9":
        report.add("player", "ENGINE", "uproject", "Confirm the UE 5.9 project.")
    for suffix in ("", "Editor"):
        target = ROOT / "Source" / f"ISL_UE5_7{suffix}.Target.cs"
        if not target.is_file() or not all(x in target.read_text(encoding="utf-8")
                                            for x in ("BuildSettingsVersion.V8", "EngineIncludeOrderVersion.Unreal5_9")):
            report.add("player", "TARGET", target.name, "Verify both game and editor targets.")
    free = round(shutil.disk_usage(ROOT).free / 2**30, 1)
    report.stats["free_gib"] = free
    if free < 10:
        report.add("authoring", "SPACE", "workspace", "Check available space before rendering.", "warning")
    try:
        import signsaathi_paths as paths
        dataset = args.dataset or Path(paths.DATASET)
        encoder = Path(paths.FFMPEG)
        for name, path in (("trainer", paths.TRAINER_FBX_DIR), ("rokoko", paths.ROKOKO_FBX_DIR)):
            if not Path(path).is_dir():
                report.add("authoring", "INPUT_DIR", name, "Configure this folder before reimport.")
    except (AttributeError, ImportError, OSError, TypeError, ValueError):
        report.add("authoring", "CONFIG", "paths", "Review the shared and local path settings.")
        dataset, encoder = args.dataset, None
    if not encoder or not encoder.is_file():
        report.add("authoring", "ENCODER", "ffmpeg", "Configure FFmpeg before exporting.")
    probe = encoder.with_name("ffprobe.exe") if encoder and encoder.name else None
    if not probe or not probe.is_file():
        probe = shutil.which("ffprobe")
    if not probe:
        report.add("authoring", "PROBE", "ffprobe", "Install ffprobe before validating media.")
    raw = (ROOT / "Content/SignData/sign_index.json").read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    report.stats["index_sha256"] = digest
    index = json.loads(raw)
    if not isinstance(index, dict) or not index:
        raise ValueError()
    editor = read_editor(report, args.editor, digest)
    report.stats["editor_checked"] = editor is not None
    packages = set(REQUIRED)
    if editor:
        packages.update(editor["dependencies"])
        report.stats["hard_dependencies_including_map"] = len(set(editor["dependencies"]))
    files = {p.relative_to(ROOT).as_posix(): file_state(p)
             for p in (ROOT / "Content/Signs").rglob("*.uasset")}
    dependencies = {package_file(p) for p in packages}
    if not editor:
        dependencies.update(p for p in files if p.startswith(("Content/Signs/Clips/", "Content/Signs/Montages/")))
    for path in dependencies:
        if path not in files:
            files[path] = file_state(ROOT / path)
    for state in ("missing", "pointer", "invalid"):
        report.add("player", "PACKAGE_" + state.upper(), [p for p in dependencies if files[p] == state],
                   "Restore the required Unreal packages with the editor closed.")
    for name in ("Signs/Rig/IK_Trainer", "Signs/Rig/RTG_Trainer_to_Vivian",
                 "Signs/Source/SK_Trainer", "Signs/Source/SK_Trainer_Skeleton", "Rokoko/Rig/IK_Vivian"):
        if file_state(ROOT / package_file("/Game/" + name)) != "local":
            report.add("authoring", "RIG", name, "Check trainer and target dependencies before importing.")
    repository(report, files, dependencies)
    marks, unavailable = catalog(report, index, files, editor)
    if not marks:
        report.add("player", "NO_CLIPS", "signs", "Restore a matching sign pack.")
    if dataset and args.all_lessons:
        summaries = []
        for number in range(1, 25):
            lesson = Report()
            check_lesson(lesson, dataset, number, None, index, marks, unavailable, probe)
            status = lesson.result()["checks"]["lesson"]
            summaries.append(dict(number=number, status=status,
                                  simulation=lesson.stats.get("simulation")))
            for finding in lesson.findings:
                finding["lesson"] = number
                report.findings.append(finding)
        report.stats["lessons"] = summaries
    elif dataset:
        number = args.lesson if args.lesson is not None else 6
        bounds = args.cues if args.cues or args.lesson is not None else (55, 73)
        check_lesson(report, dataset, number, bounds, index, marks, unavailable, probe)
    else:
        report.add("lesson", "DATASET", "dataset", "Supply --dataset or correct path settings.")
    report.add("release", "UNVERIFIED_COOK", "Windows", "Verify a clean clone and packaged playback.", "warning")
    return report.result(args.scope)


def checklist(data):
    print("SignSaathi preflight  |  " + " + ".join(data["evaluated"]))
    print("  ".join(f"{k}: {v}" for k, v in data["checks"].items()))
    stats = data["stats"]
    if "catalog" in stats:
        c = stats["catalog"]
        print(f"Local selections {c['local_selections']}/{c['index_keys']}   Montage keys {c['montage_keys']}"
              f"   Editor snapshot {'checked' if stats['editor_checked'] else 'unchecked'}")
    if "git" in stats:
        git_stats = stats["git"]
        print(f"Signs in HEAD {git_stats['tracked_sign_files']}   Untracked {git_stats['untracked_sign_files']}"
              f"   Free space {stats['free_gib']} GiB")
    if "simulation" in stats:
        s = stats["simulation"]
        print(f"Simulation {s['take']} cues {s['cues'][0]}-{s['cues'][1]}   {s['events']} events"
              f"   {len(s['keys'])} keys   Peak lag {s['peak_onset_lag_s']}s   Tail {s['core_tail_s']}s")
    if "lessons" in stats:
        for lesson in stats["lessons"]:
            number = lesson["number"]
            problems = [r["id"] for r in data["findings"] if r.get("lesson") == number]
            print(f"Lesson {number:02}  {lesson['status']}  {', '.join(problems)}")
    for row in data["findings"]:
        if "lesson" in row:
            continue
        items = row["items"]
        preview = ", ".join(items[:3]) + (f" ... ({len(items)} total)" if len(items) > 3 else "")
        print(f"[{row['severity']}] {row['scope']}/{row['id']}  {preview}  {row['action']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--lesson", type=int, help="Dataset number. Check the whole lesson unless --cues is given.")
    selection.add_argument("--all-lessons", action="store_true", help="Scan the 24 full dataset lessons")
    parser.add_argument("--cues", nargs=2, type=int, metavar=("FIRST", "LAST"), help="Inclusive cue positions")
    parser.add_argument("--dataset", type=Path, help="Override the data root for this run only")
    parser.add_argument("--editor", type=Path, help="Fresh details JSON from the Unreal editor")
    parser.add_argument("--scope", choices=SCOPES, help="Restrict exit status, keeping other findings visible")
    parser.add_argument("--json", action="store_true", help="Emit a machine-readable report")
    args = parser.parse_args()
    if args.all_lessons and args.cues:
        parser.error("--cues requires a single lesson")
    try:
        data = inspect(args)
    except (OSError, ValueError, KeyError, TypeError, OverflowError):
        error = Report()
        error.add("player", "INPUT", "project", "Check project layout, read access and sign index JSON.")
        data = error.result()
        data.update(exit_code=2, checks={s: "incomplete" for s in SCOPES})
    if args.json:
        print(json.dumps(data, indent=2, allow_nan=False))
    else:
        checklist(data)
    return data["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
