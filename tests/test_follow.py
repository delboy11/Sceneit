import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image

from sceneit_fc import app, follow, run
from sceneit_fc.follow import follow_points


class FollowTest(unittest.TestCase):
    def test_tracks_texture_then_stops_when_it_disappears(self):
        patch = np.random.default_rng(17).integers(0, 256, (19, 19), dtype=np.uint8)
        with tempfile.TemporaryDirectory() as d:
            paths = []
            for i in range(7):
                frame = np.full((100, 120), 48, dtype=np.uint8)
                if i < 6:
                    frame[31:50, 21 + 3*i:40 + 3*i] = patch
                path = Path(d) / f"{i}.png"
                Image.fromarray(frame).save(path)
                paths.append(path)
            points = follow_points(paths, 30 / 119, 40 / 99)
            self.assertEqual([(round(x*119), round(y*99)) for x, y in points],
                             [(30 + i*3, 40) for i in range(6)])
            with self.assertRaises(ValueError):
                follow_points(paths, 0, 0)
            with self.assertRaises(ValueError):
                follow_points(paths, 0.85, 0.8)

    def test_ambiguous_repeated_object_is_not_followed(self):
        patch_pixels = np.random.default_rng(2).integers(0, 256, (19, 19), dtype=np.uint8)
        with tempfile.TemporaryDirectory() as folder:
            paths = []
            for i in range(4):
                frame = np.full((90, 110), 60, dtype=np.uint8)
                frame[31:50, 31:50] = patch_pixels
                if i == 3:
                    frame[31:50, 55:74] = patch_pixels
                path = Path(folder) / f"{i}.png"
                Image.fromarray(frame).save(path)
                paths.append(path)
            self.assertEqual(len(follow_points(paths, 40 / 109, 40 / 89)), 3)

    def test_failed_graphic_edit_keeps_saved_project(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(run, "WORK", Path(folder)):
            cfg = {"name": "demo", "stage": "subs", "rev": 3}
            run.save(cfg)
            project = run.project_file(cfg)
            project.write_bytes(b"existing edit")
            body = app.FollowRequest(version=follow.version(project), frame=0, seconds=1,
                                     x=0.5, y=0.5, text="말랑!")

            def fail_after_edit(draft, *args):
                draft.write_bytes(b"partial edit")
                raise RuntimeError("render failed")

            with patch.object(app, "progress"), patch.object(follow, "add", side_effect=fail_after_edit):
                with self.assertRaises(RuntimeError):
                    app.job_follow("demo", body)
            self.assertEqual(project.read_bytes(), b"existing edit")
            self.assertEqual(run.load("demo")["rev"], 3)
