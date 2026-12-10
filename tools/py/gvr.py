"""GVM/GVR (Sega GameCube texture) read/write for common formats."""
import struct
from PIL import Image

BLK = {0: (8, 8, 4), 1: (8, 4, 8), 2: (8, 4, 8), 3: (4, 4, 16), 4: (4, 4, 16), 5: (4, 4, 16), 6: (4, 4, 32),
       8: (8, 8, 4), 9: (8, 4, 8), 14: (8, 8, 4)}


def c565(v):
    return ((v >> 11) & 31) * 255 // 31, ((v >> 5) & 63) * 255 // 63, (v & 31) * 255 // 31, 255


def c5a3(v):
    if v & 0x8000:
        return ((v >> 10) & 31) * 255 // 31, ((v >> 5) & 31) * 255 // 31, (v & 31) * 255 // 31, 255
    return ((v >> 8) & 15) * 17, ((v >> 4) & 15) * 17, (v & 15) * 17, ((v >> 12) & 7) * 255 // 7


def cia8(v):
    i = v & 0xFF
    return i, i, i, v >> 8


def pal_conv(pf):
    return {0: cia8, 1: c565, 2: c5a3}[pf]


def iter_blocks(w, h, bw, bh):
    for by in range(0, h, bh):
        for bx in range(0, w, bw):
            for y in range(bh):
                for x in range(bw):
                    yield bx + x, by + y


def gvr_parse(d, off=0):
    """returns dict(fmt, pf, flags, w, h, data_off, size, hdr) for GVRT at off (may be preceded by GBIX)"""
    assert d[off:off + 4] == b'GVRT', d[off:off + 4]
    size = struct.unpack_from('<I', d, off + 4)[0]
    pfl = d[off + 0xA]; fmt = d[off + 0xB]
    w, h = struct.unpack_from('>HH', d, off + 0xC)
    t = dict(fmt=fmt, pf=pfl >> 4, flags=pfl & 15, w=w, h=h, data=off + 0x10, size=size, off=off)
    pix = w * h * BLK[fmt][2] // 8 if fmt in BLK else 0
    t['intpal'] = fmt in (8, 9) and size - 8 >= pix + (32 if fmt == 8 else 512)
    return t


