# 자막 스타일 묶음(look): 역할(제목·본문·반응·라벨)마다 쓸 폰트.
# 후보 묶음은 사람이 assets/looks.json에 정하고, 영상마다 어떤 묶음을 쓸지는 Claude가 컷을 고를 때 같이 고른다.
# look 없음(None) = 기본(나눔고딕 Bold).
import json
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "assets"
FONTS = ASSETS / "fonts"
BASE_FONT = "NanumGothic-Bold.ttf"  # 기본 폰트. 어떤 묶음이든 웹 편집 화면에 같이 넣는다


def load():
    return json.loads((ASSETS / "looks.json").read_text(encoding="utf-8"))


def names():
    return list(load())


def label(look):
    return (load().get(look) or {}).get("label", "기본") if look else "기본"


def fonts():
    """폰트 파일 이름 → {family, style, license, chars72}. family·style은 FilmCraft fonts.list에 나오는 이름 그대로."""
    return json.loads((FONTS / "fonts.json").read_text(encoding="utf-8"))


def overrides(look):
    """look의 역할별 폰트 → {역할: {"font", "fontStyle"}}."""
    roles = (load().get(look) or {}).get("roles", {}) if look else {}
    return {role: dict(v) for role, v in roles.items()}


def merge(look, captions=None):
    """look 폰트 위에 프리셋의 역할별 모양(captions)을 덮는다. 프리셋은 크기·자리를, look은 폰트를 정한다."""
    out = overrides(look)
    for role, v in (captions or {}).items():
        out[role] = {**out.get(role, {}), **v}
    return out


def chars72(family, style=None):
    """크기 72에서 한 줄에 들어가는 한글 글자 수(나눔고딕 Bold 실측 9자에 글자 폭 비율을 곱한 값)."""
    for f in fonts().values():
        if f["family"] == family and (style is None or f["style"] == style):
            return f["chars72"]
    return 9


def latin(family, style=None):
    """영어 대문자가 한글보다 한 줄에 몇 배 더 들어가는지. 폰트 글자 폭 비율에 실제 렌더 실측(나눔고딕 크기 60에서 대문자 13자)을 맞춘 값. 소문자는 1.25배쯤 더 들어간다."""
    for f in fonts().values():
        if f["family"] == family and (style is None or f["style"] == style):
            return f.get("latin", 1.4)
    return 1.4


def files_for(look):
    """웹 편집 화면에 넣을 폰트 파일: 기본 폰트 + look이 쓰는 폰트."""
    want = {(v["font"], v.get("fontStyle")) for v in overrides(look).values()}
    return [FONTS / name for name, f in fonts().items() if name == BASE_FONT or f.get("always") or (f["family"], f["style"]) in want]


def prompt_rule():
    """컷 단계 프롬프트에 붙이는 '자막 스타일 고르기' 지시."""
    lines = ["4. 영상 분위기에 맞는 자막 스타일을 하나 고른다. 영상 전체에 하나만 쓴다."]
    for name, lk in load().items():
        lines.append(f"   - {name}({lk['label']}): {lk['when']}")
    lines.append('   출력 JSON에 "look": "' + "|".join(names()) + '" 중 하나와 "look_why": "고른 이유 한 문장"을 넣는다.')
    return "\n".join(lines)
