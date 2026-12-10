"""PSO REL data file (BE): footer at size-0x20 = [reloc_off, count, 1, 0, root_off, ...].
Relocation entries: u16 word steps. Strings repointed to a new area appended before reloc table."""
import struct
import qscript


class Rel:
    def __init__(self, data):
        self.d = data
        ft = len(data) - 0x20
        self.footer = data[ft:]
        self.ro, self.cnt, _, _, self.root = struct.unpack_from('>5I', data, ft)
        pos = 0; self.ptrs = []
        for i in range(self.cnt):
            pos += struct.unpack_from('>H', data, self.ro + i * 2)[0] * 4
            self.ptrs.append(pos)
        self.vals = [struct.unpack_from('>I', data, p)[0] for p in self.ptrs]
        self.strs = []  # unique string offsets
        seen = set()
        for v in self.vals:
            if v in seen or v >= self.ro:
                continue
            e = data.find(b'\x00', v)
            if e < 0:
                continue
            t = data[v:e]
            if t and qscript.good(t, 1):
                seen.add(v); self.strs.append(v)
        self.strs.sort()

    def get(self, o):
        return self.d[o:self.d.index(b'\x00', o)]

    def build(self, newmap):
        d = bytearray(self.d[:self.ro])
        d += b'\x00' * (-len(d) % 4)
        remap = {}
        for o in self.strs:
            if o in newmap and newmap[o] != self.get(o):
                b = newmap[o]
                old = self.get(o)
                if len(b) <= len(old):
                    d[o:o + len(old)] = b + b'\x00' * (len(old) - len(b))
                else:
                    remap[o] = len(d)
                    d += b + b'\x00'
                    d += b'\x00' * (-len(d) % 4)
        for p, v in zip(self.ptrs, self.vals):
            if v in remap:
                struct.pack_into('>I', d, p, remap[v])
        d += b'\x00' * (-len(d) % 0x10)
        nro = len(d)
        d += self.d[self.ro:self.ro + self.cnt * 2]
        d += b'\x00' * (-len(d) % 0x20)
        f = bytearray(self.footer)
        struct.pack_into('>I', f, 0, nro)
        return bytes(d + f)
