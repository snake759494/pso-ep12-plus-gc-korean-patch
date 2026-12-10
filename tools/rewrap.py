import json, glob, re, collections
S = {str(e['id']): e for e in json.load(open('src/strings.json', encoding='utf8'))}
T = {}
for f in sorted(glob.glob('tr_out/b0*.json')):
    T.update(json.load(open(f, encoding='utf8')))


def w(s):
    s = re.sub(r'<[^>]*>', '', s)
    return sum(1 if ord(c) < 0x80 else 2 for c in s)


def mw(s):
    return max(w(l) for l in s.split('\n'))


def wrap(par, W):
    lead = re.match(r'^[ 　]*', par).group()
    out = []; cur = ''
    for wd in par.strip().split(' '):
        if not wd:
            continue
        cand = (cur + ' ' + wd) if cur else lead + wd
        if w(cand) <= W:
            cur = cand
            continue
        if cur:
            out.append(cur)
        wd = lead + wd
        while w(wd) > W:
            i = 1
            while w(wd[:i + 1]) <= W:
                i += 1
            out.append(wd[:i]); wd = lead + wd[i:]
        cur = wd
    if cur:
        out.append(cur)
    return out


def fixed(src):
    if src.endswith(':hdr'):
        return True
    if src.startswith('unitxt:'):
        return int(src.split(':')[1]) != 26
    return src.startswith(('TextShop', 'ShopMes', 'QtOff'))


maxl = collections.defaultdict(int)
for e in S.values():
    c = e['src'].rsplit(':', 1)[0]
    maxl[c] = max(maxl[c], len(e['ja'].split('\n')))


def lead(l):
    return re.match(r'^[ 　]*', l).group()


def carry_fix(lines, W):
    new = []; carry = ''; cl = ''
    for l in lines:
        if carry:
            if l and lead(l) == cl and not re.match(r'^\S+[:：]', l.strip()):
                l = cl + carry + ' ' + l.strip()
            else:
                new += wrap(cl + carry, W)
            carry = ''
        if w(l) <= W:
            new.append(l); continue
        parts = wrap(l, W)
        new.append(parts[0]); cl = lead(l); carry = ' '.join(p.strip() for p in parts[1:])
    if carry:
        new += wrap(cl + carry, W)
    return new


fix = {}; bad = []
for k, v in T.items():
    e = S[k]
    if not fixed(e['src']) or '\t' in v:
        continue
    W = mw(e['ja']); L = len(e['ja'].split('\n'))
    if L == 1 or mw(v) <= W:
        continue
    col = e['src'].rsplit(':', 1)[0]
    new = carry_fix(v.split('\n'), W)
    if len(new) > maxl[col]:
        bad.append((k, e['src'], W, maxl[col], '/'.join(new)))
        continue
    fix[k] = '\n'.join(new)
fix.update(json.load(open('tr_fix_manual.json', encoding='utf8')))
fix = {S[k]['ja']: v for k, v in fix.items()}
json.dump(fix, open('tr_fix.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
print(len(fix), 'fixed;', len(bad), 'too many lines')
for b in bad:
    print(b)
json.dump([[b[0],b[2],b[3],S[b[0]]['ja'],T[b[0]]] for b in bad],open('bad.json','w',encoding='utf8'),ensure_ascii=False,indent=0)

# one-line help sentences in menu help box (unitxt:10): word-wrap at 22
n = 0
for k, v in T.items():
    e = S[k]
    if e['src'].rsplit(':', 1)[0] != 'unitxt:10' or '\n' in e['ja'] or '<' in v:
        continue
    if not e['ja'].endswith(('。', '？')) or w(v) <= 22:
        continue
    fix[e['ja']] = '\n'.join(wrap(v, 22)); n += 1
json.dump(fix, open('tr_fix.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
print('help wrapped', n)

# multi-line help sentences in unitxt:10 also limited to 22 half-width
n = 0
for k, v in T.items():
    e = S[k]
    if e['src'].rsplit(':', 1)[0] != 'unitxt:10' or '\n' not in e['ja'] or '<' in v:
        continue
    if not e['ja'].rstrip().endswith(('。', '？')) or mw(v) <= 22:
        continue
    fix[e['ja']] = '\n'.join(wrap(' '.join(l.strip() for l in v.split('\n')), 22)); n += 1
json.dump(fix, open('tr_fix.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
print('help ml wrapped', n)
