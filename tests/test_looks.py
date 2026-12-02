import unittest
from types import SimpleNamespace
from unittest import mock

from sceneit_fc import looks, run, timeline


class LooksTest(unittest.TestCase):
    def test_every_look_font_is_registered_and_shipped(self):
        reg = looks.fonts()
        known = {(f["family"], f["style"]) for f in reg.values()}
        for name in looks.names():
            for role, st in looks.overrides(name).items():
                self.assertIn(role, timeline.ROLES)
                self.assertIn((st["font"], st["fontStyle"]), known, f"{name}.{role}")
        for fname in reg:
            self.assertTrue((looks.FONTS / fname).exists(), fname)

    def test_files_for_look_keeps_base_font_only_plus_its_own(self):
        always = "Montserrat-ExtraBold.ttf"  # 영어 프리셋 폰트(작아서 늘 같이 싣는다)
        self.assertEqual({f.name for f in looks.files_for(None)}, {looks.BASE_FONT, always})
        names = {f.name for f in looks.files_for("clean")}
        self.assertEqual(names, {looks.BASE_FONT, always, "Pretendard-Black.otf", "Pretendard-Bold.otf"})

    def test_preset_shape_wins_over_look_but_font_stays(self):
        merged = looks.merge("punch", {"body": {"size": 88, "anchor": "middle"}})
        self.assertEqual(merged["body"]["font"], "Gmarket Sans TTF")
        self.assertEqual(merged["body"]["size"], 88)
        self.assertEqual(merged["title"]["font"], "Black Han Sans")
        self.assertEqual(looks.merge(None, None), {})

    def test_line_chars_depends_on_font_and_size(self):
        styles = timeline.role_styles(None, None, looks.merge("cute"))
        self.assertEqual(styles["body"]["size"], 60)
        self.assertEqual(timeline.line_chars(styles["body"]), 12)  # 주아 크기 72에서 10자 → 60이면 12자
        self.assertEqual(timeline.line_chars(styles["title"]), 7)  # 써라운드 72에서 8자 → 80이면 7자
        basic = timeline.role_styles()
        self.assertEqual(timeline.line_chars(basic["body"]), 10)  # 나눔고딕 72에서 9자 → 60이면 10자

    def test_line_chars_english_fits_more(self):
        basic = timeline.role_styles()
        self.assertEqual(timeline.line_chars(basic["title"], "en"), 10)  # 한글 8자 자리에 영어 대문자는 1.35배
        self.assertEqual(timeline.line_chars(basic["title"], "ko"), 8)
        en = timeline.role_styles(None, None, {"title": {"size": 56}})
        self.assertEqual(timeline.line_chars(en["title"], "en"), 15)  # roblox_en 제목(대문자 기준). 소문자는 19자쯤

    def test_prompt_rule_lists_every_look(self):
        rule = looks.prompt_rule()
        for name in looks.names():
            self.assertIn(name, rule)

    def test_new_project_look_modes(self):
        base = dict(video=["a.mp4"], situation="s", preset=None, style=None, rules=None, cut=None, layout="cover", length=None, model="m")
        with mock.patch.object(run.fc, "probe", return_value={"width": 1080, "height": 1920}), mock.patch.object(run, "save"):
            auto = run.cmd_new(SimpleNamespace(name="x", **base))
            fixed = run.cmd_new(SimpleNamespace(name="x", look="cute", **base))
            basic = run.cmd_new(SimpleNamespace(name="x", look="basic", **base))
        self.assertEqual((auto["look_auto"], auto["look"]), (True, None))
        self.assertEqual((fixed["look_auto"], fixed["look"]), (False, "cute"))
        self.assertEqual((basic["look_auto"], basic["look"]), (False, None))


if __name__ == "__main__":
    unittest.main()
