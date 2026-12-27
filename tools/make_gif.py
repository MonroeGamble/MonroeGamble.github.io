"""Draws the ownership map as GIFs (plus stills of the last year) from data/flynn.json.

Two layouts: flynn-map (wide) and flynn-map-phone (larger text). The brand icons and their
counts are part of the picture, so the numbers always match the circles.

data/flynn.json holds location coordinates and stays off GitHub; the GIF and
data/flynn-counts.json (yearly totals only) are what the public site uses.
Needs Pillow and numpy. Run after tools/build_network.py:
  python -I tools/make_gif.py
"""
import io, json, math, os, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
path = lambda *p: os.path.join(ROOT, *p)
D = json.load(open(path('data/flynn.json'), encoding='utf-8'))
STATES = json.load(open(path('data/states.json')))
JS = open(path('assets/network-map.js'), encoding='utf-8').read()
COLORS = dict((a or b, c) for a, b, c in re.findall(r"(?:\"([^\"]+)\"|'([^']+)'): '(#[0-9A-F]{6})'", JS))
ICONS = dict((a or b, c) for a, b, c in re.findall(r"(?:\"([^\"]+)\"|'([^']+)'): '([a-z0-9-]+)'", JS))
PAPER, LINE, INK_1, INK_2 = '#FFFFFF', '#B4BDC9', '#1A202C', '#64748B'   # white ground, slate state lines
W, OY, SS = 1000, 16, 2
# sizes in map units: panel baseline, year/total/label type, bars, and the icon grid
WIDE = dict(name='flynn-map', H=898, out=1000, base=722, year=74, total=40, small=27, tx=216, bars=(408, 50, 8, 84), cols=4, top=752, row=70, icon=50, label=19)
PHONE = dict(name='flynn-map-phone', H=1366, out=760, base=770, year=128, total=70, small=46, tx=362, bars=(630, 30, 7, 130), cols=2, top=812, row=136, icon=100, label=45)
STEP_MS, PER_YEAR, REST = 40, 30, 3000                                    # one steady pace; the only rest is at the end
Y0, Y1 = D['years']
rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
mix = lambda a, b, t: tuple(round(x + (y - x) * t) for x, y in zip(a, b))
clamp = lambda v: max(0, min(1, v))
INK = [rgb(COLORS[b]) for b in D['brands']]

def font(size, weight):
    f = ImageFont.truetype(path('tools/overpass.ttf'), size * SS); f.set_variation_by_axes([weight]); return f
# new locations spread outward from the middle of each brand's additions, as in network-map.js
sites = [dict(b=s[0], x=s[1], y=s[2] + OY, a=s[3], z=s[4]) for s in D['sites']]
groups = {}
for s in sites: groups.setdefault((s['b'], s['a']), []).append(s)
for g in groups.values():
    cx, cy = (sum(s[k] for s in g) / len(g) for k in 'xy')
    far = max(1, *(math.hypot(s['x'] - cx, s['y'] - cy) for s in g))
    for i, s in enumerate(g):
        s['in'] = .6 * math.hypot(s['x'] - cx, s['y'] - cy) / far + (i * 37 % 10) / 100
        s['out'] = (i * 53 % 70) / 100

ease = lambda t: t * t * (3 - 2 * t)
def amount(s, t):
    """Size of a circle, 0 to 1, at time t. Changes for year y are spread over y to y + 1, so the
    map is always moving, and each year's list is complete just as the next year starts."""
    return ease(clamp((t - s['a'] - s['in']) / .3)) - ease(clamp((t - s['z'] - 1 - s['out']) / .3))

OUTLINES = [[tuple(float(v) * SS + (OY * SS if i else 0) for i, v in enumerate(q.split(' '))) for q in ring.split('L')]
            for part in STATES for ring in part.strip('MZ').split('ZM')]

