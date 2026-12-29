"""Download quests (memory-card files PSO______NNN) - Korean versions for GPOJ8P.
python dlquest.py [out folder]   builds every quest and the pack used by the Windows converter
work/dlq/zip/*.zip  the archives of github.com/eleriaqueen/psogc-codes-backup (PSO Ep.1&2/USA/Download Quests)
work/dlq/quests.json, ko.json  quest list and translations (keys: H(source string))"""
import sys, os, re, json, struct, zlib, zipfile, hashlib
import prs, qscript, kfont
from qscript import HDR_FIELDS

D = os.path.join(kfont.ROOT, 'work', 'dlq')
M = 0xFFFFFFFF


def H(u):
    """key of a source string in ko.json / typed"""
    return hashlib.sha1(u.encode('cp932')).hexdigest()[:12]


# ---- cipher ---------------------------------------------------------------
class V2:
    def __init__(s, seed, rounds=5):
        st = [0] * 57
        a = 1; b = seed & M; st[55] = b
        for v in range(0x15, 0x36 * 0x15 + 1, 0x15):
            st[v % 0x37] = a
            a, b = (b - a) & M, a
        s.s = st
        for _ in range(rounds):
            s.up()

    def up(s):
        t = s.s
        for z in range(1, 0x19): t[z] = (t[z] - t[z + 0x1F]) & M
        for z in range(0x19, 0x38): t[z] = (t[z] - t[z - 0x18]) & M
        s.o = 1

    def next(s):
        if s.o == 0x38: s.up()
        r = s.s[s.o]; s.o += 1
        return r


def table(seed):
    c = V2(seed); f = list(range(256))
    for i in range(255, -1, -1):
        k = ((i + 1) * (c.next() >> 16)) >> 16
        f[i], f[k] = f[k], f[i]
    rev = [0] * 256
    for i, x in enumerate(f): rev[x] = i
    return f, rev


def shuffle(d, t):
    o = bytearray(d)
    for b in range(0, len(d) & ~0xFF, 256):
        for z in range(256): o[b + t[z]] = d[b + z]
    return bytes(o)


