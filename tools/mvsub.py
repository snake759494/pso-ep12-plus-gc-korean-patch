"""Korean captions for opening movies (raw MPEG-1 ES .sfd).
psogc_j.sfd : replace burned-in Japanese captions (erase + redraw at measured line positions/height, same timing)
both        : small Korean subtitle under the end logo (logo itself untouched)
usage: python mvsub.py psogc_j|psogc_j2 out.sfd [preview_frame ...]
"""
import subprocess, sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
FF = r"C:\Users\Jay\AppData\Local\Programs\Python\Python313\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe"
SERIF = os.path.join(ROOT, 'SeoulHangangEB.ttf')
GOTHIC = os.path.join(ROOT, 'NanumSquareNeo-dEb.ttf')
W, H = 640, 480
SS = 4

# cue: ref frame (hold), in0, in1 (full), out0, out1 (gone), lines
CUES = {'psogc_j': [
    (1000, 870, 914, 1044, 1044, ['「파이오니아 계획」…그것은,', '어머니 대지의 쇠퇴로 인해 불가피해진', '대규모 이민 계획이다.']),
    (1300, 1208, 1256, 1356, 1404, ['무인 탐사기가 발견한', '행성 「라그올」에 초장거리 행성간 항행용', '이민선 「파이오니아 1」이 도착했다.']),
    (1450, 1356, 1404, 1521, 1532, ['이민단은 조사를 실시해 안전을 확인하고,', '본격적으로 거주를 위한 개발을 시작했다.', '주변 지역의 환경을 정비하고, 생활의 거점이 될', '「센트럴 돔」 건설에 착수했다.']),
    (1700, 1650, 1676, 1778, 1778, ['…그리고 7년 후.']),
    (2350, 2250, 2294, 2405, 2405, ['「파이오니아 1」의 초빙을 받아,', '본격적인 제2 이민선 「파이오니아 2」가', '행성 「라그올」을 찾는다.']),
    (3380, 3280, 3318, 3408, 3444, ['위성 궤도에 「파이오니아 2」가 도착해', '「센트럴 돔」과 통신 회선을 열기 직전,', '행성 표면에서 대폭발이 발생했다.', '「센트럴 돔」과의 통신은 두절되었다.']),
    (3480, 3408, 3444, 3509, 3524, ['대체 행성 「라그올」에', '무슨 일이 일어난 것일까…']),
], 'psogc_j2': []}

# end logo subtitle: frames, fade, y centre at ref, zoom keyframes (frame, scale)
LOGO = {'psogc_j': dict(f0=4225, f1=4392, fin=(4225, 4240), fout=(4340, 4392), y=374, h=15, zoom=[(4225, 0.92), (4337, 1.0), (4400, 1.0)], flash=(4205, 4226)),
        'psogc_j2': dict(f0=4175, f1=4404, fin=(4175, 4192), fout=(4386, 4404), y=352, h=15, zoom=[(4175, 1.0), (4404, 1.0)], flash=(4280, 4292))}


