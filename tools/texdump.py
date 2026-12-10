import sys, os, struct, glob
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools', 'py'))
import gvr, prs
from PIL import Image
E = os.path.join(os.path.dirname(__file__), 'ext', 'files')
OUT = os.path.join(os.path.dirname(__file__), 'texall')
pals = {os.path.basename(p)[:-4]: p for p in glob.glob(E + '/*.GVP')}

def bml(d):
    n = struct.unpack_from('>I', d, 4)[0]
    if n == 0 or n > 2000: return
    p = (0x40 + n * 0x40 + 0x7ff) & ~0x7ff
    for i in range(n):
        e = 0x40 + i * 0x40
        name = d[e:e + 0x20].split(b'\0')[0].decode('latin1')
        cs, _, ds, tcs, tds = struct.unpack_from('>5I', d, e + 0x20)
        yield name, d[p:p + cs]; p = (p + cs + 0x1f) & ~0x1f
        if tcs:
            yield name + '_tex', d[p:p + tcs]; p = (p + tcs + 0x1f) & ~0x1f

def blobs(fn, d):
    if d[:4] == b'GVMH': yield fn, d; return
    if fn.lower().endswith('.prs'):
        try: yield fn, prs.decompress(d)
        except Exception: pass
        return
    if fn.lower().endswith('.bml'):
        try:
            for n, b in bml(d):
                try:
                    u = prs.decompress(b)
                    if u[:4] == b'GVMH': yield fn + '@' + n, u
                except Exception: pass
        except Exception: pass
        return
    i = d.find(b'GVMH')
    if i >= 0: yield fn, d[i:]

cnt = 0
for fn in sorted(f for f in os.listdir(E) if os.path.isfile(os.path.join(E, f))):
    d = open(os.path.join(E, fn), 'rb').read()
    for tag, u in blobs(fn, d):
        if u[:4] != b'GVMH': continue
        try: ents = list(gvr.gvm_entries(u))
        except Exception: continue
        for n, t in ents:
            pal = gvr.load_gvp(open(pals[n], 'rb').read()) if n in pals else None
            try: im = gvr.decode(u, t, pal)
            except Exception: continue
            bg = Image.new('RGBA', im.size, (40, 70, 120, 255)); bg.alpha_composite(im)
            safe = (tag + '__' + n).replace('/', '_').replace('@', '#')
            bg.convert('RGB').save(os.path.join(OUT, safe + '.png')); cnt += 1
print(cnt)
