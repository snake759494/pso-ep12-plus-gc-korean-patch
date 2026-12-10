"""Hangul <-> SJIS kanji-slot mapping and S18all04.fon patching."""
import os, json
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
FONT = os.path.join(ROOT, 'NanumSquareNeo-cBd.ttf')
KANJI_BASE = 797  # glyph index of JIS ku16 cell1


def ks_hangul():
    out = []
    for hi in range(0xB0, 0xC9):
        for lo in range(0xA1, 0xFF):
            try:
                out.append(bytes([hi, lo]).decode('euc_kr'))
            except UnicodeDecodeError:
                pass
    return out


def slot_sjis(i):
    """i-th slot -> (sjis bytes, glyph index). Slots run from ku16 cell1."""
    ku = 16 + i // 94
    ce = 1 + i % 94
    j1, j2 = ku + 0x20, ce + 0x20
    # JIS -> SJIS
    s1 = (j1 + 1) // 2 + (0x70 if j1 <= 0x5E else 0xB0)
    if j1 % 2:
        s2 = j2 + (0x1F if j2 <= 0x5F else 0x20)
    else:
        s2 = j2 + 0x7E
    return bytes([s1, s2]), KANJI_BASE + (ku - 16) * 94 + ce - 1


_MAP = None


def charmap(extra=''):
    """Ordered Hangul list: KS X 1001 2350 + extra syllables (sorted)."""
    ks = ks_hangul()
    s = set(ks)
    ex = sorted({c for c in extra if '가' <= c <= '힣' and c not in s})
    return ks + ex


def load_map():
    global _MAP
    if _MAP is None:
        p = os.path.join(ROOT, 'work', 'charmap.json')
        chars = json.load(open(p, encoding='utf8'))
        _MAP = {c: slot_sjis(i)[0] for i, c in enumerate(chars)}
    return _MAP


# characters that have no cp932 encoding -> substitutes
SUBST = {'·': '・', '～': '～', '~': '～', '‘': "'", '’': "'", '“': '"', '”': '"', '…': '…', '−': '－', '—': '―'}


def encode(text):
    m = load_map()
    out = bytearray()
    for ch in text:
        if ch in m:
            out += m[ch]; continue
        if '가' <= ch <= '힣':
            raise KeyError('unmapped hangul ' + ch)
        ch = SUBST.get(ch, ch)
        out += ch.encode('cp932')
    return bytes(out)


def render_glyph(ch, font, size=18, ss=4, dy=0):
    big = Image.new('L', (size * ss, size * ss), 0)
    dr = ImageDraw.Draw(big)
    bb = dr.textbbox((0, 0), ch, font=font)
    w = bb[2] - bb[0]; h = bb[3] - bb[1]
    x = (size * ss - w) // 2 - bb[0]
    y = (size * ss - h) // 2 - bb[1] + dy * ss
    dr.text((x, y), ch, font=font, fill=255)
    sm = big.resize((size, size), Image.LANCZOS)
    return sm


def quant(v):
    # 0..255 -> 0..3 with slight boldening
    if v < 40: return 0
    if v < 110: return 1
    if v < 180: return 2
    return 3


def pack_glyph(img):
    b = bytearray()
    for y in range(18):
        v = 0
        for x in range(18):
            v = (v << 2) | quant(img.getpixel((x, y)))
        v <<= 4  # 36 bits -> 40
        b += v.to_bytes(5, 'big')
    return bytes(b)


def patch_font(src, chars, fontpath=FONT, px=17):
    d = bytearray(src)
    font = ImageFont.truetype(fontpath, px * 4)
    for i, ch in enumerate(chars):
        _, gi = slot_sjis(i)
        g = render_glyph(ch, font)
        d[gi * 90:(gi + 1) * 90] = pack_glyph(g)
    return bytes(d)