def read_frames(path):
    p = subprocess.Popen([FF, '-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3).copy()


def frame_at(path, n):
    for i, f in enumerate(read_frames(path)):
        if i == n:
            return f


def line_geom(frame):
    g = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
    m = g > 110
    rows = np.nonzero(m[100:400].sum(1) >= 2)[0] + 100
    grp = []; s = p = rows[0]
    for r in rows[1:]:
        if r > p + 2:
            grp.append((s, p + 1)); s = r
        p = r
    grp.append((s, p + 1))
    out = []
    for y0, y1 in grp:
        cols = np.nonzero(m[y0:y1].any(0))[0]
        out.append((int(y0), int(y1), int(cols.min()), int(cols.max()) + 1))
    return out


def render_line(text, glyph_h, font, shadow=True):
    """RGBA image; hangul glyph height == glyph_h"""
    px = glyph_h * SS * 1.3
    for _ in range(3):
        f = ImageFont.truetype(font, int(px))
        bb = ImageDraw.Draw(Image.new('L', (8, 8))).textbbox((0, 0), '한', font=f)
        px = px * glyph_h * SS / (bb[3] - bb[1])
    f = ImageFont.truetype(font, int(px))
    bb0 = ImageDraw.Draw(Image.new('L', (8, 8))).textbbox((0, 0), '한', font=f)
    tb = ImageDraw.Draw(Image.new('L', (8, 8))).textbbox((0, 0), text, font=f)
    m = 6 * SS
    im = Image.new('RGBA', (tb[2] - tb[0] + 2 * m, (bb0[3] - bb0[1]) + 2 * m + int(px * 0.4)), (0, 0, 0, 0))
    org = (m - tb[0], m - bb0[1])
    if shadow:
        sh = Image.new('L', im.size, 0)
        ImageDraw.Draw(sh).text(org, text, font=f, fill=200, stroke_width=SS)
        sh = sh.filter(ImageFilter.GaussianBlur(SS * 1.2))
        im.paste((0, 0, 0, 255), (0, 0), sh)
    ImageDraw.Draw(im).text(org, text, font=f, fill=(255, 255, 255, 255))
    sm = im.resize((round(im.width / SS), round(im.height / SS)), Image.LANCZOS)
    return sm, m / SS  # top of hangul at y=m/SS


def ramp(f, a, b, up=True):
    if b <= a:
        return 1.0 if (f >= a) == up else 0.0
    t = min(1, max(0, (f - a) / (b - a)))
    return t if up else 1 - t


def build_overlays(src, cues):
    """per cue: (cue, list of (sprite, x, y), erase box)"""
    want = {c[0] for c in cues}
    refs = {}
    for i, fr in enumerate(read_frames(src)):
        if i in want:
            refs[i] = fr
        if len(refs) == len(want):
            break
    res = []
    for c in cues:
        geom = line_geom(refs[c[0]])
        lines = c[5]
        assert len(geom) == len(lines), (c[0], geom)
        sprites = []
        for (y0, y1, x0, x1), t in zip(geom, lines):
            gh = round((y1 - y0) * 0.86)
            sp, top = render_line(t, gh, SERIF)
            if sp.width > W - 40:
                sp = sp.resize((W - 40, sp.height), Image.LANCZOS)
            cy = (y0 + y1) / 2
            sprites.append((sp, round(W / 2 - sp.width / 2), round(cy - gh / 2 - top)))
        box = (min(g[2] for g in geom) - 14, min(g[0] for g in geom) - 10, max(g[3] for g in geom) + 14, max(g[1] for g in geom) + 10)
        res.append((c, sprites, box))
    return res


def composite(fr, sprite, x, y, alpha):
    if alpha <= 0:
        return
    sp = np.asarray(sprite).astype(np.float32)
    h, w = sp.shape[:2]
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    s = sp[y0 - y:y1 - y, x0 - x:x1 - x]
    a = s[..., 3:4] / 255 * alpha
    reg = fr[y0:y1, x0:x1].astype(np.float32)
    fr[y0:y1, x0:x1] = (reg * (1 - a) + s[..., :3] * a).astype(np.uint8)


def erase_text(fr, box):
    x0, y0, x1, y1 = [int(v) for v in box]
    x0 = max(0, x0); y0 = max(0, y0); x1 = min(W, x1); y1 = min(H, y1)
    g = cv2.cvtColor(fr, cv2.COLOR_RGB2GRAY)
    sub = g[y0:y1, x0:x1]
    bg = np.median(sub)
    m = (sub.astype(int) > bg + 28).astype(np.uint8)
    m = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=2)
    full = np.zeros((H, W), np.uint8); full[y0:y1, x0:x1] = m * 255
    if full.any():
        fr[:] = cv2.inpaint(fr, full, 3, cv2.INPAINT_TELEA)


def process(name, out, preview=None):
    src = os.path.join(ROOT, 'work', 'ext', 'files', name + '.sfd')
    ovs = build_overlays(src, CUES[name])
    L = LOGO[name]
    lsp, ltop = render_line('판타지 스타 온라인', L['h'], GOTHIC)
    enc = None
    if out:
        enc = subprocess.Popen([FF, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '640x480', '-r', '30000/1001', '-i', '-',
                                '-vf', 'setsar=200/219', '-c:v', 'mpeg1video', '-b:v', os.environ.get('MVBR', '4800k'), '-maxrate', '7000k', '-bufsize', '1572864',
                                '-g', '15', '-bf', '2', '-qmin', '2', '-mbd', 'rd', '-trellis', '2', '-f', 'mpeg1video', out], stdin=subprocess.PIPE)
    for i, fr in enumerate(read_frames(src)):
        for c, sprites, box in ovs:
            _, a0, a1, b0, b1, _ = c
            if a0 <= i < max(b1, b0 + 1):
                erase_text(fr, box)
        for c, sprites, box in ovs:
            _, a0, a1, b0, b1, _ = c
            if a0 <= i < max(b1, b0 + 1):
                al = ramp(i, a0, a1) * (ramp(i, b0, b1, False) if b1 > b0 else 1.0)
                for sp, x, y in sprites:
                    composite(fr, sp, x, y, al)
        if L['f0'] <= i < L['f1'] and not (L['flash'][0] <= i < L['flash'][1]):
            al = ramp(i, *L['fin']) * ramp(i, *L['fout'], up=False)
            zk = L['zoom']
            s = np.interp(i, [z[0] for z in zk], [z[1] for z in zk])
            sp = lsp.resize((max(1, round(lsp.width * s)), max(1, round(lsp.height * s))), Image.LANCZOS) if s != 1 else lsp
            y = 240 + (L['y'] - 240) * s
            composite(fr, sp, round(W / 2 - sp.width / 2), round(y - L['h'] * s / 2 - ltop * s), al)
        if preview and i in preview:
            Image.fromarray(fr).save(os.path.join(ROOT, 'work', 'mv', 'p_%s_%d.png' % (name, i)))
        if enc:
            enc.stdin.write(fr.tobytes())
    if enc:
        enc.stdin.close(); enc.wait()


if __name__ == '__main__':
    name, out = sys.argv[1], sys.argv[2]
    pv = [int(x) for x in sys.argv[3:]]
    process(name, None if out == '-' else out, set(pv))
# NOTE: after encoding, append original Sofdec trailer (000001b7 + "SFV..." + 000001b7):
#   the game waits for the sequence end code to finish the movie.
