"""Offline draft tests. No editor, dataset or installed animation pack required."""
import hashlib
import string
import tempfile
import unittest
from pathlib import Path

import review_lesson as review
import isl_lesson as lesson

MARKS = (0, .1, .3, .9, 1, 1.1, 1.2)
STAMP = "00:00:00,000 --> 00:00:01,500\n"
NEXT = "00:00:01,500 --> 00:00:03,000\n"


class LessonTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "input.srt"
        self.marks = dict.fromkeys(string.ascii_lowercase + string.digits, MARKS)
        self.marks.update(dict.fromkeys(["i'm", "they're", "we", "friend", "elder sister", "not"], MARKS))

    def prepare(self, text, mode="gloss", **options):
        self.path.write_bytes(text.encode("utf-8"))
        return lesson.prepare(self.path, self.marks, mode, **options)

    def units(self, gloss, **options):
        return self.prepare(STAMP + gloss, **options)["lesson"]["cues"][0]["units"]

    def test_explicit_bilingual_preserves_source(self):
        text = "\ufeff47\r\n" + STAMP.replace("\n", "\r\n") + "First\r\nsecond.\r\nthey re my friend"
        data = self.prepare(text, "bilingual")["lesson"]
        cue = data["cues"][0]
        self.assertEqual((cue["id"], cue["sourceText"], cue["endMs"]), ("47", "First\nsecond.", 1500))
        self.assertEqual(data["revision"], hashlib.sha256(text.encode()).hexdigest())
        self.assertEqual(self.path.read_bytes(), text.encode())
        self.assertEqual([u["keys"] for u in cue["units"]], [["they're"], ["m", "y"], ["friend"]])
        self.assertEqual([e["key"] for u in cue["units"] for e in u["events"]], ["theyre", "m", "y", "friend"])
        self.assertEqual((data["groups"]["spell"], data["eventCount"]), (1, 4))
        for u in cue["units"]:
            self.assertEqual(cue["glossText"][u["start"]:u["end"]], u["text"])

    def test_captions_never_generate_gloss(self):
        for mode, text in [("english", STAMP + "First line\nmy friend"),
                           ("vtt", "WEBVTT\n\nNOTE intro\n\nSTYLE\n::cue {}\n\nREGION\nid:top\n\n"
                            "A1\n00:00.000 --> 00:01.500 align:start\n<v Lee>First line\n<b>my friend</b>")]:
            plan = self.prepare(text, mode)
            self.assertEqual(plan["lesson"]["status"], "captions-only")
            self.assertEqual(plan["lesson"]["cues"][0]["sourceText"], "First line\nmy friend")
            self.assertEqual(plan["signs"], [])
            with self.assertRaises(ValueError):
                lesson.require_complete(plan)
        with self.assertRaises(ValueError):
            lesson.parse(STAMP + "text", None)

    def test_separate_gloss_requires_same_times(self):
        track = self.path.with_name("gloss.srt")
        track.write_text("12\n" + STAMP + "friend")
        plan = self.prepare(STAMP + "Friend.", "english", gloss_file=track)
        self.assertEqual(plan["lesson"]["cues"][0]["glossId"], "12")
        with self.assertRaisesRegex(lesson.CueError, "ALIGN"):
            self.prepare(NEXT + "Friend.", "english", gloss_file=track)

    def test_numeric_text_and_missing_separator(self):
        cues = lesson.parse("1\n"+STAMP+"2026\n2\n"+NEXT+"9", "gloss")
        self.assertEqual([c["glossText"] for c in cues], ["2026", "9"])
        with self.assertRaisesRegex(lesson.CueError, "COUNTER"):
            lesson.parse(STAMP+"2026\n"+NEXT+"9", "gloss")

    def test_invalid_timestamp_structure_and_range(self):
        for text, code in [("", "EMPTY"), (STAMP+"a\n\n1\n"+NEXT+"b", "ID"), ("1\ntext\n"+STAMP+"a", "STRUCTURE"),
                           (STAMP.replace("01,500", "00,000")+"a", "INTERVAL"), (STAMP.replace("01,500", "61,500")+"a", "TIME"),
                           (STAMP+"a"*4097, "TEXT")]:
            with self.assertRaisesRegex(lesson.CueError, code):
                lesson.parse(text, "gloss")
        with self.assertRaisesRegex(lesson.CueError, "RANGE"):
            self.prepare(STAMP+"test", bounds=(1, 2))

    def test_ambiguous_sources_block_bake(self):
        for text in (STAMP+"only one", STAMP+"Hi\nhi\nhi", STAMP+"Hi\nhi\n\n"+STAMP+"Hi\nhi"):
            plan = self.prepare(text, "bilingual")
            self.assertEqual(plan["lesson"]["status"], "blocked")
            with self.assertRaisesRegex(lesson.CueError, "REVIEW"):
                lesson.require_complete(plan)

    def test_teaching_splits_and_joins(self):
        groups = self.units("i m it s we re elder sister they re")
        self.assertEqual([u["keys"] for u in groups], [["i'm"], ["i", "t"], ["s"], ["we"], ["r", "e"],
                                                        ["elder sister"], ["they're"]])
        self.assertEqual([u["keys"] for u in self.units("i, m")], [["i"], ["m"]])
        self.assertEqual(self.units("don t")[0]["keys"], ["not"])

    def test_digits_mixed_and_partial_spelling(self):
        self.assertEqual([u["keys"] for u in self.units("2026 unit42 twenty six")],
                         [list("2026"), list("unit42"), list("26")])
        del self.marks["2"]
        for u in self.units("2026 unit42 twenty six"):
            self.assertEqual((u["kind"], u["events"]), ("unresolved", []))

    def test_no_partial_non_ascii_or_long_words(self):
        for term in ("Café", "नाम", "a"*100, "22.4", "-5"):
            plan = self.prepare(STAMP + term)
            self.assertEqual(plan["lesson"]["status"], "blocked")
            self.assertEqual(plan["signs"], [])

    def test_topic_cannot_be_exempted(self):
        self.assertEqual([u["keys"] for u in self.units("that that that", number=13)], [list("that")]*3)
        self.assertEqual(self.units("that", number=6)[0]["kind"], "exempt")
        self.assertEqual(self.units("that", number=6, protect=["THAT"])[0]["keys"], list("that"))
        self.assertEqual(self.units("that")[0]["keys"], list("that"))

    def test_alias_warns_without_editing_gloss(self):
        self.marks["women"] = MARKS
        data = self.prepare(STAMP+"woman")["lesson"]
        cue = data["cues"][0]
        self.assertEqual(cue["glossText"], "woman")
        self.assertIn("check-alias", cue["warnings"])
        self.assertEqual(cue["units"][0]["keys"], ["women"])

    def test_exemptions_alone_do_not_create_a_signable_lesson(self):
        self.assertEqual(self.prepare(STAMP+"and", number=6)["lesson"]["status"], "blocked")

    def test_repeat_history_and_conflicting_initials(self):
        text = STAMP+"apple apple\n\n"+NEXT+"apple apricot"
        plan = self.prepare(text)
        cue = plan["lesson"]["cues"][1]
        self.assertEqual(cue["units"][0]["kind"], "initial")
        self.assertIn("ambiguous-initial", cue["warnings"])
        excerpt = self.prepare(text, bounds=(2, 2))["lesson"]
        self.assertEqual(excerpt["offsetMs"], 1500)
        self.assertEqual(excerpt["cues"][0]["units"][0]["keys"], list("apple"))
        self.assertEqual(excerpt["cues"][0]["units"][0]["events"][0]["atMs"], 250)

    def test_inventory_excludes_uninstalled_selection(self):
        clip = dict(path="/Game/Signs/Clips/A_My", **dict(zip("m0 s0 c0 c1 d0 m1 length".split(), MARKS)))
        index = {"my": dict(use="selected", clips={"selected": clip})}
        self.assertEqual(lesson.dictionary(index, lambda _: False), ({}, {}))
        self.assertEqual(lesson.dictionary(index, lambda _: True)[0], {"my": MARKS})

    def test_fixture_clock(self):
        root = Path(__file__).resolve().parents[1]
        plan = lesson.prepare(root / "Docs/diagnostics/clock.srt", self.marks, "bilingual")
        self.assertEqual(len(plan["blocks"]), 4)
        self.assertTrue(all(1 <= sign.rate <= 1.5 for sign in plan["signs"]))
        self.assertTrue(all(a.t1 <= b.t0 for a,b in zip(plan["signs"], plan["signs"][1:])))

    def test_review_escapes_source(self):
        data = self.prepare(STAMP+"<script>alert(1)</script>\nmy", "bilingual")["lesson"]
        data["editorChecked"] = False
        page = review.detail("Example", data)
        self.assertIn("&lt;script&gt;", page)
        self.assertNotIn("<script>alert", page)
        self.assertEqual(review.metrics(data)["events"], 2)


if __name__ == "__main__":
    unittest.main()
