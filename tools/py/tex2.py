"""Precise Korean redraw of Japanese image text.

For each label the original glyph core box is measured from the pixels, colours are sampled,
the original text is erased (transparent / row-mirror fill / cv2 inpaint) and Korean is rendered
so that its fill glyph height and centre match the measured original exactly.
build_all() -> {container: bytes}
"""
import os
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import gvr, texlib

ROOT = texlib.ROOT
E = texlib.E
FN = lambda n: os.path.join(ROOT, n)
F_L = FN('NanumSquareNeo-aLt.ttf')
F_R = FN('NanumSquareNeo-bRg.ttf')
F_B = FN('NanumSquareNeo-cBd.ttf')
F_EB = FN('NanumSquareNeo-dEb.ttf')
F_H = FN('NanumSquareNeo-eHv.ttf')
F_SERIF = FN('SeoulHangangEB.ttf')
SS = 4
DEBUG = []


def arr(img):
    return np.asarray(img.convert('RGBA')).astype(np.float32)


def lumA(a):
    return (a[..., 0] * .299 + a[..., 1] * .587 + a[..., 2] * .114) * a[..., 3] / 255.


def measure(img, box, ratio=0.6, minlum=60, colors=None):
    """core bbox of bright glyph pixels inside box -> (x0,y0,x1,y1) exclusive, mask"""
    x0, y0, x1, y1 = box
    a = arr(img)[y0:y1, x0:x1]
    L = lumA(a)
    if colors is not None:
        m = colors(a)
    else:
        m = L >= max(minlum, L.max() * ratio)
    # drop isolated specks
    m8 = m.astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m8, connectivity=8)
    keep = np.zeros_like(m)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] >= 3:
            keep |= lab == i
    ys, xs = np.nonzero(keep)
    if len(xs) == 0:
        return None, keep
    return (x0 + xs.min(), y0 + ys.min(), x0 + xs.max() + 1, y0 + ys.max() + 1), keep


def sample_fill(img, box, mask):
    x0, y0, x1, y1 = box
    a = arr(img)[y0:y1, x0:x1]
    sel = a[mask[:y1 - y0, :x1 - x0]] if mask is not None else a.reshape(-1, 4)
    if len(sel) == 0:
        return (255, 255, 255, 255)
    L = sel[:, 0] * .299 + sel[:, 1] * .587 + sel[:, 2] * .114
    top = sel[L >= np.percentile(L, 50)]
    c = np.median(top, axis=0)
    return tuple(int(v) for v in c[:3]) + (255,)


# ---------------------------------------------------------------- rendering
def _font(path, px):
    return ImageFont.truetype(path, max(4, int(px)))


def _fill_bbox(text, fnt, spacing):
    im = Image.new('L', (len(text) * fnt.size * 2 + 64, fnt.size * 3), 0)
    _draw_text(ImageDraw.Draw(im), (16, fnt.size // 2), text, fnt, 255, spacing)
    return im.getbbox()


def _draw_text(d, xy, text, fnt, fill, spacing=0, **kw):
    if not spacing:
        d.text(xy, text, font=fnt, fill=fill, **kw)
        return
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=fnt, fill=fill, **kw)
        x += d.textlength(ch, font=fnt) + spacing


def render(text, core_h, style):
    """returns (RGBA image at final scale, fill bbox in that image) — unsqueezed"""
    font = style.get('font', F_H)
    sp = style.get('spacing', 0) * SS
    px = core_h * SS * 1.4
    for _ in range(3):
        fb = _fill_bbox(text, _font(font, px), sp)
        if not fb:
            break
        px = px * core_h * SS / (fb[3] - fb[1])
    fnt = _font(font, px)
    fb = _fill_bbox(text, fnt, sp)
    ow = style.get('outline', (None, 0))[1] * SS
    gw = style.get('glow', (None, 0))[1] * SS
    m = int(ow + gw * 2.5 + 4 * SS)
    W = fb[2] - fb[0] + 2 * m; H = fb[3] - fb[1] + 2 * m
    org = (16 - fb[0] + m, fnt.size // 2 - fb[1] + m)
    big = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if style.get('glow'):
        gc, gr = style['glow']
        mk = Image.new('L', big.size, 0)
        _draw_text(ImageDraw.Draw(mk), org, text, fnt, 255, sp, stroke_width=int(ow + gr * SS * 0.5))
        mk = mk.filter(ImageFilter.GaussianBlur(gr * SS * 0.6))
        g = Image.new('RGBA', big.size, tuple(gc[:3]) + (0,))
        g.putalpha(mk.point(lambda v: min(255, int(v * style.get('glow_gain', 1.6)))))
        big.alpha_composite(g)
    if style.get('shadow'):
        sc, (dx, dy) = style['shadow']
        s = Image.new('RGBA', big.size, (0, 0, 0, 0))
        _draw_text(ImageDraw.Draw(s), (org[0] + dx * SS, org[1] + dy * SS), text, fnt, tuple(sc), sp, stroke_width=int(ow))
        big.alpha_composite(s)
    d = ImageDraw.Draw(big)
    if ow:
        _draw_text(d, org, text, fnt, tuple(style['fill']), sp, stroke_width=int(round(ow)), stroke_fill=tuple(style['outline'][0]))
    _draw_text(d, org, text, fnt, tuple(style['fill']), sp)
    if style.get('grad'):  # vertical gradient fill (top colour, bottom colour)
        top, bot = style['grad']
        mk = Image.new('L', big.size, 0)
        _draw_text(ImageDraw.Draw(mk), org, text, fnt, 255, sp)
        gr = Image.new('RGBA', big.size)
        y0f, y1f = m, m + (fb[3] - fb[1])
        for y in range(H):
            t = min(1, max(0, (y - y0f) / max(1, y1f - y0f)))
            ImageDraw.Draw(gr).line([(0, y), (W, y)], fill=tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3)) + (255,))
        big.paste(gr, (0, 0), mk)
    fill_box = (m, m, m + fb[2] - fb[0], m + fb[3] - fb[1])
    return big, fill_box


