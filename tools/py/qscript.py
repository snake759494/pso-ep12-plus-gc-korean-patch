"""PSO GC quest/map script (.bin, LE header) string extraction and rebuild.
Header: code_off, ftab_off, size, -1, 4 bytes, name[0x20]@0x14, short[0x80]@0x34, long[0x120]@0xB4.
Strings in code: opcode 0x4E (arg_pushs) followed by NUL-terminated text,
plus strings referenced directly by labels (data blocks).
v2-format scripts (inline args) are patched in place (NUL = nop padding).
"""
import struct, re

HDR_FIELDS = [(0x14, 0x20), (0x34, 0x80), (0xB4, 0x120)]
SJ = re.compile(rb'[\x81-\x9f\xe0-\xef][\x40-\x7e\x80-\xfc]')
NUL = b'\x00'


def valid_text(b):
    i = 0
    while i < len(b):
        c = b[i]
        if c in (0x0a, 0x09) or 0x20 <= c < 0x7f or 0xa1 <= c <= 0xdf:
            i += 1
        elif 0x81 <= c <= 0x9f or 0xe0 <= c <= 0xef:
            if i + 1 >= len(b) or not (0x40 <= b[i + 1] <= 0xfc and b[i + 1] != 0x7f):
                return False
            i += 2
        else:
            return False
    return True


def good(t, ndb):
    if not valid_text(t):
        return False
    if any(0xA1 <= c <= 0xDF for c in SJ.sub(b'', t)):
        return False
    try:
        u = t.decode('cp932')
    except UnicodeDecodeError:
        return False
    if any(0xE000 <= ord(ch) <= 0xF8FF for ch in u):
        return False
    return len(SJ.findall(t)) >= ndb


class Script:
    def __init__(self, data, v2=False):
        self.d = data
        self.v2 = v2
        self.co, self.ft, self.size, _ = struct.unpack_from('<4I', data)
        assert self.size == len(data), (self.size, len(data))
        self.ftab = [struct.unpack_from('<I', data, self.ft + k)[0] for k in range(0, self.size - self.ft, 4)]
        cands = []
        if v2:
            for m in re.finditer(rb'(?:[\x81-\x9f\xe0-\xef][\x40-\x7e\x80-\xfc]|[\x0a\x20-\x7e])+\x00', data[self.co:self.ft]):
                a = self.co + m.start(); e = self.co + m.end() - 1
                t = data[a:e]
                # skip leading opcode char if it is ASCII (Z, [ etc.)
                while t and t[0] < 0x80 and t[0] != 0x3c:
                    a += 1; t = t[1:]
                if good(t, 2):
                    cands.append((a, e))
            self.strs = cands
            return
        # 1) strings referenced directly by labels (data blocks)
        for v in self.ftab:
            if v == 0xFFFFFFFF:
                continue
            a = self.co + v
            if a >= self.ft or data[a - 1] != 0:
                continue
            e = data.find(NUL, a)
            t = data[a:e]
            if good(t, 2):
                cands.append((a, e))
        lab = sorted(set(cands))
        # 2) arg_pushs strings
        code = data[self.co:self.ft]
        for m in re.finditer(rb'\x4e', code):
            s = self.co + m.start() + 1
            if any(x <= s <= y for x, y in lab):
                continue
            e = data.find(NUL, s)
            t = data[s:e]
            if len(t) >= 2 and good(t, 1):
                cands.append((s, e))
        cands.sort()
        last = -1
        self.strs = []
        for s, e in cands:
            if s > last:
                self.strs.append((s, e)); last = e

    def header_texts(self):
        out = []
        for o, n in HDR_FIELDS:
            b = self.d[o:o + n]
            b = b[:b.index(NUL)] if NUL in b else b
            out.append(b)
        return out

    def texts(self):
        return [self.d[s:e] for s, e in self.strs]

    def build(self, hdr_new, new):
        """hdr_new: list of 3 bytes|None; new: list (same len as strs) of bytes|None"""
        d = self.d
        out = bytearray(d[:self.co])
        for (o, n), b in zip(HDR_FIELDS, hdr_new):
            if b is not None:
                assert len(b) < n, ('header field too long', len(b), n, b.decode('cp932', 'replace'))
                out[o:o + n] = b + NUL * (n - len(b))
        if self.v2:
            out += d[self.co:]
            for (s, e), b in zip(self.strs, new):
                if b is None:
                    continue
                assert len(b) <= e - s, ('v2 string too long', len(b), e - s)
                out[s:e] = b + NUL * (e - s - len(b))
            return bytes(out)
        pos = self.co
        omap = []
        code = bytearray()
        delta = 0
        for (s, e), b in zip(self.strs, new):
            code += d[pos:s]
            if b is None:
                b = d[s:e]
            else:
                # keep 4-byte alignment of everything after: pad with NUL (nop)
                b = b + NUL * ((-(len(b) - (e - s))) % 4)
            code += b
            delta += len(b) - (e - s)
            omap.append(delta)
            pos = e
        code += d[pos:self.ft]
        assert delta % 4 == 0

        def mp(x):
            ax = x + self.co
            dl = 0
            for (s, e), dd in zip(self.strs, omap):
                if ax > s:
                    assert ax > e, 'label inside string'
                    dl = dd
                else:
                    break
            return x + dl
        out += code
        nft = len(out)
        for v in self.ftab:
            out += struct.pack('<I', v if v == 0xFFFFFFFF else mp(v))
        struct.pack_into('<4I', out, 0, self.co, nft, len(out), struct.unpack_from('<I', d, 12)[0])
        return bytes(out)
