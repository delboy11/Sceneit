"""AI 연결 없이 열어 직접 편집하고 저장할 수 있는 연습 프로젝트."""
import json
import shutil
import tempfile
import time
from pathlib import Path

from . import run, timeline

SOURCE = Path(__file__).resolve().parent / "assets" / "demo" / "wakppu.mp4"
SUBS = [
    {"t0": 0, "t1": 5, "role": "title", "text": "로블록스 왁뿌\n밟는 맛 판정"},
    {"t0": 0, "t1": 3, "role": "body", "text": "말랑한 젤리 위로"},
    {"t0": 3, "t1": 5, "role": "body", "text": "다음은 뽁뽁이!"},
]


def needs_connection(cfg):
    if "connection_selected" in cfg:
        return cfg["connection_selected"] is False
    # 이전 샘플은 선택 여부를 저장하지 않아, 생성 당시의 고유 필드를 함께 확인한다.
    return (cfg.get("name", "").startswith("샘플 편집-")
            and cfg.get("model") == "claude-opus-5-5"
            and not cfg.get("cost") and not cfg.get("session")
            and cfg.get("situation") == "로블록스 왁뿌에서 젤리와 뽁뽁이를 차례로 밟아 봤어."
            and len(cfg.get("videos", [])) == 1
            and Path(cfg["videos"][0]).name == "wakppu.mp4")


def create():
    run.WORK.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="샘플 편집-", dir=run.WORK))
    try:
        source = folder / "src" / "wakppu.mp4"
        source.parent.mkdir()
        shutil.copyfile(SOURCE, source)
        plan = {"cuts": [{"src": 0, "t0": 0, "t1": 3}, {"src": 0, "t0": 4, "t1": 6}]}
        cfg = {
            "name": folder.name,
            "videos": [str(source)],
            "situation": "로블록스 왁뿌에서 젤리와 뽁뽁이를 차례로 밟아 봤어.",
            "style": str(run.PKG / "assets" / "style.md"),
            "rules": str(run.PKG / "assets" / "rules.md"),
            "cut": "minimal", "layout": "fit", "frame": "black", "length": "5",
            "model": "", "connection_selected": False, "effort": "", "preset": None, "lang": "ko", "checks": {},
            "captions": {}, "cost": {}, "session": {}, "look": "cute", "look_auto": False,
            "stage": "subs", "subs_current": True, "rev": 1,
        }
        for filename, data in (("plan.json", plan), ("subs.json", {"subs": SUBS})):
            (folder / filename).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        cfg["duration"] = timeline.build(
            run.project_file(cfg), cfg["videos"], plan["cuts"], cfg["layout"], SUBS,
            frame_style="black", overrides=run.caption_overrides(cfg),
        )
        chat = [{
            "role": "note", "t": time.time(),
            "text": "타임라인 편집에서 컷과 자막을 바꾸거나 바로 MP4로 저장해 보세요. 채팅으로 수정하려면 모델을 선택해 주세요.",
        }]
        (folder / "chat.json").write_text(json.dumps(chat, ensure_ascii=False), encoding="utf-8")
        run.save(cfg)
        return folder.name
    except BaseException:
        shutil.rmtree(folder)
        raise
