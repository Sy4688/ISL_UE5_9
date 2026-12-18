"""The C++ desktop planner (Source/ISL_UE5_7/ISLTimeline.cpp) must reproduce isl_schedule.plan, the reference.

Builds Tools/cpp (MSVC, via Tools/cpp/build.cmd) unless SIGNSAATHI_TIMELINE_CLI points at a built timeline_cli.
Compares on the dated clock fixture, every lesson in the configured dataset (when present) and random inputs.
Run: python -B -m unittest discover -s Tools -p test_timeline_oracle.py
"""
import json
import os
import random
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "Content" / "Python"))
import isl_schedule as S  # noqa: E402

FIELDS = "m0 s0 c0 c1 d0 m1 length".split()
CLI = Path(os.environ.get("SIGNSAATHI_TIMELINE_CLI", ROOT / "Saved" / "Tools" / "cpp" / "timeline_cli.exe"))


def build():
    if "SIGNSAATHI_TIMELINE_CLI" in os.environ or os.name != "nt":
        return CLI.is_file()
    result = subprocess.run(["cmd", "/c", str(ROOT / "Tools" / "cpp" / "build.cmd")], capture_output=True, text=True)
    return result.returncode == 0 and CLI.is_file()


def index_marks():
    data = json.loads((ROOT / "Content/SignData/sign_index.json").read_text(encoding="utf-8"))
    return {k: tuple(e["clips"][e["use"]][f] for f in FIELDS) for k, e in data.items()}


def groups_for(blocks, marks):
    """The reference's own matching and abbreviation, so both planners see the same signs."""
    keys, spelled = set(marks), {}
    return [[(w, k, kind) for w, k, kind in S._abbreviate(S.match(gloss, keys), spelled)]
            for _, _, _, gloss in blocks]


def cli_input(blocks, resolved, marks):
    lines = []
    for (start, end, _, _), group in zip(blocks, resolved):
        lines.append(f"cue {start!r} {end!r}")
        for _, key, kind in group:
            if key:
                m = " ".join(repr(float(v)) for v in marks[key])
                # Multi-word keys ("thank you") travel with spaces as '+'.
                lines.append(f"sign {'L' if kind == 'letter' else 'S'} {key.replace(' ', '+')} {m}")
    return "\n".join(lines) + "\n"


def run_cli(text):
    out = subprocess.run([str(CLI)], input=text, capture_output=True, text=True).stdout.splitlines()
    if not out or not out[0].startswith("ok "):
        raise AssertionError(out[0] if out else "no output")
    events = []
    for line in out[1:]:
        part = line.split()
        if part[0] == "event":
            events.append(dict(cue=int(part[2]), key=part[3].replace('+', ' '), t0=float(part[4]), t1=float(part[5]), rate=float(part[6]),
                               reasons=int(part[7]), play0=float(part[8]), play1=float(part[9])))
    return events


@unittest.skipUnless(build(), "Build Tools/cpp first (Visual Studio C++ workload) or set SIGNSAATHI_TIMELINE_CLI")
class Oracle(unittest.TestCase):
    marks = index_marks()

    def compare(self, blocks, resolved, label):
        signs, _ = S.plan(blocks, self.marks, resolved=resolved)
        events = run_cli(cli_input(blocks, resolved, self.marks))
        self.assertEqual(len(events), len(signs), label)
        for i, (s, e) in enumerate(zip(signs, events)):
            where = f"{label} event {i} {s.key}"
            self.assertEqual((s.key, s.block), (e["key"], e["cue"]), where)
            self.assertAlmostEqual(s.t0, e["t0"], delta=1e-9, msg=where)
            self.assertAlmostEqual(s.t1, e["t1"], delta=1e-9, msg=where)
            self.assertAlmostEqual(s.rate, e["rate"], delta=1e-12, msg=where)
            self.assertLessEqual(e["play0"], e["t0"] + 1e-9, where)
            self.assertGreaterEqual(e["play1"], e["t1"] - 1e-9, where)
        return events

    def test_clock_fixture(self):
        here = ROOT / "Docs" / "diagnostics"
        blocks = S.read_srt(str(here / "clock.srt"))
        events = self.compare(blocks, groups_for(blocks, self.marks), "clock.srt")
        expected = json.loads((here / "clock.expected.json").read_text(encoding="utf-8"))["lesson"]["signs"]
        got = [[e["key"], round(e["t0"], 3), round(e["t1"], 3), round(e["rate"], 3), e["cue"]] for e in events]
        self.assertEqual(got, expected)

    def test_dataset_lessons(self):
        import signsaathi_paths
        folder = Path(signsaathi_paths.DATASET) / "SRT Files"
        files = sorted(folder.glob("*.srt")) if folder.is_dir() else []
        if not files:
            self.skipTest("No dataset configured on this PC")
        total = 0
        for path in files:
            blocks = S.read_srt(str(path))
            # Lesson positions only: the reference keeps an out-of-order zero cue that L1 parsing rejects.
            blocks = [b for b in blocks if b[1] > b[0]]
            total += len(self.compare(blocks, groups_for(blocks, self.marks), path.name[:2]))
        self.assertGreater(total, 1000)

    def test_random(self):
        rng = random.Random(20261218)
        keys = sorted(self.marks)
        letters = [k for k in keys if len(k) == 1 and k.isalpha()]
        for case in range(500):
            blocks, resolved, t = [], [], rng.uniform(0, 3)
            for _ in range(rng.randint(1, 25)):
                t += rng.choice([0.0, rng.uniform(0, 0.4), rng.uniform(0.4, 3), rng.uniform(3, 12)])
                end = t + rng.uniform(0.01, 4)
                group = []
                for _ in range(rng.choice([0, 1, 2, 3, 5, 9])):
                    if rng.random() < 0.3:
                        k = rng.choice(letters)
                        group.append((k, k, "letter"))
                    else:
                        k = rng.choice(keys)
                        group.append((k, k, "sign"))
                blocks.append((t, end, "", ""))
                resolved.append(group)
            self.compare(blocks, resolved, f"random case {case}")


if __name__ == "__main__":
    unittest.main()