def place(img, text, core, avail, style, align='c', valign='c'):
    """fit text fill box to core height; squeeze horizontally to stay inside avail"""
    cx0, cy0, cx1, cy1 = core
    ch = cy1 - cy0
    if style.get('h_scale'):
        ch = max(3, round(ch * style['h_scale']))
    big, fb = render(text, ch, style)
    fw = (fb[2] - fb[0]) / SS
    ax0, ax1 = avail[0], avail[1]
    margin = style.get('outline', (None, 0))[1] + style.get('glow', (None, 0))[1] * 0.8
    room = (ax1 - ax0) - 2 * margin
    sx = sy = 1.0
    if style.get('match_width'):
        sx = min((cx1 - cx0) / fw, room / fw)
    elif fw > room:
        sx = room / fw
        if sx < 0.72:
            sy = sx / 0.72; sx = 0.72
    W = max(1, round(big.width * sx / SS)); H = max(1, round(big.height * sy / SS))
    sm = big.resize((W, H), Image.LANCZOS)
    fx0 = fb[0] * sx / SS; fy0 = fb[1] * sy / SS
    fwf = fw * sx; fhf = (fb[3] - fb[1]) * sy / SS
    if align == 'c':
        tx = (cx0 + cx1) / 2 - fwf / 2
    elif align == 'l':
        tx = cx0
    else:
        tx = cx1 - fwf
    tx = min(max(tx, ax0 + margin), ax1 - margin - fwf)
    ty = (cy0 + cy1) / 2 - fhf / 2 + style.get('dy', 0)
    img.alpha_composite(sm, (int(round(tx - fx0)), int(round(ty - fy0))))
    DEBUG.append(('core', core, (tx, ty, tx + fwf, ty + fhf)))


# ---------------------------------------------------------------- erasing
def erase(img, box, mode):
    x0, y0, x1, y1 = [int(v) for v in box]
    W, H = img.size
    x0 = max(0, x0); y0 = max(0, y0); x1 = min(W, x1); y1 = min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return
    if mode == 'clear':
        img.paste((0, 0, 0, 0), (x0, y0, x1, y1))
    elif mode == 'black':
        img.paste((0, 0, 0, 255), (x0, y0, x1, y1))
    elif isinstance(mode, tuple) and mode[0] == 'row':
        # mirror horizontally from both sides (keeps horizontal streak patterns)
        lim0, lim1 = mode[1], mode[2]
        a = np.asarray(img).copy()
        n = x1 - x0
        for y in range(y0, y1):
            for x in range(x0, x1):
                dl = x - x0; dr = x1 - 1 - x
                sl = x0 - 1 - (dl % max(1, x0 - lim0)) if x0 > lim0 else None
                sr = x1 + (dr % max(1, lim1 - x1)) if x1 < lim1 else None
                if sl is None and sr is None:
                    continue
                if sl is None:
                    v = a[y, sr].astype(float)
                elif sr is None:
                    v = a[y, sl].astype(float)
                else:
                    t = (dl + 0.5) / n
                    v = a[y, sl] * (1 - t) + a[y, sr] * t
                a[y, x] = v
        img.paste(Image.fromarray(a), (0, 0))
    elif isinstance(mode, tuple) and mode[0] == 'rowmask':
        # fill glyph pixels (bright, dilated) by linear interpolation along the row
        thr, dil = mode[1], mode[2]
        a = np.asarray(img).copy()
        sub = a[y0:y1, x0:x1].astype(np.float32)
        m = (lumA(sub) >= thr).astype(np.uint8)
        m = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=dil) > 0
        for r in range(y1 - y0):
            row = a[y0 + r, x0:x1].astype(np.float32)
            mk = m[r]
            if not mk.any():
                continue
            good = np.nonzero(~mk)[0]
            if len(good) == 0:
                # take neighbours outside box
                l = a[y0 + r, max(0, x0 - 1)].astype(np.float32); rr = a[y0 + r, min(W - 1, x1)].astype(np.float32)
                t = np.linspace(0, 1, x1 - x0)[:, None]
                row = l * (1 - t) + rr * t
            else:
                xs = np.arange(x1 - x0)
                for ch in range(4):
                    row[:, ch] = np.where(mk, np.interp(xs, good, row[good, ch]), row[:, ch])
            a[y0 + r, x0:x1] = row.astype(np.uint8)
        img.paste(Image.fromarray(a), (0, 0))
    elif isinstance(mode, tuple) and mode[0] == 'inpaint':
        # cv2 inpaint of glyph mask (bright pixels dilated) inside box
        thr = mode[1]; dil = mode[2] if len(mode) > 2 else 2
        a = np.asarray(img).copy()
        sub = a[y0:y1, x0:x1].astype(np.float32)
        m = (lumA(sub) >= thr).astype(np.uint8) * 255
        if len(mode) > 3 and mode[3] == 'dark':
            m = (lumA(sub) <= thr).astype(np.uint8) * 255
        m = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=dil)
        full = np.zeros(a.shape[:2], np.uint8); full[y0:y1, x0:x1] = m
        rgb = cv2.inpaint(np.ascontiguousarray(a[..., :3]), full, 4, cv2.INPAINT_TELEA)
        a[..., :3] = np.where(full[..., None] > 0, rgb, a[..., :3])
        img.paste(Image.fromarray(a), (0, 0))