class Layout:
    def __init__(self, o):
        self.__dict__.update(o); self.size = (o['out'], round(o['H'] * o['out'] / W)); self.k = o['out'] / W
        self.fy, self.ft, self.fs = font(self.year, 800), font(self.total, 800), font(self.small, 500)
        self.fb, self.fn = font(self.label, 700), font(self.label, 500)
        self.map = Image.new('RGB', (W * SS, self.H * SS), PAPER); d = ImageDraw.Draw(self.map)
        for pts in OUTLINES: d.line(pts + pts[:1], fill=LINE, width=round(SS * (1 if self.k == 1 else 1.6)))
        self.blank = self.map.resize(self.size, Image.LANCZOS)
        # icons ringed in the brand color; the pale version is for brands not yet owned
        self.icons = []
        for b, ink in zip(D['brands'], INK):
            n = round(self.icon * self.k) * 4; im = Image.new('RGB', (n, n), PAPER); d = ImageDraw.Draw(im); w = round(n * .07)
            d.ellipse((0, 0, n - 1, n - 1), fill=ink)
            face = Image.open(path('assets/img/brands', ICONS[b] + '.png')).convert('RGB').resize((n - 2 * w, n - 2 * w), Image.LANCZOS)
            mask = Image.new('L', face.size, 0); ImageDraw.Draw(mask).ellipse((0, 0, *(v - 1 for v in face.size)), fill=255)
            im.paste(face, (w, w), mask); im = im.resize((n // 4, n // 4), Image.LANCZOS)
            self.icons.append((Image.blend(im, Image.new('RGB', im.size, PAPER), .7), im))
        # fixed palette: brand colors and their fades to white first, then colors for the icons
        pal = [rgb(c) for c in (PAPER, LINE, INK_1, INK_2)] + [mix(rgb(PAPER), rgb(c), t) for c in (LINE, INK_1, INK_2) for t in (.2, .4, .6, .8)]
        for c in INK: pal += [mix(rgb(PAPER), c, t) for t in (.15, .3, .5, .7, .85, 1)]
        pal = list(dict.fromkeys(pal))
        strip = Image.new('RGB', (len(INK) * self.icons[0][1].width, 2 * self.icons[0][1].height), PAPER)
        for i, pair in enumerate(self.icons):
            for j, im in enumerate(pair): strip.paste(im, (i * im.width, j * im.height))
        q = strip.quantize(255 - len(pal), dither=Image.Dither.NONE).getpalette()
        near = lambda c: min(sum((x - y) ** 2 for x, y in zip(c, o)) for o in pal[:4]) < 300        # keep the ground pure white
        pal += [c for c in (tuple(q[i:i + 3]) for i in range(0, len(q), 3)) if not near(c)]
        self.pal = Image.new('P', (1, 1)); self.pal.putpalette([v for c in pal[:255] for v in c])

def frame(L, t):
    year = min(int(t), Y1); p = t - year
    im = L.map.copy(); d = ImageDraw.Draw(im)
    def dot(x, y, r, fill):                                                # white rim keeps neighbors apart
        r *= SS; x *= SS; y = (y) * SS; w = .7 * SS
        d.ellipse((x - r - w, y - r - w, x + r + w, y + r + w), fill=PAPER); d.ellipse((x - r, y - r, x + r, y + r), fill=fill)
    for s in sites:
        a = amount(s, t)
        if a > 0: dot(s['x'], s['y'], (3.2 if L.k == 1 else 3.9) * (a if t > s['z'] + 1 else a * (1 + 1.1 * (1 - a))), INK[s['b']])
    if year == Y1:
        q = ease(clamp((p - .6) / .4))
        for b, x, y, _ in D['planned']:
            r = 5 * SS * q; x, y = x * SS, (y + OY) * SS
            if q: d.ellipse((x - r, y - r, x + r, y + r), fill=PAPER, outline=INK[b], width=2 * SS)
    # counts slide from last year's totals to this year's
    i = year - Y0
    old = D['counts'][i - 1] if i else [0] * len(INK)
    n = [o + (v - o) * p for o, v in zip(old, D['counts'][i])]
    base_y = L.base
    d.text((14 * SS, base_y * SS), str(year), font=L.fy, fill=INK_1, anchor='ls')
    d.text((L.tx * SS, (base_y - L.small * 1.12) * SS), f'{round(sum(n)):,}', font=L.ft, fill=INK_1, anchor='ls')
    d.text((L.tx * SS, base_y * SS), 'locations', font=L.fs, fill=INK_2, anchor='ls')
    peak = max(map(sum, D['counts'])); x0, bw, gap, tall = L.bars
    for j, c in enumerate(D['counts']):
        x = x0 + j * (bw + gap); top = base_y
        d.rectangle((x * SS, base_y * SS, (x + bw) * SS, (base_y + 2) * SS), fill=LINE)
        if j > i: continue
        grow = p if j == i else 1; faded = .5 * (min(1, p * 2) if j == i - 1 else 1) if j < i else 0
        for b, v in enumerate(c):
            h = v / peak * tall * grow
            if h: d.rectangle((x * SS, (top - h) * SS, (x + bw) * SS - 1, max(top - h, top - 1 / SS) * SS), fill=mix(INK[b], rgb(PAPER), faded)); top -= h
    cells = []
    for b, v in enumerate(n):
        x = 14 + (b % L.cols) * (W - 14) / L.cols; y = L.top + b // L.cols * L.row
        shown = min(1, v)                                                  # 0 until the brand arrives
        text = f'{round(v):,}'
        planned = sum(1 for q in D['planned'] if q[0] == b)
        if planned and t >= Y1 + 1: text += f' open, {planned} signed'
        tx = x + L.icon * 1.22; mid = y + L.icon / 2
        d.text((tx * SS, (mid - L.label * .1) * SS), D['brands'][b], font=L.fb, fill=mix(rgb(PAPER), rgb(INK_1), .4 + .6 * shown), anchor='ls')
        d.text((tx * SS, (mid + L.label * .95) * SS), text, font=L.fn, fill=mix(rgb(PAPER), rgb(INK_2), .4 + .6 * shown), anchor='ls')
        cells.append((L.icons[b][round(v) >= 1], (round(x * L.k), round(y * L.k))))
    im = im.resize(L.size, Image.LANCZOS)
    for icon, at in cells: im.paste(icon, at)
    return im

LAYOUTS = {}
def draw(job):
    name, t, fade = job
    if name not in LAYOUTS: LAYOUTS[name] = Layout(WIDE if name == WIDE['name'] else PHONE)
    L = LAYOUTS[name]; im = frame(L, t)
    if fade: im = Image.blend(im, L.blank, fade)                           # fade out before looping
    return im.quantize(palette=L.pal, dither=Image.Dither.NONE)

def image_block(im):
    """The image part (descriptor and data) of a one-frame GIF of im."""
    f = io.BytesIO(); im.save(f, 'GIF', interlace=0, optimize=False); b = f.getvalue()
    i = 13 + (3 << (b[10] & 7) + 1 if b[10] & 128 else 0)
    while b[i] == 0x21:                                                    # skip extensions
        i += 2
        while b[i]: i += b[i] + 1
        i += 1
    return b[i:-1]

def write_gif(file, frames, ms):
    """Each frame stores only the pixels that changed; index 255 is transparent."""
    pal = (frames[0].getpalette() + [0] * 768)[:768]
    w, h = frames[0].size; out = [b'GIF89a', w.to_bytes(2, 'little'), h.to_bytes(2, 'little'), b'\xf7\0\0', bytes(pal),
                                  b'\x21\xff\x0bNETSCAPE2.0\x03\x01\0\0\0']
    prev = None
    for im, t in zip(frames, ms):
        a = np.asarray(im).copy(); x = y = 0; full = a
        if prev is not None:
            diff = a != prev
            ys, xs = np.flatnonzero(diff.any(1)), np.flatnonzero(diff.any(0))
            y0, y1, x0, x1 = (ys[0], ys[-1] + 1, xs[0], xs[-1] + 1) if len(ys) else (0, 1, 0, 1)
            a = np.where(diff, a, 255)[y0:y1, x0:x1].astype(np.uint8); x, y = int(x0), int(y0)
        prev = np.asarray(im)
        q = Image.fromarray(a, 'P'); q.putpalette(pal); b = bytearray(image_block(q))
        flags = b[9]; local = 3 << (flags & 7) + 1 if flags & 128 else 0
        head = b[:1] + x.to_bytes(2, 'little') + y.to_bytes(2, 'little') + b[5:9] + b'\0'
        out += [b'\x21\xf9\x04\x05' + (t // 10).to_bytes(2, 'little') + b'\xff\0', bytes(head), bytes(b[10 + local:])]
    open(file, 'wb').write(b''.join(out) + b';')

if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    n = (Y1 + 1 - Y0) * PER_YEAR; last = n - 1
    times = [(Y0 + k / PER_YEAR, 0) for k in range(1, n + 1)] + [(Y1 + 1, ease(k / 12)) for k in range(1, 13)]
    ms = [STEP_MS] * (n - 1) + [REST] + [STEP_MS] * 12
    with ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
        both = {o['name']: pool.map(draw, [(o['name'], *t) for t in times], chunksize=8) for o in (WIDE, PHONE)}
        both = {k: list(v) for k, v in both.items()}
    for name, frames in both.items():
        frames[last].save(path('assets/img', name + '.png'), optimize=True)
        write_gif(path('assets/img', name + '.gif'), frames, ms)
        print(name, frames[0].size, len(frames), 'frames', sum(ms) / 1000, 's', f"{os.path.getsize(path('assets/img', name + '.gif')) / 1e6:.2f} MB")
    # link-preview card
    card = Image.new('RGB', (1200, 630), PAPER); m = both['flynn-map'][last].convert('RGB').crop((0, 0, 1000, 745)).resize((805, 600), Image.LANCZOS)
    card.paste(m, (385, 15)); c = ImageDraw.Draw(card)
    face = ImageOps.fit(Image.open(path('assets/img/portrait-square.jpg')).convert('RGB'), (240, 240), Image.LANCZOS); card.paste(face, (60, 130))
    c.text((60, 440), 'Monroe Gamble', font=font(20, 800), fill=INK_1, anchor='ls')
    c.text((60, 482), 'Finance, MIT Sloan', font=font(14, 500), fill=INK_2, anchor='ls')
    card.save(path('assets/img/share.jpg'), quality=88)
