"""PSO PRC container: [u32 BE size][u32 BE key] + PSOv2-encrypted PRS stream."""
import struct
import prs

M = 0xFFFFFFFF


class V2:
    def __init__(self, seed, nupd=5, off=1):
        s = [0] * 57
        esi = 1; ebx = seed; edi = 0x15
        s[56] = ebx; s[55] = ebx
        while edi <= 0x46E:
            edx = edi % 55
            ebx = (ebx - esi) & M
            edi += 0x15
            s[edx] = esi
            esi = ebx
            ebx = s[edx]
        self.s = s
        for _ in range(nupd):
            self.upd()
        self.off = off

    def upd(self):
        s = self.s
        for x in range(1, 0x19):
            s[x] = (s[x] - s[x + 0x1F]) & M
        for x in range(0x19, 0x38):
            s[x] = (s[x] - s[x - 0x18]) & M

    def next(self):
        if self.off == 56:
            self.upd(); self.off = 1
        v = self.s[self.off]; self.off += 1
        return v


def crypt(data, key, endian='>', **kw):
    c = V2(key, **kw)
    L = len(data)
    data = bytes(data) + bytes(-L % 4)
    n = len(data)
    out = bytearray(data)
    for i in range(0, n, 4):
        v = struct.unpack_from(endian + 'I', data, i)[0] ^ c.next()
        struct.pack_into(endian + 'I', out, i, v)
    return bytes(out[:L])


def unpack(raw):
    size, key = struct.unpack_from('>II', raw)
    body = raw[8:]
    d = crypt(body, key)
    u = prs.decompress(d)
    assert len(u) == size, (len(u), size)
    return u, key


def pack(data, key):
    c = prs.compress(data)
    c += b'\0' * (-len(c) % 4)
    return struct.pack('>II', len(data), key) + crypt(c, key)
