"""GameCube ISO in-place patcher: replace files, relocating into free gaps when they grow."""
import struct, shutil, os


class ISO:
    def __init__(self, path):
        self.path = path
        self.f = open(path, 'r+b')
        self.f.seek(0x424)
        self.fo, self.fs = struct.unpack('>II', self.f.read(8))
        self.f.seek(self.fo)
        self.fst = bytearray(self.f.read(self.fs))
        n = struct.unpack_from('>I', self.fst, 8)[0]
        self.n = n
        strt = n * 12
        self.entries = {}

        def name(i):
            o = struct.unpack_from('>I', self.fst, i * 12)[0] & 0xffffff
            e = self.fst.index(b'\0', strt + o)
            return self.fst[strt + o:e].decode('latin1')

        def walk(i, end, pre):
            while i < end:
                if self.fst[i * 12] == 1:
                    nx = struct.unpack_from('>I', self.fst, i * 12 + 8)[0]
                    walk(i + 1, nx, pre + name(i) + '/'); i = nx
                else:
                    self.entries[pre + name(i)] = i; i += 1
        walk(1, n, '')
        self.f.seek(0, 2)
        self.disc_end = self.f.tell()

    def info(self, p):
        i = self.entries[p]
        return struct.unpack_from('>II', self.fst, i * 12 + 4)

    def used(self):
        r = [(0, 0x2440 + 0x200000)]  # header, apploader, dol region (conservative) - refined below
        r = []
        self.f.seek(0x420); dol_off = struct.unpack('>I', self.f.read(4))[0]
        r.append((0, max(self.fo + self.fs, dol_off + 0x300000 if dol_off > self.fo else 0)))
        for p, i in self.entries.items():
            o, s = struct.unpack_from('>II', self.fst, i * 12 + 4)
            r.append((o, o + s))
        r.sort()
        return r

    def gaps(self):
        r = self.used(); g = []; cur = 0
        for a, b in r:
            if a > cur:
                g.append((cur, a))
            cur = max(cur, b)
        if cur < self.disc_end:
            g.append((cur, self.disc_end))
        return g

    def replace(self, p, data):
        i = self.entries[p]
        o, s = struct.unpack_from('>II', self.fst, i * 12 + 4)
        # space available in place
        nxt = min([a for a, b in self.used() if a > o] + [self.disc_end])
        if len(data) <= nxt - o:
            no = o
        else:
            no = None
            for a, b in self.gaps():
                a2 = (a + 0x7FFF) & ~0x7FFF
                if b - a2 >= len(data):
                    no = a2; break
            assert no is not None, 'no space for ' + p
        self.f.seek(no); self.f.write(data)
        struct.pack_into('>II', self.fst, i * 12 + 4, no, len(data))

    def close(self):
        self.f.seek(self.fo); self.f.write(self.fst)
        self.f.close()
