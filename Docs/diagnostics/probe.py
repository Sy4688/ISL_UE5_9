"""Reproduce the planning snapshot with stock Python. No writes, no editor, no downloads."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'Content' / 'Python'))
import isl_schedule as normal
import sync_schedule as tight


def inventory():
    index = json.loads((ROOT / 'Content/SignData/sign_index.json').read_text(encoding='utf-8'))
    folder = ROOT / 'Content/Signs'
    tracked = subprocess.run(['git', 'ls-files', 'Content/Signs/'], cwd=ROOT, check=True,
                             capture_output=True, text=True).stdout.splitlines()
    files = sorted(folder.rglob('*.uasset'))
    pointers = []
    for path in files:
        with path.open('rb') as f:
            if f.read(42).startswith(b'version https://git-lfs.github.com/spec/'):
                pointers.append(path.relative_to(ROOT).as_posix())
    clips = {'/Game/Signs/Clips/' + p.stem for p in files if p.parent == folder / 'Clips'
             and p.relative_to(ROOT).as_posix() not in pointers}
    marks = {}
    missing, invalid = [], []
    variants = 0
    for key, entry in index.items():
        variants += len(entry['clips'])
        c = entry['clips'][entry['use']]
        if c['path'] not in clips:
            missing.append(key)
            continue
        m = tuple(c[f] for f in 'm0 s0 c0 c1 d0 m1 length'.split())
        if not (0 <= m[0] <= m[1] <= m[2] < m[3] <= m[4] <= m[5] <= m[6]):
            invalid.append(key)
            continue
        marks[key] = m
    variants_report = dict(tracked_sign_files=len(tracked), local_uassets=len(files),
                           lfs_pointers=pointers, local_clip_files=len(clips), index_keys=len(index),
                           variant_rows=variants, selected_usable_by_file_and_marks=len(marks),
                           invalid_selected_marks=invalid, missing_selected_count=len(missing),
                           missing_selected=missing)
    return variants_report, marks


def simulate():
    # Pure planning deliberately uses index marks even on a clone without any binary assets.
    data = json.loads((ROOT / 'Content/SignData/sign_index.json').read_text(encoding='utf-8'))
    marks = {k: tuple(e['clips'][e['use']][f] for f in 'm0 s0 c0 c1 d0 m1 length'.split())
             for k, e in data.items()}
    blocks = normal.read_srt(str(HERE / 'clock.srt'))
    result = {}
    for label, (signs, rows) in [('lesson', normal.plan(blocks, marks)),
                                 ('exact', tight.plan(blocks, marks, blocks[-1][1]))]:
        result[label] = dict(
            onsets=[round(next(s.t0 for s in signs if s.block == i) - b[0], 3)
                    for i, b in enumerate(blocks)],
            signs=[[s.key, round(s.t0, 3), round(s.t1, 3), round(s.rate, 3), s.block] for s in signs],
            skipped=[w for row in rows for w in row.get('skipped', [])],
            dropped=[w for row in rows for w in row.get('dropped', [])])
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Check the dated planning fixture only')
    args = parser.parse_args()
    report, usable = inventory()
    timing = simulate()
    print(json.dumps(dict(inventory=report, simulation=timing,
                          local_matches={q: normal.match(q, set(usable))
                                         for q in ['2026', 'unit42', 'they re my friend']}), indent=2))
    if args.check:
        expected = json.loads((HERE / 'clock.expected.json').read_text(encoding='utf-8'))
        if timing != expected:
            sys.exit('Timing changed. Review both schedules before revising the dated fixture.')
