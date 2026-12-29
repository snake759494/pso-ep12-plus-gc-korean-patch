"""Build patched ISO: python build.py [out.iso]"""
import os, sys, json, glob, shutil, struct, re
import kfont, unitxt, qscript, rel, iso, extract, attr5

ROOT = kfont.ROOT
W = os.path.join(ROOT, 'work')
E = os.path.join(W, 'ext', 'files') + '/'


def load_tr():
    tr = {}
    for p in sorted(glob.glob(os.path.join(W, 'tr_in', 'b*.json'))):
        q = os.path.join(W, 'tr_out', os.path.basename(p))
        if not os.path.exists(q):
            continue
        src = json.load(open(p, encoding='utf8'))
        out = json.load(open(q, encoding='utf8'))
        for it in src:
            k = str(it['id'])
            if k in out:
                tr[it['ja']] = out[k]
    fix = os.path.join(W, 'tr_fix.json')
    if os.path.exists(fix):
        tr.update(json.load(open(fix, encoding='utf8')))
    return tr


MISSING = []


def make_enc(tr):
    def enc(b):
        try:
            ja = b.decode('cp932')
        except UnicodeDecodeError:
            return None
        if ja in tr:
            return kfont.encode(tr[ja])
        if re.search('[ぁ-んァ-ヶ一-龥]', ja):
            MISSING.append(ja)
        return None
    return enc


def tweak_dol(d):
    """optional gameplay tweaks
    issue #1: new mag starts with POW 5 instead of DEF 5, rare enemy chance 1/500 -> 1/10
    issue #2: 7 mag feeds per round instead of 3, EP1 credits play ENDING_LALA.adx
    (the tekker part of issue #2 is tweak_judge)"""
    h = struct.unpack('>18I18I18I', d[:216])

    def off(va):
        for i in range(18):
            if h[36 + i] and h[18 + i] <= va < h[18 + i] + h[36 + i]:
                return h[i] + va - h[18 + i]

    def w(va, old, new):
        o = off(va)
        assert struct.unpack_from('>I', d, o)[0] == old, hex(va)
        struct.pack_into('>I', d, o, new)
    w(0x8011451C, 0xB0030004, 0xB0A30004)  # DEF: sth r0 -> sth r5 (0)
    w(0x80114530, 0xB0A30006, 0xB0030006)  # POW: sth r5 -> sth r0 (500)
    r, t = struct.unpack('>2I', struct.pack('>2f', 0.002, 0.1))
    for va in (0x805DA2D8, 0x805DA68C, 0x805DA6F4, 0x805DAE4C, 0x805DEE48):
        w(va, r, t)
    # starting inventories of the 12 classes (little endian: DEF, POW, DEX, MIND)
    a = bytes.fromhex('02000500f40100000000 0000ffffffff28000012')
    b = bytes.fromhex('020005000000f4010000 0000ffffffff28000012')
    for i in range(12):
        o = off(0x80448C3C + i * 0x8C)
        assert d[o:o + len(a)] == a, i
        d[o:o + len(a)] = b
    # feeding is disabled when (feeds in this round - 1) >= 2.0; the constant has no other user
    # and 0x805DB2B0 is the count a mag starts with after loading (= wait for the first round)
    for va in (0x805DDD60, 0x805DB2B0):
        w(va, *struct.unpack('>2I', struct.pack('>2f', 2.0, 6.0)))
    # TEnding: load the string address of ENDING_LALA.adx, written over an unused debug name
    o = off(0x804388FC)
    assert d[o:o + 16] == b'API_SENDPENDING\0'
    d[o:o + 16] = b'ENDING_LALA.adx\0'
    w(0x8008C6A4, 0x38639638, 0x386388FC)


def tweak_judge():
    """issue #2: the tekker always gives +10% (row = delta index, chance, chance; 5 rows x 10 section IDs)"""
    d = bytearray(open(E + 'JudgeItem.rel', 'rb').read())
    for i in range(50):
        o = 0x12C + i * 3
        assert d[o] == (10, 9, 5, 1, 0)[i % 5], hex(o)
        d[o + 1] = d[o + 2] = 100 if d[o] == 10 else 0
    return bytes(d)