# ---------------------------------------------------------------- job
class Job:
    def __init__(self, container, tex, palette=None, base=None):
        self.container = container; self.tex = tex
        self.data = base if base is not None else texlib.load_container(container)[0]
        self.pal = gvr.load_gvp(open(E + palette, 'rb').read()) if palette else None
        self.t, self.img = texlib.get_tex(self.data, tex, self.pal)
        self.orig = self.img.copy()
        self.changed = []

    def label(self, region, text, style, erase_mode='clear', align='c', ratio=0.6, minlum=60, colors=None,
              erase_box=None, pad=1, core=None, auto_fill=False):
        """region: search/available box. Measures core in ORIGINAL image."""
        if core is None:
            core, mask = measure(self.orig, region, ratio, minlum, colors)
            if core is None:
                raise ValueError('no glyphs %s %s %s' % (self.tex, region, text))
        else:
            mask = None
        st = dict(style)
        if auto_fill:
            st['fill'] = sample_fill(self.orig, region, mask)
        eb = erase_box or (core[0] - pad, core[1] - pad, core[2] + pad, core[3] + pad)
        erase(self.img, eb, erase_mode)
        if text:
            place(self.img, text, core, (region[0], region[2]), st, align)
        self.changed.append((min(eb[0], region[0]) - 1, min(eb[1], core[1]) - 4, max(eb[2], region[2]) + 1, max(eb[3], core[3]) + 4))
        return core

    def result(self):
        ch = self.changed

        def changed(sx, sy):
            return any(sx + 4 > a and sx < c and sy + 4 > b and sy < d for a, b, c, d in ch)
        raw = texlib.encode_like(self.t, self.data, self.img, self.pal, changed)
        return texlib.replace_pixels(self.data, self.t, raw)


def bright(th=170, amin=128):
    return lambda a: (a[..., 3] >= amin) & ((a[..., 0] * .299 + a[..., 1] * .587 + a[..., 2] * .114) >= th)


WHITE = (255, 255, 255, 255)
BLACK = (0, 0, 0, 255)


# ---------------------------------------------------------------- specs
def mids(ys, lo, hi):
    """cells between midpoints of consecutive row bands"""
    out = []
    for i, (a, b) in enumerate(ys):
        top = lo if i == 0 else (ys[i - 1][1] + a) // 2
        bot = hi if i == len(ys) - 1 else (b + ys[i + 1][0]) // 2
        out.append((top, bot))
    return out


def rowbands(img, x0, x1, thr):
    sub = img.crop((x0, 0, x1, img.height))
    return texlib.bands(sub, lambda q: thr(np.array([[q]], np.float32))[0, 0], 'y', 1)


