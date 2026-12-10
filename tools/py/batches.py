"""Split work/src/strings.json into translation batches (work/tr_in/bNNN.json) and validate outputs (work/tr_out)."""
import os, re, json, sys, glob

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC = os.path.join(ROOT, 'work', 'src', 'strings.json')
TIN = os.path.join(ROOT, 'work', 'tr_in')
TOUT = os.path.join(ROOT, 'work', 'tr_out')
TAG = re.compile(r'<[^<>]*>|%[-0-9.]*[a-zA-Z]|\t.')


def width(line):
    line = re.sub(r'<[^<>]*>', '', line)
    return sum(1 if (ord(c) < 0x80 or 0xff61 <= ord(c) <= 0xff9f) else 2 for c in line)


def limits(e):
    ja = e['ja']
    lines = ja.split('\n')
    w = max(width(l) for l in lines)
    src = e['src']
    dialog = src.startswith(('Quest', 'map_', 'TextShop', 'ShopMes', 'judge')) and not src.endswith(':hdr')
    if dialog:
        w = max(w, 36)
    else:
        w = max(w + 2, 6)
    return w, len(lines)


def make(chars_per_batch=4500):
    s = json.load(open(SRC, encoding='utf8'))
    os.makedirs(TIN, exist_ok=True)
    b = []; n = 0; k = 0
    def flush():
        nonlocal b, n, k
        if b:
            json.dump(b, open(os.path.join(TIN, 'b%03d.json' % k), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
            k += 1; b = []; n = 0
    for e in s:
        w, nl = limits(e)
        it = {'id': e['id'], 'src': e['src'], 'ja': e['ja'], 'w': w, 'lines': nl}
        if 'en' in e:
            it['en'] = e['en']
        if 'max' in e:
            it['maxbytes'] = e['max']
        b.append(it); n += len(e['ja'])
        if n >= chars_per_batch:
            flush()
    flush()
    print(k, 'batches')


def enc_len(t):
    n = 0
    for c in t:
        if '가' <= c <= '힣':
            n += 2
        else:
            n += len(c.encode('cp932'))
    return n


SUBST = {'·': '・', '~': '～'}


def check_one(it, ko):
    errs = []
    if not isinstance(ko, str):
        return ['not a string']
    if sorted(TAG.findall(it['ja'])) != sorted(TAG.findall(ko)):
        errs.append('tags differ %s vs %s' % (TAG.findall(it['ja']), TAG.findall(ko)))
    if re.search('[ぁ-んァ-ヶ一-龥]', ko):
        errs.append('japanese left')
    for c in ko:
        if '가' <= c <= '힣':
            continue
        c2 = SUBST.get(c, c)
        try:
            c2.encode('cp932')
        except UnicodeEncodeError:
            errs.append('unencodable char %r' % c)
    try:
        lines = ko.split('\n')
        if len(lines) > it['lines']:
            errs.append('too many lines %d>%d' % (len(lines), it['lines']))
        mw = max(width(l) for l in lines)
        if mw > it['w']:
            errs.append('line too wide %d>%d' % (mw, it['w']))
        if 'maxbytes' in it:
            bl = enc_len(''.join(SUBST.get(c, c) for c in ko))
            if bl > it['maxbytes']:
                errs.append('too many bytes %d>%d' % (bl, it['maxbytes']))
    except UnicodeEncodeError:
        pass
    return errs


def check(path_in, path_out):
    src = json.load(open(path_in, encoding='utf8'))
    out = json.load(open(path_out, encoding='utf8'))
    bad = []
    for it in src:
        k = str(it['id'])
        if k not in out:
            bad.append((it['id'], 'missing')); continue
        for e in check_one(it, out[k]):
            bad.append((it['id'], e))
    return bad


if __name__ == '__main__':
    if sys.argv[1] == 'make':
        make()
    elif sys.argv[1] == 'check':
        tot = 0
        sel = sys.argv[2:]
        for p in sorted(glob.glob(os.path.join(TIN, 'b*.json'))):
            if sel and os.path.basename(p)[:-5] not in sel:
                continue
            q = os.path.join(TOUT, os.path.basename(p))
            if not os.path.exists(q):
                print(os.path.basename(p), 'NOT DONE'); continue
            bad = check(p, q)
            tot += len(bad)
            for b in bad[:50]:
                print(os.path.basename(p), *b)
        print('errors', tot)
