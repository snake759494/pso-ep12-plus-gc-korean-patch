"""Texture helpers: load textures from GVM/PRS containers, detect label boxes, DXT1 encode, repack."""
import struct, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import gvr, prs

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
E = os.path.join(ROOT, 'work', 'ext', 'files') + '/'


def load_container(name):
    raw = open(E + name, 'rb').read()
    if name.lower().endswith('.prs'):
        return prs.decompress(raw), True
    return raw, False


def get_tex(data, texname, palette=None):
    for n, t in gvr.gvm_entries(data):
        if n == texname:
            return t, gvr.decode(data, t, palette)
    raise KeyError(texname)


def bands(img, thr, axis='y', minsep=1):
    """rows (or cols) containing pixels where thr(px) True -> list of (a,b) inclusive-exclusive"""
    px = img.load(); w, h = img.size
    n = h if axis == 'y' else w
    m = w if axis == 'y' else h
    on = []
    for i in range(n):
        on.append(any(thr(px[j, i] if axis == 'y' else px[i, j]) for j in range(m)))
    out = []; s = None; gap = 0
    for i, v in enumerate(on + [False] * (minsep + 1)):
        if v:
            if s is None:
                s = i
            gap = 0; e = i + 1
        elif s is not None:
            gap += 1
            if gap > minsep:
                out.append((s, e)); s = None
    return out


# ---------- DXT1 ----------
def _565(c):
    r, g, b = c[:3]
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


def _un565(v):
    return (((v >> 11) & 31) * 255 // 31, ((v >> 5) & 63) * 255 // 63, (v & 31) * 255 // 31)


def dxt1_block(pix):
    """pix: 16 RGBA tuples -> 8 bytes (BE as GC)"""
    trans = any(p[3] < 128 for p in pix)
    cols = [p for p in pix if p[3] >= 128]
    if not cols:
        return struct.pack('>HHI', 0, 0, 0xFFFFFFFF)
    # principal axis via extremes of luminance + bbox
    def lum(c):
        return c[0] * 299 + c[1] * 587 + c[2] * 114
    best = None
    # candidates: min/max luminance, bbox corners
    lo = min(cols, key=lum); hi = max(cols, key=lum)
    cand = [(hi, lo)]
    mn = tuple(min(c[i] for c in cols) for i in range(3)); mx = tuple(max(c[i] for c in cols) for i in range(3))
    cand.append((mx, mn))
    for a, b in cand:
        c0 = _565(a); c1 = _565(b)
        if trans:
            if c0 > c1:
                c0, c1 = c1, c0
            if c0 == c1 and c1 < 0xFFFF:
                pass
        else:
            if c0 < c1:
                c0, c1 = c1, c0
            if c0 == c1:
                if c0 > 0:
                    c1 = c0 - 1
                else:
                    c0 = 1
        A = _un565(c0); B = _un565(c1)
        if c0 > c1:
            pal = [A, B, tuple((2 * A[i] + B[i]) // 3 for i in range(3)), tuple((A[i] + 2 * B[i]) // 3 for i in range(3))]
            nt = 4
        else:
            pal = [A, B, tuple((A[i] + B[i]) // 2 for i in range(3)), None]
            nt = 3
        bits = 0; err = 0
        for p in pix:
            if p[3] < 128:
                k = 3
            else:
                k = min(range(nt), key=lambda j: sum((p[i] - pal[j][i]) ** 2 for i in range(3)))
                err += sum((p[i] - pal[k][i]) ** 2 for i in range(3))
            bits = (bits << 2) | k
        if best is None or err < best[0]:
            best = (err, struct.pack('>HHI', c0, c1, bits))
    return best[1]


def encode_dxt1(img, orig_data=None, changed=None):
    """encode RGBA image; if orig_data given, only blocks intersecting changed mask are re-encoded"""
    w, h = img.size; px = img.load()
    out = bytearray(); k = 0
    for by in range(0, h, 8):
        for bx in range(0, w, 8):
            for sb in range(4):
                sx = bx + (sb & 1) * 4; sy = by + (sb >> 1) * 4
                if orig_data is not None and changed is not None and not changed(sx, sy):
                    out += orig_data[k:k + 8]
                else:
                    out += dxt1_block([px[sx + (i & 3), sy + (i >> 2)] for i in range(16)])
                k += 8
    return bytes(out)


def encode_like(t, data, img, palette=None, changed=None):
    """re-encode image to texture t's format; returns raw pixel bytes"""
    fmt = t['fmt']
    if fmt == 5:
        return gvr.encode_5a3(img)
    if fmt == 14:
        n = t['w'] * t['h'] // 2
        return encode_dxt1(img, data[t['data']:t['data'] + n], changed)
    if fmt == 8:
        px = img.load(); w, h = img.size
        idx = []
        cache = {}
        for y in range(h):
            for x in range(w):
                p = px[x, y]
                if p not in cache:
                    def dist(c):
                        if p[3] < 8 and c[3] < 8:
                            return 0
                        return sum((p[i] - c[i]) ** 2 * (p[3] + c[3]) // 255 for i in range(3)) + (p[3] - c[3]) ** 2 * 3
                    cache[p] = min(range(len(palette)), key=lambda i: dist(palette[i]))
                idx.append(cache[p])
        return gvr.encode_index(idx, w, h, 8)
    raise NotImplementedError(fmt)


def replace_pixels(data, t, raw):
    d = bytearray(data)
    p = t['data']
    if t.get('intpal'):
        p += (16 if t['fmt'] == 8 else 256) * 2
    d[p:p + len(raw)] = raw
    return bytes(d)


def pack_container(name, data):
    if name.lower().endswith('.prs'):
        return prs.compress(data)
    return data


def word_boxes(img, thr, gap=4, minsep=1):
    """detect (x0,y0,x1,y1) boxes of text words"""
    out = []
    for y0, y1 in bands(img, thr, 'y', minsep):
        sub = img.crop((0, y0, img.size[0], y1))
        for x0, x1 in bands(sub, thr, 'x', gap):
            out.append((x0, y0, x1, y1))
    return out
