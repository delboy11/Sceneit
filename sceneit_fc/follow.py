"""완성 화면에서 선택한 무늬를 따라가는 짧은 반응 자막."""
import hashlib

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from PIL import Image

from . import fc, timeline

RATE = 10
WIDTH, HEIGHT = 270, 480
RADIUS, SEARCH = 9, 30


def version(project):
    return hashlib.sha256(project.read_bytes()).hexdigest()


def frames(project, folder, start, end):
    result, = fc.run([("file.exportMedia", {
        "path": str(folder / "frame.png"), "format": "png", "width": WIDTH, "height": HEIGHT,
        "fps": RATE, "audio": False, "range": "custom", "startSeconds": start,
        "endSeconds": end, "wait": True,
    })], project=project)
    if result.get("offlineMedia"):
        raise ValueError("원본 영상을 다시 연결해 주세요.")
    return sorted(folder.glob("frame*.png"))


def follow_points(paths, x, y):
    """첫 무늬와 직전 무늬가 모두 일치하는 동안만 위치를 반환한다."""
    points = []
    for path in paths:
        with Image.open(path) as im:
            frame = np.asarray(im.convert("L"), dtype=np.float32)
        h, w = frame.shape
        if not points:
            cx, cy = round(x * (w - 1)), round(y * (h - 1))
            if not (RADIUS <= cx < w - RADIUS and RADIUS <= cy < h - RADIUS):
                raise ValueError("화면 가장자리에서 조금 안쪽을 선택해 주세요.")
        else:
            if np.abs(frame - previous).mean() > 35:
                break
            left, top = max(0, cx - SEARCH - RADIUS), max(0, cy - SEARCH - RADIUS)
            region = frame[top:cy + SEARCH + RADIUS + 1, left:cx + SEARCH + RADIUS + 1]
            windows = sliding_window_view(region, initial.shape)
            centered = windows - windows.mean(axis=(-1, -2), keepdims=True)
            norms = np.sqrt(np.einsum("ijxy,ijxy->ij", centered, centered)).clip(min=1)
            # 최초 모양과 직전 모양 양쪽을 확인해 비슷한 배경으로 옮겨 붙는 것을 줄인다.
            score = np.minimum(np.einsum("ijxy,xy->ij", centered, initial),
                               np.einsum("ijxy,xy->ij", centered, recent)) / norms
            iy, ix = np.unravel_index(score.argmax(), score.shape)
            best = score[iy, ix]
            if best < 0.65:
                break
            score[max(0, iy-4):iy+5, max(0, ix-4):ix+5] = -1
            if score.max() > best - 0.025:
                break
            cx, cy = left + int(ix) + RADIUS, top + int(iy) + RADIUS
        patch = frame[cy - RADIUS:cy + RADIUS + 1, cx - RADIUS:cx + RADIUS + 1]
        if patch.std() < 5:
            break
        patch = patch - patch.mean()
        recent = patch / np.linalg.norm(patch)
        if not points:
            initial = recent
        points.append((cx / (w - 1), cy / (h - 1)))
        previous = frame
    if len(points) < 3:
        raise ValueError("대상을 충분히 추적하지 못했어요. 윤곽이나 무늬가 뚜렷한 곳을 선택해 주세요.")
    return points


def add(project, folder, frame, seconds, x, y, text, style):
    seq = fc.inspect_sequence(project)
    # 원래 컷의 경계를 넘어 다음 장면의 비슷한 무늬를 추적하지 않는다.
    stop = min([seq["durationFrames"]] + [
        it["endFrame"] for t in seq["video"] for it in t["items"]
        if it["startFrame"] <= frame < it["endFrame"]
    ])
    start = frame / timeline.FPS
    end = min(start + seconds, stop / timeline.FPS)
    if end - start < 0.3 - 1e-8:
        raise ValueError("컷이 끝나기 최소 0.3초 전에 시작점을 잡아 주세요.")
    images = frames(project, folder, start, end)
    points = follow_points(images, x, y)
    duration = min(end - start, len(points) / RATE)
    width, height = seq["settings"]["width"], seq["settings"]["height"]
    size = style["size"]

    def position(point):
        # 가운데 정렬한 반응 자막을 대상보다 약간 위에 놓는다.
        pad = min(width / 2, size * len(text) / 2 + 8)
        return [max(pad, min(width - pad, point[0] * width)),
                max(size + 8, min(height - 8, point[1] * height - size * 0.6))]

    # 새 트랙에 추가해야 기존 타임라인의 영상이나 사용자가 만든 그래픽을 덮지 않는다.
    _, graphic = fc.run([
        ("sequence.addTracks", {"video": 1, "audio": 0}),
        ("graphics.newText", {"newClip": True, "track": len(seq["video"]), "text": text,
                              "time": round(start * fc.TICKS), "seconds": duration,
                              "font": style["font"], "fontStyle": style["fontStyle"],
                              "size": size, "position": position(points[0])}),
    ], project=project, save=True)
    target = {"clip": graphic["clip"], "layer": graphic["layer"]}
    steps = [("graphics.set", {**target, "props": {"align": "center", "stroke": True,
              "stroke_color": style["outlineColor"], "stroke_width": style["outline"]}})]
    for i, point in enumerate(points):
        steps.append(("graphics.set", {**target, "props": {"position": position(point)},
                     "time": round((start + i / RATE) * fc.TICKS), "keyframe": True}))
    fc.run(steps, project=project, save=True)
    return duration