def decode(d, t, palette=None):
    fmt, w, h = t['fmt'], t['w'], t['h']
    p = t['data']
    im = Image.new('RGBA', (w, h))
    px = im.load()
    bw, bh, bpp = BLK[fmt]
    if fmt in (8, 9) and palette is None:
        # internal palette?
        if t['intpal']:
            n = 16 if fmt == 8 else 256
            conv = pal_conv(t['pf'])
            palette = [conv(struct.unpack_from('>H', d, p + i * 2)[0]) for i in range(n)]
            p += n * 2
        else:
            n = 16 if fmt == 8 else 256
            palette = [(i * 255 // (n - 1),) * 3 + (255,) for i in range(n)]
    if fmt == 14:
        # DXT1: 8x8 blocks of 4 4x4 sub-blocks
        for by in range(0, h, 8):
            for bx in range(0, w, 8):
                for sb in range(4):
                    sx = bx + (sb & 1) * 4; sy = by + (sb >> 1) * 4
                    c0, c1, bits = struct.unpack_from('>HHI', d, p); p += 8
                    a = c565(c0); b = c565(c1)
                    if c0 > c1:
                        cs = [a, b, tuple((2 * a[i] + b[i]) // 3 for i in range(3)) + (255,), tuple((a[i] + 2 * b[i]) // 3 for i in range(3)) + (255,)]
                    else:
                        cs = [a, b, tuple((a[i] + b[i]) // 2 for i in range(3)) + (255,), (0, 0, 0, 0)]
                    for i in range(16):
                        v = (bits >> (30 - 2 * i)) & 3
                        x, y = sx + (i & 3), sy + (i >> 2)
                        if x < w and y < h:
                            px[x, y] = cs[v]
        return im
    if fmt == 6:
        for by in range(0, h, 4):
            for bx in range(0, w, 4):
                ar = d[p:p + 32]; gb = d[p + 32:p + 64]; p += 64
                for i in range(16):
                    x, y = bx + (i & 3), by + (i >> 2)
                    if x < w and y < h:
                        px[x, y] = (ar[i * 2 + 1], gb[i * 2], gb[i * 2 + 1], ar[i * 2])
        return im
    vals = []
    nbytes = (((w + bw - 1) // bw) * bw) * (((h + bh - 1) // bh) * bh) * bpp // 8
    raw = d[p:p + nbytes]
    if bpp == 4:
        for b in raw:
            vals += [b >> 4, b & 15]
    elif bpp == 8:
        vals = list(raw)
    else:
        vals = list(struct.unpack('>%dH' % (len(raw) // 2), raw))
    pw = ((w + bw - 1) // bw) * bw; ph = ((h + bh - 1) // bh) * bh
    for (x, y), v in zip(iter_blocks(pw, ph, bw, bh), vals):
        if x >= w or y >= h:
            continue
        if fmt == 0:
            px[x, y] = (v * 17,) * 3 + (255,)
        elif fmt == 1:
            px[x, y] = (v,) * 3 + (255,)
        elif fmt == 2:
            px[x, y] = ((v & 15) * 17,) * 3 + ((v >> 4) * 17,)
        elif fmt == 3:
            px[x, y] = cia8(v)
        elif fmt == 4:
            px[x, y] = c565(v)
        elif fmt == 5:
            px[x, y] = c5a3(v)
        elif fmt in (8, 9):
            px[x, y] = palette[v]
    return im


def index_data(d, t):
    """raw palette indices (fmt 8/9) as list in linear order"""
    fmt, w, h = t['fmt'], t['w'], t['h']
    bw, bh, bpp = BLK[fmt]
    p = t['data']
    if t['intpal']:
        p += (16 if fmt == 8 else 256) * 2
    nbytes = w * h * bpp // 8
    raw = d[p:p + nbytes]
    vals = []
    if bpp == 4:
        for b in raw:
            vals += [b >> 4, b & 15]
    else:
        vals = list(raw)
    out = [0] * (w * h)
    for (x, y), v in zip(iter_blocks(w, h, bw, bh), vals):
        out[y * w + x] = v
    return out, p


def encode_index(idx, w, h, fmt):
    bw, bh, bpp = BLK[fmt]
    vals = [idx[y * w + x] for x, y in iter_blocks(w, h, bw, bh)]
    if bpp == 4:
        return bytes((vals[i] << 4) | vals[i + 1] for i in range(0, len(vals), 2))
    return bytes(vals)


def encode_5a3(img):
    w, h = img.size; px = img.load(); out = []
    for x, y in iter_blocks(w, h, 4, 4):
        r, g, b, a = px[x, y]
        if a >= 0xE0:
            v = 0x8000 | ((r >> 3) << 10) | ((g >> 3) << 5) | (b >> 3)
        else:
            v = ((a >> 5) << 12) | ((r >> 4) << 8) | ((g >> 4) << 4) | (b >> 4)
        out.append(v)
    return struct.pack('>%dH' % len(out), *out)


def encode_ia8(img):
    w, h = img.size; px = img.load(); out = []
    for x, y in iter_blocks(w, h, 4, 4):
        r, g, b, a = px[x, y]
        out.append((a << 8) | ((r + g + b) // 3))
    return struct.pack('>%dH' % len(out), *out)


def encode_argb(img):
    w, h = img.size; px = img.load(); out = bytearray()
    for by in range(0, h, 4):
        for bx in range(0, w, 4):
            ar = bytearray(); gb = bytearray()
            for i in range(16):
                r, g, b, a = px[bx + (i & 3), by + (i >> 2)]
                ar += bytes([a, r]); gb += bytes([g, b])
            out += ar + gb
    return bytes(out)


def gvm_entries(d):
    """GVMH: returns list of (name, gvr offset)"""
    assert d[:4] == b'GVMH'
    hs = struct.unpack_from('<I', d, 4)[0]
    flags, n = struct.unpack_from('>HH', d, 8)
    names = []
    p = 12
    for i in range(n):
        p += 2
        name = ''
        if flags & 8:
            name = d[p:p + 28].split(b'\0')[0].decode('latin1'); p += 28
        p += (2 if flags & 4 else 0) + (2 if flags & 2 else 0) + (4 if flags & 1 else 0)
        names.append(name)
    out = []
    q = hs + 8
    for name in names:
        # optional GBIX/GCIX
        if d[q:q + 4] in (b'GBIX', b'GCIX'):
            q += 8 + struct.unpack_from('<I', d, q + 4)[0]
        t = gvr_parse(d, q)
        out.append((name, t))
        q = q + 8 + t['size']
    return out


def load_gvp(d):
    assert d[:4] == b'GVPL'
    n = struct.unpack_from('>H', d, 0xE)[0]
    return [c5a3(struct.unpack_from('>H', d, 0x10 + i * 2)[0]) for i in range(n)]