def tex_japanese():
    # main menu (4bpp palette, transparent background)
    j = Job('TextureJapanese.gvm', 'b256_menutext01_j', 'b256_menutext01_j.GVP')
    st = dict(fill=WHITE, outline=(BLACK, 1.0), shadow=((0, 0, 0, 255), (1, 1)), font=F_EB)
    c0 = ['아이템 팩', '커스텀', '채팅', '테크닉', '옵션', '게임 종료', '장비', '아이템', '마그', '에리어 맵', '퀘스트 보드', '단축 문구', '심볼 채팅', '길드 카드']
    c1 = ['심플 메일', '로그 창', '스테이터스', '아이템 교환', '인포 보드']
    for (cx0, cx1), texts in [((0, 97), c0), ((97, 194), c1)]:
        yb = rowbands(j.orig, cx0, cx1, bright(200))[:len(texts)]
        for (y0, y1), (t0, t1), t in zip(yb, mids(yb, 0, 256), texts):
            j.label((cx0, t0, cx1, t1), t, st, 'clear', 'c', colors=bright(200), erase_box=(cx0, t0, cx1, t1))
    d = j.result()
    # symbol chat / item info (left aligned)
    j = Job('TextureJapanese.gvm', 'f256_symbolsetumei_jpn', 'f256_symbolsetumei_jpn.GVP', d)
    texts = ['파츠 선택·이동', '세트', '페어 세트 ON', '색상 변경', '상하 반전', '좌우 반전', '페어 세트 OFF', '메세타',
             '장비 불가', '사용 불가', '필요 공격력', '필요 정신력', '필요 명중력', '필요 레벨']
    yb = [(1, 16), (17, 32), (33, 48), (49, 64), (65, 80), (81, 96), (97, 112), (114, 130), (134, 151), (153, 171), (173, 191), (193, 211), (213, 231), (234, 250)]
    st = dict(fill=WHITE, font=F_B)
    for (y0, y1), (t0, t1), t in zip(yb, [(a, b) for a, b in yb], texts):
        j.label((0, t0, 256, t1), t, st, 'clear', 'l', colors=bright(170), erase_box=(0, t0, 256, t1))
    d = j.result()
    # keyboard mode labels
    j = Job('TextureJapanese.gvm', 'f128_keyjpn', 'f128_keyjpn.GVP', d)
    yb = rowbands(j.orig, 0, 38, bright(150))
    texts = ['히라', '가타', '전A', '전#', '반A', '반#']
    st = dict(fill=WHITE, font=F_R)
    for (y0, y1), (t0, t1), t in zip(yb, mids(yb, 0, 112), texts):
        j.label((0, t0, 40, t1), t, st, 'clear', 'c', colors=bright(150), erase_box=(0, t0, 40, t1))
    d = j.result()
    # 決定 / 戻る : place each Korean syllable over each kanji
    j = Job('TextureJapanese.gvm', 'f064_wordmojitex_jpn', 'f064_wordmojitex_jpn.GVP', d)
    yb = rowbands(j.orig, 0, 64, bright(150))[:2]
    st = dict(fill=WHITE, font=F_R)
    for (y0, y1), (t0, t1), word in zip(yb, mids(yb, 0, yb[1][1] + 2), ['결정', '취소']):
        sub = j.orig.crop((0, y0, 64, y1))
        xb = texlib.bands(sub, lambda q: q[3] > 128 and sum(q[:3]) > 450, 'x', 3)
        core_all, _ = measure(j.orig, (0, y0, 64, y1), colors=bright(150))
        erase(j.img, (0, t0, 64, t1), 'clear')
        for (xa, xb_), ch in zip(xb, word):
            place(j.img, ch, (xa, core_all[1], xb_, core_all[3]), (xa - 3, xb_ + 3), st, 'c')
        j.changed.append((0, t0, 64, t1))
    d = j.result()
    return {'TextureJapanese.gvm': d}


ROWS = {'b256_cm_word01_j': [(1, 20), (23, 42), (45, 64), (66, 86), (88, 108), (111, 130), (132, 152)],
        'b256_cm_word02_j': [(1, 16), (19, 34), (37, 52), (54, 71), (72, 88), (91, 106), (108, 124), (128, 143), (145, 161), (162, 178), (179, 196), (197, 214), (217, 233)],
        'b256_cm_word03_j': [(0, 17), (22, 37), (41, 57), (61, 77), (82, 97), (101, 117), (122, 137), (142, 157)]}


