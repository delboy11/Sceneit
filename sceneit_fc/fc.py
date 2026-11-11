# FilmCraft 헤드리스 CLI(filmcraft-cli) 호출. 영상 읽기·자르기·자막·렌더를 전부 여기로 한다(ffmpeg 없음).
# 명령 목록: bin/filmcraft-cli commands / describe <id>
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TICKS = 254_016_000_000  # FilmCraft 시간 단위: 1초 = 이 만큼의 tick
DATA = ROOT / "work" / ".filmcraft"  # 사용자 FilmCraft 설정과 섞이지 않게 따로 둔다
APP_ID = "ai.storyteller.filmcraft"


def binary():
    p = os.environ.get("SCENEIT_FC") or ROOT / "bin" / "filmcraft-cli"
    if Path(p).exists():
        return str(p)
    found = shutil.which("filmcraft-cli")
    if found:
        return found
    raise RuntimeError("filmcraft-cli가 없어요. python scripts/get_filmcraft.py 로 받으세요")


def available():
    try:
        binary()
        return True
    except RuntimeError:
        return False


def _cmd(args, project=None, save=False, save_as=None):
    cmd = [binary(), "--compact", "--data-dir", str(DATA)]
    if project:
        cmd += ["--project", str(project)]
    if save:
        cmd.append("--save")
    if save_as:
        cmd += ["--save-as", str(save_as)]
    return cmd + [str(a) for a in args]


def call(args, **kw):
    r = subprocess.run(_cmd(args, **kw), capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"filmcraft-cli {args[0]} 실패: {(r.stderr or r.stdout).strip()[-800:]}")
    return r.stdout


def run(steps, **kw):
    """steps: [(명령 id, params)]. 한 프로세스에서 순서대로 실행하고 각 결과를 돌려준다."""
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8") as f:
        for cid, params in steps:
            f.write(json.dumps({"id": cid, "params": params}, ensure_ascii=False) + "\n")
    try:
        r = subprocess.run(_cmd(["run", f.name], **kw), capture_output=True, text=True)
    finally:
        os.unlink(f.name)
    lines = [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]
    bad = [x for x in lines if not x.get("ok")]
    if r.returncode or bad or len(lines) != len(steps):
        why = bad[0] if bad else (r.stderr or r.stdout).strip()[-800:]
        raise RuntimeError(f"filmcraft-cli 실패: {why}")
    return [x.get("result") for x in lines]


def probe(path):
    d = json.loads(call(["probe", path]))
    v = d.get("video") or {}
    if not v:
        raise RuntimeError(f"영상 트랙이 없어요: {Path(path).name}")
    return {
        "duration": d["duration"] / TICKS,
        "width": v["width"],  # 회전이 반영된 화면 기준 크기
        "height": v["height"],
        "audio": bool(d.get("audio_streams")),
        "hdr": str(v.get("color", {}).get("transfer", "")).lower() in ("hlg", "pq", "smpte2084"),
    }


def inspect_sequence(project):
    return json.loads(call(["inspect", "sequence"], project=project))


def export_frames(project, out_dir, width, height):
    """프로젝트의 활성 시퀀스를 0.5초마다 한 장씩 PNG로. 시간순 파일 목록을 돌려준다."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    run([("file.exportMedia", {"path": str(out_dir / "f.png"), "format": "png", "fps": 2, "width": width, "height": height, "audio": False, "wait": True})], project=project)
    return sorted(out_dir.glob("f*.png"))


def video_frames(video, out_dir, width=360):
    """원본 영상 하나를 0.5초마다 한 장씩 PNG로."""
    info = probe(video)
    height = max(2, round(width * info["height"] / info["width"] / 2) * 2)
    tmp = Path(out_dir) / "_frames.fcproj"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    run(
        [
            ("file.newProject", {"name": "frames"}),
            ("file.import", {"paths": [str(video)]}),
            ("file.newSequenceFromClip", {"items": [1]}),
        ],
        save_as=tmp,
    )
    try:
        return export_frames(tmp, out_dir, width, height)
    finally:
        tmp.unlink(missing_ok=True)
        (tmp.parent / f".{tmp.name}.lock").unlink(missing_ok=True)


def make_proxy(video, out, scale=0.25):
    """편집 화면용 가벼운 사본(H.264 SDR, ¼ 크기). 웹 FilmCraft는 스레드가 하나라 HDR 원본을 그대로 쓰면 UI가 버벅인다.
    프로젝트에 프록시로 붙여도 렌더는 원본으로 한다."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".fcproj")
    run(
        [
            ("file.newProject", {"name": "proxy"}),
            ("file.import", {"paths": [str(video)]}),
            ("file.newSequenceFromClip", {"items": [1]}),
        ],
        save_as=tmp,
    )
    part = out.with_name(out.stem + ".part.mp4")
    try:
        settings = {"bitrateMode": "crf", "crf": 26}
        call(["export", part, "--format", "h264", "--scale", scale, "--gpu-rendering", "auto", "--settings", json.dumps(settings)], project=tmp)
        part.rename(out)
    finally:
        part.unlink(missing_ok=True)
        tmp.unlink(missing_ok=True)
        (tmp.parent / f".{tmp.name}.lock").unlink(missing_ok=True)
    return out


def export_video(project, out, preview=False):
    # file.exportMedia에는 GPU 렌더 옵션이 없어서 export 하위 명령을 쓴다(GPU가 CPU보다 3배쯤 빠르다).
    settings = {"burnCaptions": True, "bitrateMode": "crf", "crf": 28 if preview else 18}
    args = ["export", out, "--format", "h264", "--gpu-rendering", "auto", "--settings", json.dumps(settings)]
    if preview:
        args += ["--scale", "0.5"]
    return json.loads(call(args, project=project))


def open_in_app(project):
    """FilmCraft 데스크톱 앱으로 연다(macOS). 앱이 없으면 RuntimeError."""
    r = subprocess.run(["open", "-b", APP_ID, str(project)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("FilmCraft 앱이 없어요. https://getartcraft.com/apps/filmcraft 에서 받아 설치하세요")
