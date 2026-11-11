# Claude가 볼 시트: 0.5초마다 뽑은 화면을 시간순으로 4장씩 이어붙인 이미지.
import json
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from . import fc

LABEL = 30
WIDTH = 360


def _assemble(frame_lists, out, per=4):
    font = ImageFont.load_default(size=22)
    index = []
    for vi, frames in enumerate(frame_lists):
        times = [i * 0.5 for i in range(len(frames))]
        for s in range(0, len(frames), per):
            chunk = frames[s : s + per]
            ims = [Image.open(p).convert("RGB") for p in chunk]
            w, ch = ims[0].size
            sheet = Image.new("RGB", (w * per, ch + LABEL), "white")
            d = ImageDraw.Draw(sheet)
            for k, im in enumerate(ims):
                sheet.paste(im, (k * w, LABEL))
                d.text((k * w + 6, 3), f"v{vi}  {times[s + k]:.1f}s", fill="black", font=font)
                if k:
                    d.line([(k * w, 0), (k * w, ch + LABEL)], fill="white", width=3)
            name = f"v{vi}_{s // per:03d}.jpg"
            sheet.save(out / name, quality=85)
            index.append({"file": name, "video": vi, "t_from": times[s], "t_to": times[s + len(chunk) - 1]})
    (out / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1))
    return index


def _fresh(out):
    out = Path(out)
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    return out


def source_sheets(videos, out):
    """원본 영상들의 시트 (1단계: 컷 고르기용)."""
    out = _fresh(out)
    lists = [fc.video_frames(v, out / f"_f{i}", WIDTH) for i, v in enumerate(videos)]
    index = _assemble(lists, out)
    for i in range(len(videos)):
        shutil.rmtree(out / f"_f{i}")
    return index


def project_sheets(project, out):
    """편집된 세로 시퀀스의 시트 (2단계: 자막 쓰기용). 칸 하나가 최종 9:16 화면 그대로다."""
    out = _fresh(out)
    frames = fc.export_frames(project, out / "_f0", WIDTH, WIDTH * 16 // 9)
    index = _assemble([frames], out)
    shutil.rmtree(out / "_f0")
    return index


def describe(index):
    parts = []
    for vi in sorted({x["video"] for x in index}):
        files = [x["file"] for x in index if x["video"] == vi]
        end = max(x["t_to"] for x in index if x["video"] == vi)
        parts.append(f"- 영상 {vi}: {files[0]} ~ {files[-1]} ({len(files)}장, 약 {end:.1f}초)")
    return "\n".join(parts)
