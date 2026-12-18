"""Run with python -B -m unittest discover -s Tools -p test_signsaathi_doctor.py."""
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

import signsaathi_doctor as doctor


def entry(variant="Hello"):
    marks = dict(zip(doctor.MARKS, (0, .1, .2, .8, .9, 1, 1.2)))
    marks.update(fps=30, path="/Game/Signs/Clips/A_" + variant)
    return {"use": variant, "clips": {variant: marks}}


class DoctorTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.report = doctor.Report()
        self.index = {"hello": entry()}
        self.files = {"Content/Signs/Clips/A_Hello.uasset": "local",
                      "Content/Signs/Montages/AM_hello.uasset": "local"}
        self.editor = dict(schema=1, index_sha256="digest", captured=time.time(),
                           level="/Game/Main", engine="5.9.0", targets={"hello": "/Game/Signs/Clips/A_Hello"},
                           lengths={"hello": 1.2}, durations={"hello": .6}, actors=[],
                           animation=None, body=None, unsupported=[],
                           dependencies=["/Game/Main", doctor.REST, "/Game/Signs/Clips/A_Hello"])

    def ids(self):
        return {r["id"] for r in self.report.findings}

    def test_pointer_and_truncated_asset(self):
        path = self.folder / "one.uasset"
        self.assertEqual(doctor.file_state(path), "missing")
        path.write_bytes(doctor.POINTER + b"v1\n")
        self.assertEqual(doctor.file_state(path), "pointer")
        path.write_bytes(b"")
        self.assertEqual(doctor.file_state(path), "invalid")

    def test_missing_selected_variant(self):
        self.index["hello"] = entry("Hello_redo")
        marks, bad = doctor.catalog(self.report, self.index, self.files, self.editor)
        self.assertFalse(marks)
        self.assertIn("hello", bad)
        self.assertEqual(self.ids(), {"VARIANT_MISMATCH", "ABSENT_SELECTION"})

    def test_invalid_marks(self):
        for bad in [float("nan"), float("inf"), -1, .2, 2, "0.3", False]:
            with self.subTest(value=bad):
                self.index["hello"]["clips"]["Hello"]["c1"] = bad
                marks, _ = doctor.catalog(self.report, self.index, self.files)
                self.assertFalse(marks)
                self.assertIn("BAD_MARKS", self.ids())

    def test_duplicate_alias(self):
        self.index["he llo"] = entry()
        doctor.catalog(self.report, self.index, self.files)
        self.assertIn("ALIAS_COLLISION", self.ids())
        self.assertEqual(self.report.result("lesson")["exit_code"], 1)

    def test_no_direct_mapping(self):
        del self.files["Content/Signs/Montages/AM_hello.uasset"]
        _, bad = doctor.catalog(self.report, self.index, self.files)
        self.assertEqual(bad, {"hello"})
        self.assertIn("UNMAPPED", self.ids())

    def test_length_and_short_core(self):
        self.editor["lengths"]["hello"] = 1.5
        self.editor["durations"]["hello"] = .01
        _, bad = doctor.catalog(self.report, self.index, self.files, self.editor)
        self.assertIn("hello", bad)
        self.assertEqual(self.ids(), {"STALE_TIMING", "SHORT_CORE"})

    def test_reject_old_snapshot_or_different_index(self):
        path = self.folder / "editor.json"
        for changes in (dict(captured=time.time()-3700), dict(index_sha256="wrong"),
                        dict(level="/Game/Other"), dict(dependencies=[])):
            path.write_text(json.dumps({**self.editor, **changes}))
            self.assertIsNone(doctor.read_editor(self.report, path, "digest"))
        self.assertIn("EDITOR_INVALID", self.ids())

    def test_missing_studio(self):
        path = self.folder / "editor.json"
        path.write_text(json.dumps(self.editor))
        self.assertIsNotNone(doctor.read_editor(self.report, path, "digest"))
        self.assertIn("SCENE", self.ids())

    def test_separate_scope_failures(self):
        self.report.add("release", "NOT_IN_HEAD", "clip", "check pack")
        self.report.add("authoring", "INPUT_DIR", "trainer", "relink")
        self.assertEqual(self.report.result("lesson")["exit_code"], 0)
        self.assertEqual(self.report.result()["exit_code"], 1)
        self.assertEqual(self.report.result("release")["exit_code"], 1)

    def simulate(self, text, bounds=None):
        sub = self.folder / "private.srt"
        sub.write_text(text, encoding="utf8")
        marks, bad = doctor.catalog(self.report, self.index, self.files)
        with patch.object(doctor, "lesson_files", return_value=(sub, self.folder / "private.mp4")):
            doctor.check_lesson(self.report, self.folder, 6, bounds, self.index, marks, bad, None)
        return self.report.result("lesson")

    def test_private_text_excluded(self):
        data = self.simulate("1\n00:00:00,000 --> 00:00:01,000\nPrivate English\nhello secret42")
        self.assertEqual(data["exit_code"], 1)
        self.assertIn("UNREPRESENTED", self.ids())
        for private in ("secret42", "Private English", str(self.folder), "private.srt"):
            self.assertNotIn(private, json.dumps(data))

    def test_invalid_cue_cannot_shift_selection(self):
        self.simulate("00:00:00,000 --> 00:00:00,000\nEnglish\nhello\n\n"
                      "00:00:01,000 --> 00:00:02,000\nEnglish\nhello", [1, 1])
        self.assertIn("CUE_COUNT", self.ids())

    def test_empty_match(self):
        self.simulate("00:00:00,000 --> 00:00:01,000\nEnglish\nand")
        self.assertIn("EMPTY_PLAN", self.ids())

    def test_valid_cue_and_tail(self):
        data = self.simulate("00:00:00,000 --> 00:00:00,100\nEnglish\nhello")
        self.assertEqual(data["exit_code"], 0)
        self.assertEqual(data["stats"]["simulation"]["events"], 1)
        self.assertIn("TAIL", self.ids())

    def test_duplicate_source_id(self):
        (self.folder / "Video Links.txt").write_text(
            "1 - https://youtu.be/abcdefghijk\n2 - https://youtu.be/abcdefghijk\n")
        with self.assertRaises(ValueError):
            doctor.lesson_files(self.folder, 1)


if __name__ == "__main__":
    unittest.main()
