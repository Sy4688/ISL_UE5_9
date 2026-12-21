"""Compare a private approved lesson plan with the branch scheduler, offline."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Content" / "Python"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import isl_schedule as schedule
import cueTiming


def verify(root):
    prefix = "NewVideo7Rendered"
    temp = root / "Saved" / "Temp"

    def read(name):
        return json.loads((temp / (prefix + "_" + name)).read_text(encoding="utf-8-sig"))

    plan = json.loads((root / "Saved" / "Signs" / (prefix + "_plan.json")).read_text(encoding="utf-8"))
    marks = {}
    for i, key in enumerate(read("inputs.json")):
        data = read(f"{prefix}C{i:03d}.json")["marks"]
        marks[key] = [data[k] for k in "m0 s0 c0 c1 d0 m1 length".split()]
    srt, = (root / "Dataset" / "SRT Files").glob("06*.srt")
    lead = 1.2 + 8 / 30
    blocks = [(a + lead, b + lead, en, gloss)
              for a, b, en, gloss in schedule.read_srt(str(srt))]
    assert len(blocks) == 109
    signs, _, _, _ = cueTiming.schedule(schedule, blocks, marks)
    captions = read("signs.json")["signs"]
    for i, (s, old, caption) in enumerate(zip(signs, plan["signs"], captions, strict=True)):
        assert s.key == old["key"] == caption["key"], i
        assert s.block == old["block"] and s.t1 <= blocks[s.block][1] + 1e-5, i
        for field in ("t0", "t1"):
            assert abs(getattr(s, field) - old[field]) < 1e-5, i
            assert abs(old[field] - 8 / 30 - caption[field]) < 1e-5, i
    assert sum(s.kind == "letter" for s in signs) == 122
    assert [sum(s.key == k for s in signs) for k in ("he's", "she's")] == [7, 7]
    print("Verified 109 cues, 513 events and the eight-frame caption offset.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable verification")
    verify(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT)
