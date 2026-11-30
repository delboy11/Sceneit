import concurrent.futures
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from sceneit_fc import preview, run


class PreviewTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.patch = mock.patch.object(run, "WORK", Path(self.tmp.name))
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.cfg = {"name": "project"}
        self.project = run.project_file(self.cfg)
        self.project.parent.mkdir()
        self.project.write_text("initial")

    def render(self, draft, output, preview=True):
        output.write_bytes(draft.read_bytes())

    def test_simultaneous_requests_share_one_finished_immutable_file(self):
        with mock.patch.object(preview.fc, "export_video", side_effect=self.render) as render:
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                files = list(pool.map(lambda _: preview.prepare(self.cfg), range(4)))
            self.assertEqual(render.call_count, 1)
            self.assertEqual(len(set(files)), 1)
            self.assertEqual(files[0].read_bytes(), b"initial")
            old = preview.revision(self.cfg)
            self.project.write_text("new saved editing content")
            fresh = preview.prepare(self.cfg)
            self.assertNotEqual(fresh, files[0])
            self.assertEqual(preview.prepare(self.cfg, old), files[0])

    def test_changed_project_during_render_is_not_published(self):
        def changed(draft, output, preview=True):
            self.render(draft, output)
            self.project.write_text("changed while rendering")
        with mock.patch.object(preview.fc, "export_video", side_effect=changed):
            with self.assertRaisesRegex(ValueError, "바뀌었어요"):
                preview.prepare(self.cfg)
        self.assertEqual(list((self.project.parent / ".sceneit-preview").iterdir()), [])

    def test_cache_is_bounded_and_old_urls_fail_without_rerendering(self):
        with mock.patch.object(preview.fc, "export_video", side_effect=self.render) as render:
            old = preview.revision(self.cfg)
            for i in range(5):
                self.project.write_text("x" * (i + 1))
                preview.prepare(self.cfg)
            self.assertEqual(len(list((self.project.parent / ".sceneit-preview").glob("*.mp4"))), 3)
            with self.assertRaisesRegex(ValueError, "최신 미리보기"):
                preview.prepare(self.cfg, old)
            self.assertEqual(render.call_count, 5)
            with self.assertRaises(ValueError):
                preview.prepare(self.cfg, "../../a")


if __name__ == "__main__":
    unittest.main()
