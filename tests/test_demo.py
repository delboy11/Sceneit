import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sceneit_fc import demo, run


class DemoTest(unittest.TestCase):
    def test_each_copy_owns_its_media_and_opens_at_subtitle_stage(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(run, "WORK", Path(tmp)), \
                mock.patch.object(demo.timeline, "build", return_value=5) as build, \
                mock.patch.object(run, "cmd_preview"):
            first, second = demo.create(), demo.create()
            self.assertNotEqual(first, second)
            cfg = run.load(first)
            self.assertEqual((cfg["stage"], cfg["rev"], cfg["duration"]), ("subs", 1, 5))
            self.assertTrue(Path(cfg["videos"][0]).is_relative_to(Path(tmp) / first))
            self.assertEqual(Path(cfg["videos"][0]).read_bytes(), demo.SOURCE.read_bytes())
            self.assertEqual(build.call_count, 2)
            subs = json.loads((Path(tmp) / first / "subs.json").read_text())["subs"]
            self.assertEqual(len(subs), 3)
            self.assertTrue(all(0 <= sub["t0"] < sub["t1"] <= 5 for sub in subs))
            self.assertEqual(cfg["session"], {})

    def test_failed_build_removes_only_its_new_project(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(run, "WORK", Path(tmp)), \
                mock.patch.object(demo.timeline, "build", side_effect=RuntimeError("render failed")):
            existing = Path(tmp) / "기존 프로젝트"
            existing.mkdir()
            with self.assertRaisesRegex(RuntimeError, "render failed"):
                demo.create()
            self.assertEqual(list(Path(tmp).iterdir()), [existing])


if __name__ == "__main__":
    unittest.main()