def tex_ccconsole():
    data = None
    specs = {
        'b256_cm_word01_j': [['캐릭터 선택'], ['캐릭터 생성'], ['얼굴', '헤어', '의상'], ['피부색', '체형'], ['비율', '머리'], ['캐릭터 이름'], ['드레싱 룸', '랜덤']],
        'b256_cm_word02_j': [['캐릭터 선택'], ['캐릭터 생성'], ['얼굴', '헤어', '의상'], ['피부색', '체형'], ['비율', '머리'], ['캐릭터 이름'], ['드레싱 룸', '랜덤'],
                             ['결정', '타입', '섹션 ID'], ['결정', '플레이어1'], ['취소', '플레이어2'], ['뒤로', '플레이어3'], ['메뉴로', '플레이어4'], ['변경']],
        'b256_cm_word03_j': [['헌터', '레인저', '포스'], ['HUmar', 'HUnewearl'], ['HUcast'], ['HUcaseal'], ['RAmar', 'RAmarl'], ['RAcast', 'RAcaseal'], ['FOmar', 'FOmarl'], ['FOnewm', 'FOnewearl']],
    }
    # word x-ranges (from original layout, measured once): start..end of each katakana word
    words = {
        'b256_cm_word01_j': [[(0, 170)], [(0, 186)], [(0, 68), (70, 124), (126, 229)], [(0, 105), (107, 177)], [(0, 121), (123, 175)], [(0, 155)], [(0, 153), (155, 228)]],
        'b256_cm_word02_j': [[(0, 164)], [(0, 180)], [(0, 64), (66, 115), (118, 216)], [(0, 100), (102, 168)], [(0, 117), (120, 167)], [(0, 150)], [(0, 151), (153, 220)],
                             [(0, 33), (36, 86), (88, 193)], [(0, 34), (86, 176)], [(0, 83), (86, 180)], [(0, 64), (86, 180)], [(0, 82), (86, 180)], [(0, 67)]],
        'b256_cm_word03_j': [[(1, 71), (74, 161), (164, 234)], [(1, 88), (91, 197)], [(1, 123)], [(1, 142)], [(1, 70), (82, 169)], [(1, 105), (108, 231)], [(1, 89), (92, 180)], [(1, 127), (130, 235)]],
    }
    styles = {'b256_cm_word01_j': dict(fill=WHITE, outline=(BLACK, 1.3), font=F_H),
              'b256_cm_word02_j': dict(fill=WHITE, outline=((30, 30, 30, 255), 0.6), font=F_H),
              'b256_cm_word03_j': dict(fill=WHITE, outline=((30, 30, 30, 255), 0.6), font=F_H)}
    for tex, rows in specs.items():
        j = Job('ccconsole_j.GVM', tex, None, data)
        yb = ROWS[tex]
        cells = mids(yb[:len(rows)], 0, yb[len(rows) - 1][1] + 1)
        for (y0, y1), (t0, t1), texts, xs in zip(yb, cells, rows, words[tex]):
            for (x0, x1), t in zip(xs, texts):
                core, _ = measure(j.orig, (x0, y0, x1 + 2, y1), colors=bright(200))
                erase(j.img, (max(0, x0 - 2), t0, min(256, x1 + 3), t1), 'clear')
                st = styles[tex]
                if t.isascii():
                    # class names: keep Latin, same cap height as katakana
                    place(j.img, t, core, (x0, 255), dict(st, font=F_EB), 'l')
                else:
                    place(j.img, t, core, (x0, 255), st, 'l')
                j.changed.append((max(0, x0 - 2), t0, 256, t1))
        data = j.result()
    return {'ccconsole_j.GVM': data}


def apply_job_to(container, tex, fn, palette=None, base=None):
    j = Job(container, tex, palette, base)
    fn(j)
    return j.result()


def cyan_style(j, core):
    return dict(fill=(235, 250, 255, 255), outline=((25, 90, 200, 255), 1.0), glow=((40, 150, 255, 255), 2.5), font=F_H)


def f_ad(j):
    st = dict(fill=WHITE, outline=((15, 30, 80, 255), 1.4), glow=((60, 150, 255, 255), 1.5), font=F_H, glow_gain=1.0)
    for (y0, y1), t in [((36, 62), '온라인 게임'), ((68, 94), '오프라인 게임'), ((100, 126), '옵션'), ((131, 158), '홈페이지')]:
        core, _ = measure(j.orig, (30, y0, 226, y1), colors=bright(215, 200))
        j.label((14, y0, 242, y1), t, st, ('row', 6, 250), 'c', core=core, erase_box=(core[0] - 4, core[1] - 3, core[2] + 4, core[3] + 3))


def f_sel(rows, colon_x=200):
    def fn(j):
        for (y0, y1), t in rows:
            reg = (0, y0, colon_x if t.startswith(('에피소드', '게임 난이도', '게임 모드')) and t in ('에피소드', '게임 난이도', '게임 모드') else 256, y1)
            core, _ = measure(j.orig, reg, colors=bright(185, 0))
            st = dict(fill=(225, 245, 255, 255), outline=((20, 70, 170, 255), 1.2), glow=((30, 120, 255, 255), 2.2), font=F_H, glow_gain=1.3)
            j.label(reg, t, st, ('row', 2, reg[2] - 2), 'c', core=core, erase_box=(core[0] - 5, core[1] - 3, core[2] + 5, core[3] + 3))
    return fn


SEL_A = [((3, 28), '노멀'), ((29, 56), '하드'), ((57, 84), '베리 하드'), ((85, 112), '얼티밋'), ((113, 140), '에피소드1'),
         ((141, 168), '에피소드2'), ((169, 196), '싱글 모드'), ((197, 224), '멀티 모드'), ((225, 252), '에피소드')]
SEL_B = [((1, 28), '일반 모험'), ((29, 56), '배틀'), ((57, 84), '챌린지'), ((85, 112), '게임 모드 변경'), ((113, 140), '캐릭터 변경'),
         ((141, 168), '게임 종료'), ((169, 196), '게임 스타트'), ((197, 225), '게임 난이도'), ((226, 253), '게임 모드')]


