# plan.json(컷)과 subs.json(자막)으로 FilmCraft 프로젝트(.fcproj)를 만든다.
# 세로 1080x1920 30fps 시퀀스에 원본 구간을 바로 올리므로 따로 잘라 둔 영상이 없다.
#   cover: V1에 원본을 화면에 꽉 채움
#   fit  : V1에 같은 구간을 꽉 채우고 흐리게(배경), V2에 원본 전체가 보이게 맞춤
#          frame="black"이면 배경 없이 V1에 원본 전체가 보이게 맞춤(위아래 검은 여백)
# 자막은 역할(role)마다 자막 트랙 하나: 제목·본문·반응·라벨. 트랙마다 모양이 하나라 자막별 색·효과는 없다.
import json
from pathlib import Path

from . import fc, looks

W, H, FPS = 1080, 1920, 30
BLUR = 80

CAPTION = {
    "font": "NanumGothic",  # sceneit_fc/assets/fonts (웹 편집 화면에도 같은 폰트를 넣는다). 자막 스타일 묶음(looks)이 역할별로 바꾼다
    "fontStyle": "Bold",
    "size": 72,
    "color": "#ffffff",
    "background": False,
    "outline": 8,
    "outlineColor": "#000000",
    "align": "center",
    "anchor": "bottom",
    "margin": 0.2,  # 아래에서 20%: 쇼츠·릴스 버튼에 덜 가린다
}

# 역할별 자막 트랙 모양(본문 CAPTION 위에 덮어쓴다). 프리셋 preset.json의 "captions"로 바꿀 수 있다.
ROLES = {
    "title": {"name": "제목", "size": 80, "anchor": "top", "margin": 0.06},  # 0초부터 끝까지 위쪽 고정
    "body": {"name": "본문", "size": 60},  # 72는 화면을 너무 덮어서 줄였다(2026-11-19)
    "reaction": {"name": "반응", "size": 56, "anchor": "top", "margin": 0.38},  # 화면 위에서 약 40%: 캐릭터 머리 위쯤 짧은 반응
    "label": {"name": "라벨", "size": 48, "anchor": "top", "margin": 0.245},  # 게임 이름 같은 라벨. 두 줄 제목(0.06~0.23) 아래, fit 화면(0.29~) 위
}


def role_styles(fit_video=None, caption=None, overrides=None):
    """역할 → captions.setStyle 값. caption은 본문(과 공통) 덮어쓰기, overrides는 {역할: {...}}."""
    out = {}
    for role, extra in ROLES.items():
        mine = (overrides or {}).get(role, {})
        st = {**CAPTION, **(caption or {})}
        st.update({k: v for k, v in extra.items() if k != "name"})
        st.update(mine)
        if role == "body" and fit_video and "margin" not in mine and st.get("anchor") == "bottom":
            st["margin"] = fit_margin(fit_video, float(st.get("size", 72)))
        out[role] = st
    return out


def line_chars(style):
    """한 줄에 들어가는 글자 수(한글 기준). 실측: 나눔고딕 Bold 크기 72에서 9자를 넘으면 저절로 줄이 바뀐다.
    다른 폰트는 글자 폭 비율로 잰 값(assets/fonts/fonts.json의 chars72)을 쓴다."""
    per72 = looks.chars72(style.get("font"), style.get("fontStyle"))
    return max(3, int(per72 * 72 / float(style.get("size", 72))))


def clamp(cuts, durations):
    fixed = []
    for c in cuts:
        src = int(c.get("src", 0))
        if not 0 <= src < len(durations):
            continue
        dur = durations[src]
        t0, t1 = float(c["t0"]), float(c["t1"])
        if t1 > dur:
            length = t1 - t0
            t1 = dur
            t0 = max(0.0, dur - length)
        if t1 - t0 >= 0.2:
            fixed.append({**c, "src": src, "t0": round(t0, 2), "t1": round(t1, 2)})
    return fixed


def srt(subs):
    def ts(t):
        ms = round(max(0.0, float(t)) * 1000)
        h, ms = divmod(ms, 3_600_000)
        m, ms = divmod(ms, 60_000)
        s, ms = divmod(ms, 1000)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"

    blocks = []
    for i, s in enumerate(subs, 1):
        text = str(s["text"]).replace("[[", "").replace("]]", "").strip()
        if text and float(s["t1"]) > float(s["t0"]):
            blocks.append(f"{len(blocks) + 1}\n{ts(s['t0'])} --> {ts(s['t1'])}\n{text}\n")
    return "\n".join(blocks)


def fit_margin(video, size=72.0):
    """fit 레이아웃에서 자막이 영상 아래 흐린 배경에 들어가는 아래 여백.
    실측(크기 72): 자막 아래끝 = 1 - margin - 0.058, 두 줄 높이 약 0.13 (화면 높이 비율). 다른 크기는 비례로 줄인다."""
    info = fc.probe(video)
    k = size / 72
    bottom = 0.5 + min(1.0, W * info["height"] / info["width"] / H) / 2
    return round(max(0.03, 1 - bottom - 0.058 * k - 0.13 * k - 0.02), 3)


