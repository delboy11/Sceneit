"""자막 폰트에 단색 이모지를 합친 사본을 만든다.

FilmCraft 자막 트랙은 폰트 하나만 쓰고, 그 폰트에 없는 이모지는 그리지 않는다. 컬러 이모지 폰트(COLR)도 그리지 못한다.
그래서 Noto Emoji(단색 윤곽선, OFL)의 이모지를 자막 폰트마다 넣은 사본을 work/.filmcraft/fonts 에 만든다.
원본 폰트는 건드리지 않고, 사본은 저장소에 올리지 않는다(work/ 는 .gitignore).

  python scripts/make_emoji_fonts.py          # 없는 것만 만든다
  python scripts/make_emoji_fonts.py --force  # 전부 다시
한 코드포인트짜리 이모지만 들어간다(피부색·ZWJ 조합은 안 됨).
"""
import sys
from pathlib import Path

from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "sceneit_fc" / "assets" / "fonts"
EMOJI = ROOT / "sceneit_fc" / "assets" / "emoji" / "NotoEmoji-wght.ttf"
OUT = ROOT / "work" / ".filmcraft" / "fonts"
RANGES = [(0x1F300, 0x1FAFF), (0x2600, 0x27BF), (0x2B00, 0x2BFF), (0x1F000, 0x1F2FF), (0x2190, 0x21FF), (0x2300, 0x23FF)]
SIZE = 1.0  # 이모지 크기(글자 em 대비)
SUFFIX = " Emoji"  # 사본의 패밀리 이름 뒤에 붙는다 (sceneit_fc/fc.py EMOJI_SUFFIX와 같아야 한다)


def is_emoji(cp):
    return any(a <= cp <= b for a, b in RANGES)


def otf_to_ttf(font):
    """CFF(OTF) 윤곽선을 TrueType 윤곽선으로 바꾼다. glyf 폰트에만 이모지를 넣을 수 있어서."""
    order = font.getGlyphOrder()
    gs = font.getGlyphSet()
    glyf = newTable("glyf")
    glyf.glyphs, glyf.glyphOrder = {}, order
    for name in order:
        pen = TTGlyphPen(None)
        gs[name].draw(Cu2QuPen(pen, 1.0, reverse_direction=True))
        glyf[name] = pen.glyph()
    font["glyf"] = glyf
    font["loca"] = newTable("loca")
    del font["CFF "]
    if "VORG" in font:
        del font["VORG"]
    maxp = font["maxp"]
    maxp.tableVersion = 0x00010000
    for k in ("maxZones", "maxTwilightPoints", "maxStorage", "maxFunctionDefs", "maxInstructionDefs", "maxStackElements", "maxSizeOfInstructions", "maxComponentElements", "maxComponentDepth"):
        setattr(maxp, k, 1 if k == "maxZones" else 0)
    font["post"].formatType = 2.0
    font["post"].extraNames, font["post"].mapping, font["post"].glyphOrder = [], {}, order
    font.sfntVersion = "\x00\x01\x00\x00"
    for name in order:
        g = glyf[name]
        g.recalcBounds(glyf)
        font["hmtx"][name] = (font["hmtx"][name][0], g.xMin if g.numberOfContours else 0)
    return font


def merge(src, emoji, out):
    font = TTFont(src)
    if "glyf" not in font:
        otf_to_ttf(font)
    scale = font["head"].unitsPerEm / emoji["head"].unitsPerEm * SIZE
    egs, ecmap = emoji.getGlyphSet(), emoji.getBestCmap()
    have = font.getBestCmap()
    order = font.getGlyphOrder()
    glyf, hmtx = font["glyf"], font["hmtx"]
    added = {}
    for cp, gname in sorted(ecmap.items()):
        if not is_emoji(cp) or cp in have:
            continue
        rec = DecomposingRecordingPen(egs)
        egs[gname].draw(rec)
        pen = TTGlyphPen(None)
        rec.replay(TransformPen(pen, (scale, 0, 0, scale, 0, 0)))
        g = pen.glyph()
        name = f"emoji{cp:04X}"
        glyf[name] = g
        if name not in order:  # glyf 표가 같은 목록을 쓰는 폰트는 위에서 이미 들어갔다
            order.append(name)
        g.recalcBounds(glyf)
        hmtx[name] = (round(emoji["hmtx"][gname][0] * scale), g.xMin if g.numberOfContours else 0)
        if "vmtx" in font:
            font["vmtx"][name] = (font["head"].unitsPerEm, 0)
        added[cp] = name
    if 0xFE0F not in have:  # 이모지 뒤에 붙는 변형 선택자: 폭 없는 빈 글리프
        glyf["emojiVS16"] = TTGlyphPen(None).glyph()
        if "emojiVS16" not in order:
            order.append("emojiVS16")
        hmtx["emojiVS16"] = (0, 0)
        if "vmtx" in font:
            font["vmtx"]["emojiVS16"] = (0, 0)
        added[0xFE0F] = "emojiVS16"
    font.setGlyphOrder(order)
    glyf.glyphOrder = list(order)
    cmap = font["cmap"]
    full = [t for t in cmap.tables if t.format == 12]
    if not full:  # U+1F000 이상은 format 12 표가 있어야 한다
        base = dict(have)
        for pid, eid in ((3, 10), (0, 4)):
            t = CmapSubtable.newSubtable(12)
            t.platformID, t.platEncID, t.language, t.cmap = pid, eid, 0, dict(base)
            cmap.tables.append(t)
            full.append(t)
    for t in cmap.tables:
        if t.format == 12:
            t.cmap.update(added)
        elif t.format == 4 and t.isUnicode():
            t.cmap.update({cp: n for cp, n in added.items() if cp <= 0xFFFF})
    # 시스템에 같은 이름의 폰트가 있으면(macOS의 NanumGothic) 그쪽이 먼저 잡혀 이모지가 안 나온다. 이름에 " Emoji"를 붙여 구분한다.
    name = font["name"]
    for rec in list(name.names):
        if rec.nameID in (1, 16):
            name.setName(rec.toUnicode() + SUFFIX, rec.nameID, rec.platformID, rec.platEncID, rec.langID)
        elif rec.nameID == 4:
            name.setName(rec.toUnicode() + SUFFIX, 4, rec.platformID, rec.platEncID, rec.langID)
        elif rec.nameID == 6:
            name.setName(rec.toUnicode() + SUFFIX.replace(" ", ""), 6, rec.platformID, rec.platEncID, rec.langID)
    out.parent.mkdir(parents=True, exist_ok=True)
    font.save(out)
    return len(added)


def main():
    force = "--force" in sys.argv
    if not EMOJI.exists():
        raise SystemExit(f"이모지 폰트가 없어요: {EMOJI}")
    emoji = None
    for src in sorted(FONTS.glob("*.[ot]tf")):
        out = OUT / (src.stem + ".ttf")
        if out.exists() and not force and out.stat().st_mtime >= max(src.stat().st_mtime, EMOJI.stat().st_mtime):
            continue
        if emoji is None:
            emoji = instancer.instantiateVariableFont(TTFont(EMOJI), {"wght": 700})
        n = merge(src, emoji, out)
        print(f"{src.name} → {out.name}: 이모지 {n}개")


if __name__ == "__main__":
    main()