def f_slot(j):
    for (y0, y1), t in [((2, 32), '슬롯 A'), ((33, 64), '슬롯 B')]:
        core, _ = measure(j.orig, (0, y0, 170, y1), colors=bright(200, 0))
        st = dict(fill=(230, 248, 255, 255), outline=((30, 90, 220, 255), 1.3), glow=((40, 120, 255, 255), 3.0), font=F_H, glow_gain=1.4)
        j.label((0, y0, 170, y1), t, st, 'black', 'c', core=core, erase_box=(0, y0, 170, y1))
    for (y0, y1), t, g in [((66, 88), '메인 캐릭터', (255, 110, 40)), ((90, 112), '임시 캐릭터', (40, 230, 220)), ((114, 136), '메인 캐릭터', (250, 220, 60))]:
        core, _ = measure(j.orig, (0, y0, 160, y1), colors=bright(200, 0))
        st = dict(fill=(255, 255, 250, 255), outline=(g + (255,), 0.6), glow=(g + (255,), 1.2), font=F_H, glow_gain=1.0)
        j.label((0, y0, 160, y1), t, st, 'black', 'l', core=core, erase_box=(0, y0, 160, y1))


def f_player_tex(j):
    glows = [(230, 60, 200), (40, 220, 200), (120, 220, 60), (60, 140, 255)]
    for i, ((y0, y1), g) in enumerate(zip([(3, 38), (40, 76), (78, 114), (116, 151)], glows)):
        core, _ = measure(j.orig, (8, y0, 175, y1), colors=bright(225, 128))
        st = dict(fill=WHITE, outline=(tuple(int(c * .7) for c in g) + (255,), 0.9), glow=(g + (255,), 1.0), font=F_H, glow_gain=0.7)
        j.label((4, y0, 178, y1), '플레이어%d' % (i + 1), st, ('row', 0, 179), 'c', core=core, erase_box=(core[0] - 4, core[1] - 3, core[2] + 4, core[3] + 3))
    core, _ = measure(j.orig, (8, 153, 175, 194), colors=bright(170, 128))
    st = dict(fill=(200, 255, 190, 255), outline=((60, 120, 50, 255), 1.0), glow=((90, 200, 80, 255), 1.5), font=F_H, glow_gain=1.0)
    j.label((4, 153, 178, 194), '이 동 중', st, ('row', 0, 179), 'c', core=core, erase_box=(core[0] - 4, core[1] - 3, core[2] + 4, core[3] + 3))


def f_player_ad(j):
    for i, (y0, y1) in enumerate([(1, 21), (23, 43), (45, 65), (67, 87)]):
        core, _ = measure(j.orig, (12, y0, 118, y1), colors=lambda a: (a[..., 0] > 200) & (a[..., 1] > 150))
        st = dict(fill=(255, 230, 90, 255), grad=((255, 245, 150), (255, 170, 20)), outline=((70, 30, 0, 255), 1.1), font=F_H)
        j.label((6, y0, 122, y1), '플레이어%d' % (i + 1), st, ('rowmask', 150, 3), 'c', core=core, erase_box=(core[0] - 6, core[1] - 3, core[2] + 6, core[3] + 3))


def f_player_prate(j):
    core, _ = measure(j.orig, (4, 112, 180, 152), colors=bright(150, 0))
    st = dict(fill=(230, 245, 205, 255), outline=((120, 150, 90, 255), 0.6), glow=((170, 200, 120, 255), 2.2), font=F_H, glow_gain=1.6)
    j.label((2, 112, 182, 152), '플레이어', st, ('inpaint', 40, 2), 'c', core=core, erase_box=(2, 112, 182, 152))


def f_mid(n):
    def fn(j):
        yb = rowbands(j.orig, 0, 512, bright(225, 0))
        texts = MID_A if n == 'a' else MID_B
        assert len(yb) >= len(texts), yb
        for (y0, y1), t in zip(yb, texts):
            reg = (0, y0 - 6, 512, y1 + 6)
            core, _ = measure(j.orig, (0, y0, 512, y1), colors=bright(225, 0))
            st = dict(fill=(255, 248, 232, 255), outline=((45, 18, 0, 255), 1.6), font=F_H, spacing=1.5)
            j.label(reg, t, st, ('rowmask', 150, 3), 'c', core=core, erase_box=(core[0] - 14, core[1] - 4, core[2] + 14, core[3] + 4))
    return fn


MID_A = ['캐릭터 선택', '에피소드 선택', '게임 난이도 선택', '옵션', '게임 모드 선택', '다이얼 중', 'TV 세팅', '시계 설정',
         '캐릭터 데이터 저장', '게임 모드 변경', '시리얼 넘버 설정', '액세스 키 설정']
MID_B = ['패스워드 설정', '메모리 카드 선택', '게임 설정 선택', '게임 설정/캐릭터 변경', '캐릭터 확인', '게임 인증 설정 확인', '패스워드 저장']


F_GAL7 = os.path.join(ROOT, 'work', 'fonts', 'Galmuri7.ttf')