def build(project, videos, cuts, layout, subs=None, caption=None, proxies=None, frame_style="blur", overrides=None, lang="ko"):
    """프로젝트 파일을 새로 만든다. 완성본 길이(초)를 돌려준다."""
    project = Path(project)
    project.unlink(missing_ok=True)
    fit = layout == "fit"
    blur = fit and frame_style != "black"

    # 1) 원본 가져오기 + 시퀀스 + 컷을 차례로 올리기. 새 프로젝트에서 처음 가져온 원본은 item 1, 2, ...
    steps = [
        ("file.newProject", {"name": project.stem}),
        ("file.import", {"paths": [str(v) for v in videos]}),
        ("file.newSequence", {"name": "short", "width": W, "height": H, "fps": FPS, "video": 2, "audio": 1}),
    ]
    frame = 0
    for c in cuts:
        n = max(1, round((c["t1"] - c["t0"]) * FPS))
        base = {"item": c["src"] + 1, "frame": frame, "insert": False, "sourceIn": {"seconds": c["t0"]}, "duration": {"seconds": n / FPS}}
        if blur:
            steps.append(("timeline.place", {**base, "track": "V1", "audio": False}))
            steps.append(("timeline.place", {**base, "track": "V2", "audioTrack": "A1"}))
        else:
            steps.append(("timeline.place", {**base, "track": "V1", "audioTrack": "A1"}))
        frame += n
    res = fc.run(steps, save_as=project)
    if res[1]["items"] != list(range(1, len(videos) + 1)):
        raise RuntimeError(f"원본 가져오기 결과가 예상과 달라요: {res[1]}")

    # 2) 화면 맞추기·배경 흐리게·자막. 클립 id는 시퀀스를 읽어서 찾는다.
    seq = fc.inspect_sequence(project)
    tracks = {t["name"]: sorted(t["items"], key=lambda it: it["startFrame"]) for t in seq["video"]}
    v1 = [it["clip"] for it in tracks.get("Video 1", [])]
    v2 = [it["clip"] for it in tracks.get("Video 2", [])]
    steps = [("clip.fillFrame" if not fit or blur else "clip.fitToFrame", {"clips": v1})]
    if blur:
        steps += [("clip.fitToFrame", {"clips": v2}), ("effects.apply", {"clips": v1, "effect": "gaussian_blur"})]
        for clip in v1:
            steps.append(("effects.setParam", {"clip": clip, "effect": "gaussian_blur", "param": "blurriness", "value": BLUR}))
            steps.append(("effects.setParam", {"clip": clip, "effect": "gaussian_blur", "param": "repeat_edge", "value": True}))
    fc.run(steps, project=project, save=True)
    attach_proxies(project, proxies)
    if subs:
        set_captions(project, subs, videos[0] if fit else None, caption, overrides, lang)
    return frame / FPS


def attach_proxies(project, proxies):
    """proxies[i]: 원본 i(item i+1)의 프록시 경로 또는 None."""
    pairs = [(i + 1, str(p)) for i, p in enumerate(proxies or []) if p and Path(p).exists()]
    if pairs:
        fc.run([("media.attachProxies", {"items": [i for i, _ in pairs], "paths": [p for _, p in pairs], "force": True}), ("media.toggleProxies", {"enabled": True})], project=project, save=True)
    return len(pairs)


def duration(project):
    return fc.inspect_sequence(project)["durationFrames"] / FPS


def set_captions(project, subs, fit_video=None, caption=None, overrides=None, lang="ko"):
    """프로젝트의 자막 트랙을 subs로 바꾼다(역할마다 트랙 하나). 컷 등 나머지는 그대로 둔다(편집 화면에서 손댄 내용 유지)."""
    project = Path(project)
    old = json.loads(fc.call(["exec", "captions.list"], project=project)).get("tracks", [])
    steps = [("captions.deleteTrack", {"track": t["id"]}) for t in old]
    names = {}
    for role in ROLES:
        mine = [s for s in subs if (s.get("role") if s.get("role") in ROLES else "body") == role]
        if not mine:
            continue
        path = project.with_name(f"{project.stem}.{role}.srt")
        path.write_text(srt(mine), encoding="utf-8")
        names[ROLES[role]["name"]] = role
        steps.append(("captions.import", {"path": str(path), "name": ROLES[role]["name"], "language": lang}))
    fc.run(steps, project=project, save=True)
    styles = role_styles(fit_video, caption, overrides)
    tracks = json.loads(fc.call(["exec", "captions.list"], project=project)).get("tracks", [])
    steps = [("captions.setStyle", {"track": t["id"], **styles[names[t["name"]]]}) for t in tracks if t["name"] in names]
    if steps:
        fc.run(steps, project=project, save=True)