def crypt(d, seed, e, minus=False, pad=False):
    """e: '>' or '<' words; the last 1-3 bytes stay as they are unless pad"""
    n = len(d)
    p = d + bytes(-n % 4) if pad else d[:n & ~3]
    c = V2(seed)
    w = struct.unpack(e + '%dI' % (len(p) // 4), p)
    w = [(c.next() - x) & M if minus else x ^ c.next() for x in w]
    r = struct.pack(e + '%dI' % len(w), *w)
    return r[:n] if pad else r + d[len(p):]


def read_gci(g):
    """GCI -> decompressed quest file"""
    seed, = struct.unpack_from('>I', g, 0x5C)
    n, = struct.unpack_from('>I', g, 0x2080)
    s = g[0x2088:0x2088 + n]
    if seed:
        s = crypt(shuffle(s, table(seed)[1]), seed, '>', True)
        key, = struct.unpack_from('>I', s)
        s = s[:4] + crypt(s[4:], key, '>')
        assert struct.unpack_from('>I', s, 4)[0] == zlib.crc32(s[:4] + bytes(4) + s[8:])
        size, key = struct.unpack_from('<II', s, 8)
        body = crypt(s[16:], key, '<', pad=True)
    else:
        size, = struct.unpack_from('<I', s, 8)
        body = s[16:]
    return prs.decompress(body, limit=size - 8)


def write_gci(g, data, num, serial=0, key=0x20261229):
    body = struct.pack('<II', len(data) + 8, key) + crypt(prs.compress(data), key, '<', pad=True)
    s = struct.pack('>II', key, zlib.crc32(struct.pack('>II', key, 0) + body)) + body
    s = s[:4] + crypt(s[4:], key, '>')
    s = shuffle(crypt(s, serial, '>', True), table(serial)[0])
    h = bytearray(g[:0x2080])
    h[0:4] = b'GPOJ'
    h[8:0x14] = b'PSO______%03d' % num
    h[0x5C:0x60] = bytes(4)
    bl = (0x2048 + len(s) + 0x1FFF) // 0x2000
    struct.pack_into('>H', h, 0x38, bl)
    h += struct.pack('>II', len(s), 0)
    struct.pack_into('>I', h, 0x2084, zlib.crc32(h[0x40:]))
    return bytes(h) + s + bytes(0x40 + bl * 0x2000 - 0x2088 - len(s))


# ---- script ---------------------------------------------------------------
P = rb'(?:[\x20-\x7e\x0a\x09]|[\x81-\x9f\xe0-\xef][\x40-\x7e\x80-\xfc])'


class Script(qscript.Script):
    """also finds English strings"""
    def __init__(s, data):
        s.d = data; s.v2 = False
        s.co, s.ft, _, _ = struct.unpack_from('<4I', data)
        s.size = len(data)
        s.ftab = [struct.unpack_from('<I', data, s.ft + k)[0] for k in range(0, (len(data) - s.ft) & ~3, 4)]
        c = []
        lab = {s.co + v for v in s.ftab if v < s.ft - s.co}
        for a in sorted(lab):
            if data[a - 1]: continue
            m = re.compile(P + rb'{3,}\x00').match(data, a)
            if m and s.txt(m.group()[:-1]): c.append((a, m.end() - 1))
        L = list(c)
        for m in re.finditer(rb'(?=\x4e(' + P + rb'{2,})\x00)', data[s.co:s.ft]):
            a = s.co + m.start(1); e = s.co + m.end(1)
            if any(x <= a <= y for x, y in L): continue
            if s.txt(data[a:e]) and not any(a < l <= e for l in lab): c.append((a, e))
        c.sort(); s.strs = []; last = -1
        for a, e in c:
            if a > last:
                s.strs.append((a, e)); last = e

    @staticmethod
    def txt(t):
        try: u = t.decode('cp932')
        except UnicodeDecodeError: return False
        if re.search(r'[\u3040-\u30ff\u4e00-\u9fff\uff01-\uff5a！？…]', u): return True
        w = re.sub(r'\t[CEJ]\d?|<[^>]*>|%\w+', '', u)
        return bool(re.search(r'[A-Za-z]{2,}', w))


# opcodes in front of a string that starts at a label (arg_push*, 0x4E = string)
PRE = re.compile(rb'(?:[HJ][\x01-\xff]N|N(?=<|"|  |[A-Z][a-z]|[\x81-\x9f\xe0-\xef]))', re.S)


def translate(data, ko, typed):
    s = Script(data)
    hdr = []
    for (o, n), b in zip(HDR_FIELDS, s.header_texts()):
        t = ko.get(H(b.decode('cp932')))
        hdr.append(kfont.encode(t) if t else None)
    new = []
    for a, e in s.strs:
        b = data[a:e]; u = H(b.decode('cp932'))
        if u in typed:                       # words the player has to type in the chat
            new.append(typed[u].encode('ascii')); continue
        t = ko.get(u)
        if t is None:
            new.append(None); continue
        m = PRE.match(b)
        p = m.group() if m else b''
        q = p.decode('cp932', 'replace')
        if p and t.startswith(q): t = t[len(q):]
        new.append(p + kfont.encode(t))
    r = bytearray(s.build(hdr, new))
    r[0x10] = 0                              # language: Japanese (the Korean game)
    return bytes(r)


# ---- pack for the converter ------------------------------------------------
def delta(a, b):
    """b as copies from a and literal bytes"""
    K = 8; ix = {}
    for i in range(len(a) - K + 1): ix.setdefault(a[i:i + K], []).append(i)
    ops = []; lit = bytearray(); i = 0; nxt = 0
    while i < len(b):
        best = 0; bp = 0
        c = ix.get(b[i:i + K], ())
        for p in (c if len(c) < 40 else [x for x in c if x == nxt] + c[:40]):
            l = K
            while i + l < len(b) and p + l < len(a) and a[p + l] == b[i + l]: l += 1
            if l > best: best, bp = l, p
        if best >= K:
            if lit: ops.append((None, bytes(lit))); lit = bytearray()
            ops.append((bp, best)); i += best; nxt = bp + best
        else:
            lit.append(b[i]); i += 1
    if lit: ops.append((None, bytes(lit)))
    out = struct.pack('<I', len(ops))
    for p, x in ops:
        out += struct.pack('<iI', -1, len(x)) + x if p is None else struct.pack('<iI', p, x)
    return out


def main(out):
    Q = json.load(open(os.path.join(D, 'quests.json'), encoding='utf8'))
    K = json.load(open(os.path.join(D, 'ko.json'), encoding='utf8'))
    Z = {}
    pack = struct.pack('<4sI', b'PSOK', len(Q))
    st = lambda t: struct.pack('<H', len(t.encode('utf8'))) + t.encode('utf8')
    for q in Q:
        z = Z.setdefault(q['zip'], zipfile.ZipFile(os.path.join(D, 'zip', q['zip'])))
        gb, gd = z.read(q['bin']), z.read(q['dat'])
        src, dat = read_gci(gb), read_gci(gd)
        new = translate(src, K, q.get('typed', {}))
        f = os.path.join(out, q['card']); os.makedirs(f, exist_ok=True)
        tot = 0
        for g, x, n in ((gb, new, q['num']), (gd, dat, q['num'] + 1)):
            r = write_gci(g, x, n); tot += struct.unpack_from('>H', r, 0x38)[0]
            open(os.path.join(f, '8P-GPOJ-PSO______%03d.gci' % n), 'wb').write(r)
        q['blocks'] = tot
        pack += st(q['zip']) + st(q['bin']) + st(q['dat']) + st(q['title']) + st(q['card'])
        pack += struct.pack('<HIII', q['num'], zlib.crc32(src), zlib.crc32(dat), zlib.crc32(new))
        dl = delta(src, new); pack += struct.pack('<I', len(dl)) + dl
        print(q['card'], '%03d' % q['num'], q['title'], tot, 'blocks')
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    b = c.compress(pack) + c.flush()
    open(os.path.join(out, 'quests.dat'), 'wb').write(b)
    print(len(Q), 'quests, pack', len(pack), '->', len(b))
    return Q


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(D, 'out'))