def pixel_subtitle(can, core, text, n_orig, ink=(20, 20, 30, 255), rim=(250, 250, 250, 255)):
    """very small text: Galmuri bitmap glyphs (native size closest to original), same pitch as original katakana, 1px rim"""
    h = core[3] - core[1]
    fnt = ImageFont.truetype(F_GAL7, 8) if h <= 7 else ImageFont.truetype(F_GAL7.replace('Galmuri7', 'Galmuri9'), 10)
    pitch = (core[2] - core[0]) / n_orig
    units = [(ch, 0.5 if ch == ' ' else 1.0) for ch in text]
    total = sum(u for _, u in units) * pitch
    x = (core[0] + core[2]) / 2 - total / 2
    m = Image.new('L', can.size, 0); d = ImageDraw.Draw(m); d.fontmode = '1'
    for ch, u in units:
        if ch != ' ':
            bb = d.textbbox((0, 0), ch, font=fnt)
            gw = bb[2] - bb[0]; gh = bb[3] - bb[1]
            d.text((round(x + (pitch - gw) / 2 - bb[0]), round((core[1] + core[3]) / 2 - gh / 2 - bb[1])), ch, font=fnt, fill=255)
        x += pitch * u
    a = np.asarray(m) > 0
    r = cv2.dilate(a.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    c = np.asarray(can).copy()
    c[r & ~a] = rim; c[a] = ink
    can.paste(Image.fromarray(c), (0, 0))


def pair_subtitle(container, left, right, base, region, text, n_orig=14):
    """katakana subtitle spanning two 256px textures side by side: region in 512-wide coords"""
    data = base if base is not None else texlib.load_container(container)[0]
    tl, il = texlib.get_tex(data, left); tr, ir = texlib.get_tex(data, right)
    can = Image.new('RGBA', (il.width + ir.width, il.height)); can.paste(il, (0, 0)); can.paste(ir, (il.width, 0))
    orig = can.copy()
    core, _ = measure(orig, region, colors=lambda a: (a[..., 3] > 128) & ((a[..., 0] * .299 + a[..., 1] * .587 + a[..., 2] * .114) < 110))
    eb = (core[0] - 7, core[1] - 2, core[2] + 7, core[3] + 2)
    a0 = np.asarray(orig)
    # erase: inpaint ink + white rim (all pixels in band that are very dark or very bright)
    sub = a0[eb[1]:eb[3], eb[0]:eb[2]].astype(np.float32)
    L = sub[..., 0] * .299 + sub[..., 1] * .587 + sub[..., 2] * .114
    mk = ((L < 120) | (L > 225)).astype(np.uint8) * 255
    mk = cv2.dilate(mk, np.ones((3, 3), np.uint8))
    full = np.zeros(a0.shape[:2], np.uint8); full[eb[1]:eb[3], eb[0]:eb[2]] = mk
    rgb = cv2.inpaint(np.ascontiguousarray(a0[..., :3]), full, 3, cv2.INPAINT_TELEA)
    al = cv2.inpaint(np.ascontiguousarray(a0[..., 3]), full, 3, cv2.INPAINT_TELEA)
    c = a0.copy(); c[..., :3] = np.where(full[..., None] > 0, rgb, a0[..., :3]); c[..., 3] = np.where(full > 0, al, a0[..., 3])
    can = Image.fromarray(c)
    pixel_subtitle(can, core, text, n_orig)
    nl = can.crop((0, 0, il.width, il.height)); nr = can.crop((il.width, 0, can.width, il.height))
    box = (eb[0] - 4, eb[1] - 4, eb[2] + 4, eb[3] + 4)
    for t, im, off in [(tl, nl, 0), (tr, nr, il.width)]:
        lb = (box[0] - off, box[1], box[2] - off, box[3])
        def changed(sx, sy, lb=lb):
            return sx + 4 > lb[0] and sx < lb[2] and sy + 4 > lb[1] and sy < lb[3]
        raw = texlib.encode_like(t, data, im, None, changed)
        data = texlib.replace_pixels(data, t, raw)
    return data


def pair_caption(container, left, right, base, cx, cy, text, behind=True):
    """small Korean caption under the logo (original untouched): Galmuri9, dark ink + white rim.
    behind=True: only drawn into transparent pixels so logo/ring stay on top."""
    data = base if base is not None else texlib.load_container(container)[0]
    tl, il = texlib.get_tex(data, left); tr, ir = texlib.get_tex(data, right)
    can = Image.new('RGBA', (il.width + ir.width, il.height)); can.paste(il, (0, 0)); can.paste(ir, (il.width, 0))
    fnt = ImageFont.truetype(F_GAL7.replace('Galmuri7', 'Galmuri9'), 10)
    m = Image.new('L', can.size, 0); d = ImageDraw.Draw(m); d.fontmode = '1'
    bb = d.textbbox((0, 0), text, font=fnt)
    x0 = round(cx - (bb[2] - bb[0]) / 2 - bb[0]); y0 = round(cy - (bb[3] - bb[1]) / 2 - bb[1])
    d.text((x0, y0), text, font=fnt, fill=255)
    ink = np.asarray(m) > 0
    rim = (cv2.dilate(ink.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & ~ink
    c = np.asarray(can).copy()
    free = c[..., 3] < 40 if behind else np.ones(ink.shape, bool)
    c[rim & free] = (250, 250, 250, 255)
    c[ink & free] = (20, 20, 30, 255)
    can = Image.fromarray(c)
    nl = can.crop((0, 0, il.width, il.height)); nr = can.crop((il.width, 0, can.width, il.height))
    box = (x0 + bb[0] - 4, y0 + bb[1] - 4, x0 + bb[2] + 4, y0 + bb[3] + 4)
    for t, im, off in [(tl, nl, 0), (tr, nr, il.width)]:
        lb = (box[0] - off, box[1], box[2] - off, box[3])
        def changed(sx, sy, lb=lb):
            return sx + 4 > lb[0] and sx < lb[2] and sy + 4 > lb[1] and sy < lb[3]
        raw = texlib.encode_like(t, data, im, None, changed)
        data = texlib.replace_pixels(data, t, raw)
    return data


def find_subtitle_region(container, left, right):
    data = texlib.load_container(container)[0]
    _, il = texlib.get_tex(data, left); _, ir = texlib.get_tex(data, right)
    return data, il, ir


def yobi(j):
    core, _ = measure(j.orig, (60, 90, 200, 160), colors=bright(215, 0))
    st = dict(fill=(250, 250, 250, 255), font=F_R)
    j.label((60, 90, 200, 160), '예비', st, ('inpaint', 150, 2), 'c', core=core, erase_box=(core[0] - 3, core[1] - 3, core[2] + 3, core[3] + 3))


# subtitle boxes (512-wide pair coords), measured from originals
SUB = {
    'Title': (90, 180, 450, 200),
    'ed0204': (120, 120, 470, 134),
}


def build_all():
    out = {}
    out.update(tex_japanese())
    out.update(tex_ccconsole())
    for c in ['Title.prs', 'Title_trial.prs', 'f256_ad.prs', 'title2.GVM']:
        d = apply_job_to(c, 'f256_ad', f_ad)
        if c.startswith('Title'):
            d = pair_caption(c, 'f256_psotitle', 'f256_psotitle02', d, 261, 237, '판타지 스타 온라인')
        out[c] = texlib.pack_container(c, d)
    out['f128_player_ad.prs'] = texlib.pack_container('f128_player_ad.prs', apply_job_to('f128_player_ad.prs', 'f128_player_ad', f_player_ad))
    out['f256_player_tex.prs'] = texlib.pack_container('f256_player_tex.prs', apply_job_to('f256_player_tex.prs', 'f256_player_tex', f_player_tex))
    out['f256_player_prate.prs'] = texlib.pack_container('f256_player_prate.prs', apply_job_to('f256_player_prate.prs', 'f256_player_prate', f_player_prate))
    d = apply_job_to('f256_selectgamen_a.prs', 'f256_selectgamen_a', f_sel(SEL_A))
    d = apply_job_to('f256_selectgamen_a.prs', 'f256_selectgamen_b', f_sel(SEL_B), base=d)
    out['f256_selectgamen_a.prs'] = texlib.pack_container('f256_selectgamen_a.prs', d)
    out['f256_slot.prs'] = texlib.pack_container('f256_slot.prs', apply_job_to('f256_slot.prs', 'f256_slot', f_slot))
    d = apply_job_to('f512_midashi.prs', 'f512_midashi', f_mid('a'))
    d = apply_job_to('f512_midashi.prs', 'f512_midashi_b', f_mid('b'), base=d)
    out['f512_midashi.prs'] = texlib.pack_container('f512_midashi.prs', d)
    d = texlib.load_container('ending.gvm')[0]
    d = pair_caption('ending.gvm', 'pso_ed02', 'pso_ed04', d, 326, 165, '판타지 스타 온라인', behind=False)
    d = pair_caption('ending.gvm', 'pso_ed202', 'pso_ed204', d, 321, 177, '판타지 스타 온라인', behind=False)
    out['ending.gvm'] = d
    d = apply_job_to('obj_lobby_main.GVM', 'hh256_lo_yobitex_01', yobi)
    d = apply_job_to('obj_lobby_main.GVM', 'hh256_lo_yobitex_02', yobi, base=d)
    out['obj_lobby_main.GVM'] = d
    return out


def preview(outdir):
    import prs
    os.makedirs(outdir, exist_ok=True)
    res = build_all()
    for name, data in res.items():
        u = prs.decompress(data) if name.endswith('.prs') else data
        for n, t in gvr.gvm_entries(u):
            pal = None
            if os.path.exists(E + n + '.GVP'):
                pal = gvr.load_gvp(open(E + n + '.GVP', 'rb').read())
            try:
                im = gvr.decode(u, t, pal)
            except Exception:
                continue
            bg = Image.new('RGBA', im.size, (40, 70, 120, 255)); bg.alpha_composite(im)
            bg.convert('RGB').save(os.path.join(outdir, '%s__%s.png' % (name.split('.')[0], n)))
    return res


if __name__ == '__main__':
    preview(os.path.join(ROOT, 'work', 'texprev'))
