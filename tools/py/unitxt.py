"""TextJapanese.pr2/.pr3 (string area + pointer tables + relocation list)."""
import struct
import prc


class Unitxt:
    def __init__(self, pr2raw, pr3raw):
        self.d, self.key2 = prc.unpack(pr2raw)
        self.r, self.key3 = prc.unpack(pr3raw)
        r = self.r
        self.cnt = struct.unpack_from('>I', r, 4)[0]
        self.root = struct.unpack_from('>I', r, 16)[0]
        pos = 0; self.ptrs = []
        for i in range(self.cnt):
            pos += struct.unpack_from('>H', r, 0x20 + i * 2)[0] * 4
            self.ptrs.append(pos)
        self.tab = min(self.ptrs)  # start of pointer tables = end of string area
        # string offsets referenced
        self.vals = [struct.unpack_from('>I', self.d, p)[0] for p in self.ptrs]
        offs = sorted({v for v in self.vals if v < self.tab})
        self.offs = offs

    def get(self, off):
        e = self.d.index(b'\0', off)
        return self.d[off:e]

    def strings(self):
        """ordered unique string offsets -> bytes"""
        return [(o, self.get(o)) for o in self.offs]

    def build(self, newmap):
        """newmap: offset -> new bytes. Returns (pr2raw, pr3raw)."""
        area = bytearray(); remap = {}
        nxt = self.offs[1:] + [self.tab]
        for o, n in zip(self.offs, nxt):
            area += b'\0' * ((o - len(area)) % 4)  # keep alignment mod 4
            remap[o] = len(area)
            if o in newmap:
                area += newmap[o] + b'\0'
            else:
                area += self.d[o:n]  # raw segment keeps embedded tables
        area += b'\0' * (-len(area) % 4)
        delta = len(area) - self.tab
        tail = bytearray(self.d[self.tab:])
        for p, v in zip(self.ptrs, self.vals):
            if v < self.tab:
                nv = remap[v]
            else:
                nv = v + delta
            struct.pack_into('>I', tail, p - self.tab, nv)
        d = bytes(area) + bytes(tail)
        r = bytearray(self.r)
        first = (self.ptrs[0] + delta) // 4
        assert first < 0x10000
        struct.pack_into('>H', r, 0x20, first)
        struct.pack_into('>I', r, 16, self.root + delta)
        return prc.pack(d, self.key2), prc.pack(bytes(r), self.key3)
