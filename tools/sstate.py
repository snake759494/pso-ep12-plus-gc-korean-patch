"""Decode Dolphin savestate (LZ4 block-compressed) -> raw state bytes; find MEM1 by locating game ID."""
import sys, struct


def lz4_block(src, start, maxout):
    out = bytearray(); i = start; n = len(src)
    while i < n and len(out) < maxout:
        tok = src[i]; i += 1
        L = tok >> 4
        if L == 15:
            while True:
                b = src[i]; i += 1; L += b
                if b != 255: break
        out += src[i:i + L]; i += L
        if i >= n: break
        off = src[i] | (src[i + 1] << 8); i += 2
        M = tok & 15
        if M == 15:
            while True:
                b = src[i]; i += 1; M += b
                if b != 255: break
        M += 4
        if off == 0 or off > len(out): raise ValueError('bad offset at %x' % i)
        p = len(out) - off
        for k in range(M): out.append(out[p + k])
    return bytes(out), i


def mem1(path):
    d = open(path, 'rb').read()
    for st in range(0x20, 0x100):
        try:
            out, _ = lz4_block(d, st, 40 << 20)
        except Exception:
            continue
        k = out.find(b'GENJ13')
        if len(out) > (24 << 20) and k >= 0:
            return out[k:k + (24 << 20)]
    raise SystemExit('no mem1')


if __name__ == '__main__':
    m = mem1(sys.argv[1]); print(len(m), m[:8])
