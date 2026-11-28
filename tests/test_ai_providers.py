import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from urllib.error import HTTPError

from sceneit_fc import ai


class Providers(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        (self.folder / "index.json").write_text('[{"file":"v0_000.jpg"}]')
        (self.folder / "v0_000.jpg").write_bytes(b"image")
        (self.folder / "style.md").write_text("친근한 말투")
        (self.folder / "rules.md").write_text("JSON만 출력")
        (self.folder / "plan.json").write_text('{"cuts":[{"src":0,"t0":0,"t1":2}]}')
        self.env = mock.patch.dict(os.environ, {}, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)
        for vendor in ai.API_VENDORS:
            ai.set_api_key("", vendor)
            self.addCleanup(ai.set_api_key, "", vendor)

    def test_api_sends_images_rules_and_current_plan_without_persisting_key(self):
        ai.set_api_key("test-secret")
        response = {"status":"completed", "usage":{"input_tokens":15},
                    "output":[{"type":"message","content":[{"type":"output_text","text":'{"subs":[]}'}]}]}
        def respond(req, **kw):
            self.assertEqual(req.full_url, "https://api.openai.com/v1/responses")
            body = json.loads(req.data)
            self.assertFalse(body["store"])
            self.assertNotIn("tools", body)
            self.assertEqual(body["model"], "chosen-model")
            contents = body["input"][0]["content"]
            self.assertIn("친근한 말투", contents[0]["text"])
            self.assertIn('"cuts"', contents[0]["text"])
            self.assertIn("마지막 자막만 고쳐", contents[0]["text"])
            self.assertTrue(contents[1]["image_url"].startswith("data:image/jpeg;base64,"))
            self.assertNotIn("test-secret", req.data.decode())
            return io.BytesIO(json.dumps(response).encode())
        with mock.patch.object(ai, "urlopen", side_effect=respond):
            data, meta = ai.ask("마지막 자막만 고쳐", self.folder, "openai:chosen-model", resume="old-cli-session")
        self.assertEqual(data, {"subs":[]})
        self.assertIsNone(meta["session"])
        self.assertFalse(meta["cost_known"])
        self.assertEqual(meta["usage"]["input_tokens"], 15)
        self.assertFalse(any("test-secret" in p.read_text(errors="ignore") for p in self.folder.iterdir()))

    def test_frame_path_cannot_escape_stage_folder_or_follow_symlink(self):
        outside = self.folder.parent / "not-a-frame.txt"
        (self.folder / "index.json").write_text('[{"file":"../not-a-frame.txt"}]')
        with self.assertRaisesRegex(RuntimeError, "경로"):
            ai._context("prompt", self.folder)
        with tempfile.NamedTemporaryFile(suffix=".jpg") as f:
            (self.folder / "outside.jpg").symlink_to(f.name)
            (self.folder / "index.json").write_text('[{"file":"outside.jpg"}]')
            with self.assertRaisesRegex(RuntimeError, "경로"):
                ai._context("prompt", self.folder)

    def test_http_failure_does_not_leak_key_or_body(self):
        ai.set_api_key("test-secret")
        error = HTTPError("https://api.openai.com/v1/responses", 401, "test-secret", {}, io.BytesIO(b"test-secret"))
        with mock.patch.object(ai, "urlopen", side_effect=error):
            with self.assertRaises(RuntimeError) as caught:
                ai.ask("JSON", self.folder, "openai:model")
        self.assertIn("401", str(caught.exception))
        self.assertNotIn("test-secret", str(caught.exception))

    def test_codex_receives_images_read_only_and_no_shell_and_cli_uses_stdin(self):
        def execute(cmd, **kw):
            self.assertIn("--ephemeral", cmd)
            self.assertIn("read-only", cmd)
            self.assertIn("features.shell_tool=false", cmd)
            self.assertIn("--ignore-user-config", cmd)
            self.assertIn("--image", cmd)
            self.assertIn('model_reasoning_effort="high"', cmd)
            self.assertEqual(cmd[-1], "-")
            self.assertIn("JSON", kw["input"])
            self.assertEqual(cmd[cmd.index("--model")+1], "chosen-model")
            Path(cmd[cmd.index("--output-last-message")+1]).write_text('{"cuts":[]}')
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        with mock.patch.object(ai, "cli_path", return_value="/test/codex"), mock.patch.object(ai.subprocess, "run", side_effect=execute):
            data, meta = ai.ask("JSON", self.folder, "codex:chosen-model", effort="high")
        self.assertEqual(data, {"cuts":[]})
        self.assertIsNone(meta["session"])

    def test_existing_claude_models_and_resume_remain_compatible(self):
        response = {"result":'{"subs":[]}',"total_cost_usd":.4,"duration_ms":50,"session_id":"s1"}
        with mock.patch.object(ai, "cli_path", return_value="/test/claude"), mock.patch.object(ai.subprocess,"run",return_value=SimpleNamespace(returncode=0,stdout=json.dumps(response))) as run:
            _, meta = ai.ask("JSON", self.folder, "claude-custom", resume="s1")
        cmd=run.call_args.args[0]
        self.assertEqual(cmd[cmd.index("--model")+1], "claude-custom")
        self.assertEqual(cmd[cmd.index("--resume")+1], "s1")
        self.assertEqual(meta["session"],"s1")
        self.assertEqual(meta["cost"],.4)

    def test_missing_key_and_timeout_are_actionable(self):
        with self.assertRaisesRegex(RuntimeError, "API 키"):
            ai.ask("JSON", self.folder, "openai:model")
        with mock.patch.object(ai.subprocess,"run",side_effect=subprocess.TimeoutExpired("cmd",300)):
            with self.assertRaisesRegex(RuntimeError,"시간"):
                ai._run(["test"])

    def test_vendor_keys_and_image_formats_are_isolated(self):
        cases = [
            ("anthropic", "claude-sonnet-5-5", {"stop_reason":"end_turn", "content":[{"type":"text","text":'{"cuts":[]}'}]}),
            ("moonshot", "kimi-k3.1-pro", {"choices":[{"finish_reason":"stop","message":{"content":'{"cuts":[]}'}}]}),
            ("deepseek", "deepseek-flash", {"choices":[{"finish_reason":"stop","message":{"content":'{"cuts":[]}'}}]}),
            ("openrouter", "google/gemini-3-flash-preview", {"choices":[{"finish_reason":"stop","message":{"content":'{"cuts":[]}'}}]}),
        ]
        for vendor, model, response in cases:
            with self.subTest(vendor=vendor):
                ai.set_api_key("test-" + vendor, vendor)
                def respond(req, **kw):
                    self.assertEqual(req.full_url, ai.API_VENDORS[vendor][2])
                    headers = {k.lower():v for k,v in req.header_items()}
                    body = json.loads(req.data)
                    self.assertEqual(body["model"], model)
                    image = body["messages"][0]["content"][1]
                    if vendor == "anthropic":
                        self.assertEqual(headers["x-api-key"], "test-anthropic")
                        self.assertEqual(headers["anthropic-version"], "2026-10-21")
                        self.assertEqual(image["source"]["media_type"], "image/jpeg")
                        self.assertNotIn("authorization", headers)
                    else:
                        self.assertEqual(headers["authorization"], "Bearer test-"+vendor)
                        self.assertTrue(image["image_url"]["url"].startswith("data:image/jpeg;base64,"))
                    if vendor == "openrouter":
                        self.assertEqual(body["provider"], {"require_parameters":True,"allow_fallbacks":False})
                    self.assertNotIn("test-"+vendor, req.data.decode())
                    self.assertNotIn("tools", body)
                    return io.BytesIO(json.dumps(response).encode())
                with mock.patch.object(ai,"urlopen",side_effect=respond):
                    data,meta=ai.ask("JSON",self.folder,vendor+":"+model)
                self.assertEqual(data,{"cuts":[]})
                self.assertIsNone(meta["session"])
                self.assertFalse(meta["cost_known"])

    def test_each_vendor_uses_only_its_matching_environment_key(self):
        with mock.patch.dict(os.environ,{"DEEPSEEK_API_KEY":"environment-deepseek"}):
            self.assertTrue(ai.has_api_key("deepseek"))
            self.assertFalse(ai.has_api_key("moonshot"))
            ai.set_api_key("memory-deepseek","deepseek")
            self.assertEqual(ai._api_key("deepseek"),"memory-deepseek")
            ai.set_api_key("","deepseek")
            self.assertEqual(ai._api_key("deepseek"),"environment-deepseek")

    def test_text_only_models_fail_before_http_and_accept_unknown_visual_model_ids(self):
        for vendor,model in (("deepseek","deepseek-v4-pro"),("deepseek","deepseek-reasoner"),
                             ("moonshot","moonshot-v1-8k"),("moonshot","kimi-k2-thinking"),
                             ("anthropic","claude-2.1"),("openai","text-embedding-3-small"),
                             ("openrouter","deepseek/deepseek-v4-pro")):
            with self.subTest(vendor=vendor,model=model), mock.patch.object(ai,"urlopen") as request:
                with self.assertRaises(RuntimeError):
                    ai.ask("JSON",self.folder,vendor+":"+model)
                request.assert_not_called()
        for vendor,model in (("openai","new-vision-id"),("anthropic","claude-future"),
                             ("moonshot","kimi-future"),("openrouter","org/new-visual-model")):
            self.assertIsNone(ai.validate_api_model(vendor,model))

    def test_redirect_handler_never_forwards_authorization_or_x_api_key(self):
        req=ai.Request("https://api.anthropic.com/v1/messages",data=b"{}",
                       headers={"x-api-key":"private","Authorization":"Bearer private"})
        handler=ai._NoRedirect()
        self.assertIsNone(handler.redirect_request(req,None,302,"Moved",{},"https://other.example"))
        with mock.patch.object(ai,"build_opener") as builder:
            ai.urlopen(req,timeout=3,context=None)
            self.assertIsInstance(builder.call_args.args[0],ai._NoRedirect)
        ai.set_api_key("private","moonshot")
        error=HTTPError(ai.API_VENDORS["moonshot"][2],302,"private",{"Location":"https://other.example"},io.BytesIO(b"private"))
        with mock.patch.object(ai,"urlopen",side_effect=error):
            with self.assertRaises(RuntimeError) as caught:
                ai.ask("JSON",self.folder,"moonshot:kimi-k3.1-pro")
        self.assertIn("주소 이동",str(caught.exception))
        self.assertNotIn("private",str(caught.exception))

    def test_truncated_chat_response_is_not_accepted_as_completed_json(self):
        ai.set_api_key("test-key","deepseek")
        response={"choices":[{"finish_reason":"length","message":{"content":'{"cuts":[]}'}}]}
        with mock.patch.object(ai,"urlopen",return_value=io.BytesIO(json.dumps(response).encode())):
            with self.assertRaisesRegex(RuntimeError,"완료"):
                ai.ask("JSON",self.folder,"deepseek:deepseek-flash")


if __name__ == "__main__":
    unittest.main()
