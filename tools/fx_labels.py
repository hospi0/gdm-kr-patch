"""전투 말풍선·봉인 표시 그림 한글화 — BBG 넷째 구역 셋째 묶음(풀린 39,888B, 뮤지엄·본편 공통). 빈 판(위아래·좌우 대칭 테두리)부터 만들고 글자를 얹는다."""
import sys, os
from PIL import Image, ImageDraw, ImageFont
GAL = 'C:/claude/utils/font/Galmuri-v2.40.3/'
W = 64
def get(d, a, h): return [[(d[a + y * 32 + x // 2] >> (0 if x & 1 else 4)) & 15 for x in range(W)] for y in range(h)]
def put(d, a, px):
    for y, r in enumerate(px):
        for x in range(0, W, 2): d[a + y * 32 + x // 2] = r[x] << 4 | r[x + 1]
def row(px, y, edge, fill):
    """바깥 0 은 그대로 두고 안쪽을 edge(왼쪽 → 거울로 오른쪽) + fill 로"""
    n = [x for x in range(W) if px[y][x]]; l, r = n[0], n[-1]; e = [int(c, 16) for c in edge]
    for x in range(l, r + 1): px[y][x] = fill
    for i, v in enumerate(e): px[y][l + i] = v; px[y][r - i] = v
def plate(px, kind):
    if kind == 'cancel':
        E = {11: '8abccef', 12: 'abccef', 13: '8acceef', 14: '8abceff', 15: '8acceef', 16: 'abccef', 17: '8abccef'}; f = 15
    elif kind == 'counter':
        E = {11: '77889abb', 12: '778899bcb', 13: '6788899acb', 14: '677899aabb', 15: '6788899acb', 16: '778899bcb', 17: '77889abb'}; f = 11
    else:
        E = {1: '99987', 2: '9998776', 3: '99987766', 4: '99877665'}; E.update({y: '9976655' for y in range(5, 12)}); E.update({12: E[4], 13: E[3], 14: E[2], 15: E[1]}); f = 5
    for y, e in E.items(): row(px, y, e, {1: 7, 15: 7, 2: 6, 14: 6}.get(y, f) if kind == 'seal' else f)
    return px
def mask(text, font, size, gap, h, ss=8, squash=1.0):
    """잉크 농도 0~1 (화소 글꼴은 ss=1)"""
    f = ImageFont.truetype(font, size * ss); G = []
    for c in text:
        im = Image.new('L', (size * ss * 2, size * ss * 2)); d = ImageDraw.Draw(im); d.fontmode = '1' if ss == 1 else 'L'; d.text((size * ss // 2, size * ss // 3), c, font=f, fill=255); b = im.getbbox(); G.append((im, b))
    t = min(b[1] for i, b in G); u = max(b[3] for i, b in G); w = sum(b[2] - b[0] for i, b in G) + gap * ss * (len(text) - 1)
    o = Image.new('L', (w, u - t)); x = 0
    for i, b in G: o.paste(i.crop((b[0], t, b[2], u)), (x, 0)); x += b[2] - b[0] + gap * ss
    if ss > 1: o = o.resize((max(1, round(o.width / ss * squash)), max(1, round(o.height / ss))), Image.LANCZOS)
    return [[o.getpixel((x, y)) / 255 for x in range(o.width)] for y in range(o.height)]
def place(px, m, ramp, h, halo=None):
    """ramp = 농도 낮음→높음 색 번호, halo = 둘레 1칸 색"""
    mh, mw = len(m), len(m[0]); x0 = (W - mw) // 2; y0 = (h - mh) // 2; q = lambda x, y: m[y][x] if 0 <= x < mw and 0 <= y < mh else 0
    if halo is not None:
        for y in range(-1, mh + 1):
            for x in range(-1, mw + 1):
                if max(q(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)) > .45 and px[y0 + y][x0 + x] > (10 if halo == 15 else 0): px[y0 + y][x0 + x] = halo
    for y in range(mh):
        for x in range(mw):
            v = m[y][x]
            if v > .18: px[y0 + y][x0 + x] = ramp[min(len(ramp) - 1, int(v * len(ramp)))]
    return px
LABEL = [(0x5880, 29, 'cancel', '캔슬'), (0x6FD8, 29, 'counter', '카운터'), (0x8AE8, 17, 'seal', '마봉인'), (0x8D08, 17, 'seal', '기술봉인')]
MB = 'C:/Windows/Fonts/malgunbd.ttf'
def draw(d, style=0):
    d = bytearray(d)
    for a, h, k, t in LABEL:
        px = plate(get(d, a, h), k)
        if k == 'seal':
            m = mask(t, GAL + 'Galmuri9.ttf', 10, 1 if len(t) == 4 else 2, h, 1) if style == 0 else mask(t, MB, 12, 1, h, 8)
            px = place(px, m, [14] if style == 0 else [13, 14, 14, 15, 15], h, 1)
        else:
            m = mask(t, 'C:/Windows/Fonts/malgun.ttf', 15, 1, h, 8) if k == 'cancel' else mask(t, MB, 13, 1, h, 8)
            px = place(px, m, [12, 10, 7, 6, 6], h, 15) if k == 'cancel' else place(px, m, [9, 11, 13, 15, 15], h, 6)
        put(d, a, px)
    return bytes(d)
P = [(50, 50, 80), (0, 64, 248), (0, 104, 248), (0, 144, 248), (0, 184, 248), (0, 224, 248), (248, 0, 0), (248, 40, 0), (248, 80, 0), (248, 120, 0), (248, 160, 0), (248, 200, 0), (248, 248, 0), (248, 248, 80), (248, 248, 160), (248, 248, 248)]
def sheet(ds, fn, z=6):
    im = Image.new('RGB', (4 * 68, len(ds) * 33), P[0])
    for j, d in enumerate(ds):
        for i, (a, h, k, t) in enumerate(LABEL):
            for y, r in enumerate(get(d, a, h)):
                for x, v in enumerate(r): im.putpixel((i * 68 + 2 + x, j * 33 + 2 + y), P[v])
    im.resize((im.width * z, im.height * z), 0).save(fn)
if __name__ == '__main__':
    o = open('work/cc/BBG_17418.bin', 'rb').read(); os.makedirs('미리보기', exist_ok=True); sheet([o, draw(o)], '미리보기/전투_말풍선.png')
