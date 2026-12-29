"""Sega PRS compression (decompress + greedy compress)."""


def decompress(src, start=0, limit=None):
    out = bytearray()
    i = start
    st = [0, 0]  # cmd, bits left

    def bit():
        nonlocal i
        if st[1] == 0:
            st[0] = src[i]; i += 1; st[1] = 8
        r = st[0] & 1
        st[0] >>= 1; st[1] -= 1
        return r

    while limit is None or len(out) < limit:
        if bit():
            out.append(src[i]); i += 1
            continue
        if bit():
            v = src[i] | (src[i + 1] << 8); i += 2
            if v == 0:
                break
            off = (v >> 3) - 0x2000
            n = v & 7
            if n == 0:
                n = src[i] + 1; i += 1
            else:
                n += 2
        else:
            n = ((bit() << 1) | bit()) + 2
            off = src[i] - 256; i += 1
        p = len(out) + off
        for k in range(n):
            out.append(out[p + k])
    return bytes(out)


class _W:
    def __init__(self):
        self.out = bytearray([0]); self.cpos = 0; self.nb = 0

    def bit(self, b):
        if self.nb == 8:
            self.cpos = len(self.out); self.out.append(0); self.nb = 0
        if b:
            self.out[self.cpos] |= 1 << self.nb
        self.nb += 1


def compress(data):
    data = bytes(data)
    n = len(data)
    w = _W()
    head = {}
    i = 0
    def ins(p):
        if p + 3 <= n:
            k = data[p:p + 3]
            head.setdefault(k, []).append(p)
    while i < n:
        best_len = 0; best_off = 0
        if i + 3 <= n:
            cands = head.get(data[i:i + 3])
            if cands:
                cnt = 0
                for p in reversed(cands):
                    off = i - p
                    if off > 0x1FFF:
                        break
                    l = 3
                    mx = min(256, n - i)
                    while l < mx and data[p + l] == data[i + l]:
                        l += 1
                    if l > best_len:
                        best_len = l; best_off = off
                        if l == mx:
                            break
                    cnt += 1
                    if cnt > 64:
                        break
        if best_len < 3 and i >= 1 and i + 2 <= n:
            # try short 2-byte match within 255
            for off in range(1, min(256, i + 1)):
                if data[i - off] == data[i] and data[i - off + 1] == data[i + 1]:
                    best_len = 2; best_off = off; break
        if best_len >= 2 and best_off <= 255 and best_len <= 5:
            w.bit(0); w.bit(0)
            l = best_len - 2
            w.bit((l >> 1) & 1); w.bit(l & 1)
            w.out.append(256 - best_off)
        elif best_len >= 3:
            w.bit(0); w.bit(1)
            o = (0x2000 - best_off) & 0x1FFF
            if best_len <= 9:
                v = (o << 3) | (best_len - 2)
                w.out += bytes([v & 0xFF, v >> 8])
            else:
                v = o << 3
                w.out += bytes([v & 0xFF, v >> 8, best_len - 1])
        else:
            w.bit(1); w.out.append(data[i]); best_len = 1
        for k in range(best_len):
            ins(i + k)
        i += best_len
    w.bit(0); w.bit(1); w.out += b'\0\0'
    return bytes(w.out)


if __name__ == '__main__':
    import sys
    d = open(sys.argv[1], 'rb').read()
    u = decompress(d)
    assert decompress(compress(u)) == u
    open(sys.argv[2], 'wb').write(u)
    print(len(d), len(u), len(compress(u)))
