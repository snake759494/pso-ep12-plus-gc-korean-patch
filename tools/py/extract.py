"""Collect every Japanese string to translate -> work/src/strings.json
Each unique ja text gets one entry: {id, ja, en?, max?, src}
max = byte limit (cp932/2-byte hangul) when the slot is fixed-size."""
import os, re, json, struct, glob
import unitxt, qscript, rel

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
E = os.path.join(ROOT, 'work', 'ext', 'files') + '/'
DB = re.compile('[ぁ-んァ-ヶー一-龥々〆ヵヶ]')

QUEST_ORDER = (['map_city_off_j.bin', 'map_city_on_j.bin', 'map_forest_j.bin', 'map_cave_j.bin', 'map_machine_j.bin',
                'map_ancient_j.bin', 'map_ruin_j.bin', 'map_space_j.bin', 'map_labo_off_j.bin', 'map_labo_on_j.bin',
                'map_jungle_j.bin', 'map_seabed_j.bin'] +
               ['map_forest_j_u.bin', 'map_cave_j_u.bin', 'map_machine_j_u.bin', 'map_ancient_j_u.bin', 'map_ruin_j_u.bin',
                'map_space_j_u.bin', 'map_labo_off_j_u.bin', 'map_labo_on_j_u.bin', 'map_jungle_j_u.bin', 'map_seabed_j_u.bin'] +
               ['Quest/quest%02d_j.bin' % i for i in range(1, 30)] + ['Quest/quest58_j.bin'] +
               sorted(os.path.relpath(p, E).replace('\\', '/') for p in glob.glob(E + 'Quest/challenge*_j.bin')) +
               sorted(os.path.relpath(p, E).replace('\\', '/') for p in glob.glob(E + 'Quest/battle*_j.bin')))

REL_FILES = (['TextShopJapanese.rel', 'ShopMes_Japanese.rel', 'ShopMes_Japanese_BG.rel', 'ShopMes_Japanese_CG.rel',
              'ShopMes_Japanese_HG.rel', 'QtOffChallenge_j.rel'] + ['judgemes%d_japanese.rel' % i for i in range(10)])

# QtOffTitleList_j.rel fixed records
TITLE_REC = 0x1d8
TITLE_FIELDS = [(0, 0x20), (0x20, 0x80), (0xA0, 0x120)]


def dec(b):
    return b.decode('cp932')


def title_records():
    d = open(E + 'QtOffTitleList_j.rel', 'rb').read()
    r = rel.Rel(d)
    out = []
    for base in range(0, r.ro, TITLE_REC):
        if base + TITLE_REC > r.ro:
            break
        rec = []
        for o, n in TITLE_FIELDS:
            b = d[base + o:base + o + n]
            b = b[:b.index(b'\0')] if b'\0' in b else b
            rec.append((base + o, n, b))
        if not rec[0][2]:
            continue
        out.append(rec)
    return out


DOL_SKIP = ['〇一二三四五六七八九', 'ちこそしぃはき', '全ローマかな']


def dol_strings():
    d = open(E + 'PsoV3.dol', 'rb').read()
    offs = struct.unpack_from('>18I', d, 0); sz = struct.unpack_from('>18I', d, 0x90)
    out = []
    for i in range(7, 18):
        o, s = offs[i], sz[i]
        if not s:
            continue
        for m in re.finditer(rb'(?:[\x81-\x9f\xe0-\xef][\x40-\x7e\x80-\xfc]|[\x09\x0a\x20-\x7e])+\x00', d[o:o + s]):
            t = m.group()[:-1]
            a = o + m.start()
            if t[:1] == b'\t':  # leading control code (\tJ) kept
                pass
            if qscript.good(t, 2):
                u = dec(t)
                if re.search('[ぁ-んァ-ヶー]{2}|[一-龥]{2}', u) and not any(k in u for k in DOL_SKIP):
                    # slot = until next non-NUL (padding included)
                    e = a + len(t)
                    while e + 1 < len(d) and d[e + 1] == 0 and (e + 1) % 4:
                        e += 1
                    out.append((a, len(t), t))
    return out


def main():
    entries = {}
    order = []

    def add(ja_b, src, en=None, mx=None):
        try:
            ja = dec(ja_b)
        except UnicodeDecodeError:
            return
        if not DB.search(ja) and not re.search('[Ａ-Ｚａ-ｚ０-９]', ja):
            return
        if ja not in entries:
            entries[ja] = {'id': len(order), 'ja': ja, 'src': src}
            order.append(ja)
            if en:
                entries[ja]['en'] = en
        e = entries[ja]
        if mx is not None:
            e['max'] = min(e.get('max', 1 << 30), mx)

    # 1. unitxt
    uj = unitxt.Unitxt(open(E + 'TextJapanese.pr2', 'rb').read(), open(E + 'TextJapanese.pr3', 'rb').read())
    ue = unitxt.Unitxt(open(E + 'TextEnglish.pr2', 'rb').read(), open(E + 'TextEnglish.pr3', 'rb').read())

    def cols(u):
        d = u.d; P = set(u.ptrs)
        b = struct.unpack_from('>2I', d, u.root)[1]
        cs = []
        while b in P:
            cs.append(struct.unpack_from('>I', d, b)[0]); b += 4
        bounds = sorted(set(cs + [struct.unpack_from('>2I', d, u.root)[1]]))
        res = []
        for c in cs:
            nxt = min(x for x in bounds + [len(d)] if x > c)
            items = []; p = c
            while p < nxt and p in P:
                v = struct.unpack_from('>I', d, p)[0]; items.append(v if v < u.tab else None); p += 4
            res.append(items)
        return res
    cj, ce = cols(uj), cols(ue)
    for ci, (a, b) in enumerate(zip(cj, ce)):
        for ii, (oj, oe) in enumerate(zip(a, b)):
            if oj is None:
                continue
            en = ue.get(oe).decode('latin1') if oe is not None else None
            add(uj.get(oj), 'unitxt:%d:%d' % (ci, ii), en)
    # 2. REL
    for f in REL_FILES:
        r = rel.Rel(open(E + f, 'rb').read())
        fe = f.replace('Japanese', 'English').replace('_j.', '_e.')
        for o in r.strs:
            add(r.get(o), f)
    # 3. quest titles
    for rec in title_records():
        for (o, n, b) in rec:
            add(b, 'QtOffTitleList_j.rel', mx=n - 1)
    # 4. scripts
    for f in QUEST_ORDER:
        s = qscript.Script(open(E + f, 'rb').read(), v2='quest58' in f)
        for (o, n), b in zip(qscript.HDR_FIELDS, s.header_texts()):
            add(b, f + ':hdr', mx=n - 1)
        for (a, e), t in zip(s.strs, s.texts()):
            add(t, f, mx=(e - a) if s.v2 else None)
    # 5. DOL
    for a, n, t in dol_strings():
        add(t, 'PsoV3.dol', mx=n)
    out = [entries[k] for k in order]
    os.makedirs(os.path.join(ROOT, 'work', 'src'), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, 'work', 'src', 'strings.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=0)
    print(len(out), sum(len(e['ja']) for e in out))


if __name__ == '__main__':
    main()