def build_files(tr):
    files = {}
    enc = make_enc(tr)
    # charmap
    allko = ''.join(tr.values())
    chars = kfont.charmap(allko)
    json.dump(chars, open(os.path.join(W, 'charmap.json'), 'w', encoding='utf8'), ensure_ascii=False)
    kfont._MAP = None
    print('glyphs', len(chars))
    files['S18all04.fon'] = kfont.patch_font(open(E + 'S18all04.fon', 'rb').read(), chars)
    # unitxt
    u = unitxt.Unitxt(open(E + 'TextJapanese.pr2', 'rb').read(), open(E + 'TextJapanese.pr3', 'rb').read())
    new = {}
    for o, s in u.strings():
        b = enc(s)
        if b is not None:
            new[o] = b
    files['TextJapanese.pr2'], files['TextJapanese.pr3'] = u.build(new)
    # REL
    for f in extract.REL_FILES:
        r = rel.Rel(open(E + f, 'rb').read())
        nm = {}
        for o in r.strs:
            b = enc(r.get(o))
            if b is not None:
                nm[o] = b
        files[f] = r.build(nm)
    # quest title list (fixed records)
    d = bytearray(open(E + 'QtOffTitleList_j.rel', 'rb').read())
    for rec in extract.title_records():
        for (o, n, b) in rec:
            nb = enc(b)
            if nb is not None:
                assert len(nb) < n, ('title too long', nb)
                d[o:o + n] = nb + b'\0' * (n - len(nb))
    files['QtOffTitleList_j.rel'] = bytes(d)
    # scripts
    for f in extract.QUEST_ORDER:
        s = qscript.Script(open(E + f, 'rb').read(), v2='quest58' in f)
        hdr = [enc(b) for b in s.header_texts()]
        nw = [enc(t) for t in s.texts()]
        files[f] = s.build(hdr, nw)
    # DOL in place
    d = bytearray(open(E + 'PsoV3.dol', 'rb').read())
    for a, n, t in extract.dol_strings():
        nb = enc(t)
        if nb is not None:
            assert len(nb) <= n, ('dol too long', t.decode('cp932'))
            d[a:a + n] = nb + b'\0' * (n - len(nb))
    attr5.patch_read(d)
    if os.environ.get('TWEAK') == '1':
        tweak_dol(d)
        attr5.patch_tekker(d)
        files['JudgeItem.rel'] = tweak_judge()
    files['PsoV3.dol'] = bytes(d)
    # symbol chat presets (0x58-byte records, text at +6, max 0x16 bytes)
    d = bytearray(open(E + 'symbolchat.dat', 'rb').read())
    for i, t in enumerate(['안녕하세요', '잘 가요', '만세!', '으앙~', '화났어!', '도와줘!']):
        b = kfont.encode(t)
        assert len(b) < 0x16, t
        o = i * 0x58 + 6
        d[o:o + 0x16] = b + bytes(0x16 - len(b))
    files['symbolchat.dat'] = bytes(d)
    # textures
    try:
        import tex2 as textures
        files.update(textures.build_all())
    except ImportError:
        pass
    # movies with Korean captions (work/mvsub.py)
    mv = os.path.join(W, 'mvout')
    if os.path.isdir(mv):
        for n in sorted(os.listdir(mv)):
            files[n] = open(os.path.join(mv, n), 'rb').read()
    # GSL archives contain copies of map scripts etc.
    import gsl
    for g in sorted(os.listdir(E)):
        if g.lower().endswith('.gsl'):
            nd = gsl.rebuild(open(E + g, 'rb').read(), files)
            if nd is not None:
                print('gsl', g)
                files[g] = nd
    return files


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(W, 'patched.iso')
    tr = load_tr()
    print('translations', len(tr))
    files = build_files(tr)
    if MISSING:
        u = sorted(set(MISSING))
        print('MISSING translations:', len(u))
        json.dump(u, open(os.path.join(W, 'missing.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=0)
    shutil.copyfile(os.path.join(W, 'orig.iso'), out)
    I = iso.ISO(out)
    ex = [x for x in os.environ.get('EXCLUDE', '').split(',') if x]
    for p, data in files.items():
        if any(p.startswith(x) for x in ex):
            continue
        I.replace(p, data)
    I.close()
    print('wrote', out, len(files), 'files')


if __name__ == '__main__':
    main()
