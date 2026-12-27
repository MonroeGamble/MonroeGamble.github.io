"""Draws the ownership map as a GIF (plus a still of the last year) from data/flynn.json.

data/flynn.json holds location coordinates and stays off GitHub; the GIF and
data/flynn-counts.json (yearly totals only) are what the public site uses.
Needs Pillow. Run after tools/build_network.py:
  python -I tools/make_gif.py
"""
import json, math, os, re
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
path = lambda *p: os.path.join(ROOT, *p)
D = json.load(open(path('data/flynn.json'), encoding='utf-8'))
STATES = json.load(open(path('data/states.json')))
COLORS = dict((a or b, c) for a, b, c in re.findall(r"(?:\"([^\"]+)\"|'([^']+)'): '(#[0-9A-F]{6})'", open(path('assets/network-map.js'), encoding='utf-8').read()))
SEA, LAND, LINE, SOFT = '#0B2A66', '#1C4188', '#3A60AB', '#B9CAED'
W, MAP_H, H, OY, SS = 1000, 622, 790, 16, 2
STEPS, STEP_MS = 8, 90
HOLD = {2017: 1500, 2019: 2200, 2022: 2800, 2024: 1800, 2026: 6000}
Y0, Y1 = D['years']
rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
mix = lambda a, b, t: tuple(round(x + (y - x) * t) for x, y in zip(a, b))
clamp = lambda v: max(0, min(1, v))
INK = [rgb(COLORS[b]) for b in D['brands']]

def font(size, weight):
    f = ImageFont.truetype(path('tools/overpass.ttf'), size * SS); f.set_variation_by_axes([weight]); return f
F_YEAR, F_TOTAL, F_SMALL = font(98, 800), font(46, 800), font(31, 500)

# new locations spread outward from the middle of each brand's additions, as in network-map.js
sites = [dict(b=s[0], x=s[1], y=s[2] + OY, a=s[3], z=s[4]) for s in D['sites']]
groups = {}
for s in sites: groups.setdefault((s['b'], s['a']), []).append(s)
for g in groups.values():
    cx, cy = (sum(s[k] for s in g) / len(g) for k in 'xy')
    far = max(1, *(math.hypot(s['x'] - cx, s['y'] - cy) for s in g))
    for i, s in enumerate(g):
        s['in'] = .7 * math.hypot(s['x'] - cx, s['y'] - cy) / far + (i * 37 % 10) / 100
        s['out'] = (i * 53 % 80) / 100

def amount(s, year, p):
    if s['a'] > year or s['z'] < year - 1: return 0
    if s['a'] == year: return clamp((p - s['in']) / .2)
    if s['z'] == year - 1: return 1 - clamp((p - s['out']) / .2)
    return 1

base = Image.new('RGB', (W * SS, H * SS), SEA)
d = ImageDraw.Draw(base)
for part in STATES:
    for ring in part.strip('MZ').split('ZM'):
        pts = [tuple(float(v) * SS + (OY * SS if i else 0) for i, v in enumerate(q.split(' '))) for q in ring.split('L')]
        d.polygon(pts, fill=LAND); d.line(pts + pts[:1], fill=LINE, width=SS)

def frame(year, p):
    im = base.copy(); d = ImageDraw.Draw(im); n = [0] * len(INK)
    for s in sites:
        a = amount(s, year, p)
        if a <= 0: continue
        n[s['b']] += a > .5
        fresh = s['a'] == year and a < 1
        r = 3.1 * (1 + 2.2 * (1 - a) if fresh else a) * SS
        x, y = s['x'] * SS, s['y'] * SS
        d.ellipse((x - r, y - r, x + r, y + r), fill=mix(rgb(LAND), INK[s['b']], .25 + .75 * a if fresh else 1))
    if year == Y1 and p == 1:
        for b, x, y, _ in D['planned']:
            r = 5 * SS; x, y = x * SS, (y + OY) * SS
            d.ellipse((x - r, y - r, x + r, y + r), outline=INK[b], width=2 * SS)
    if p == 1: n = D['counts'][year - Y0]
    total = sum(n)
    d.text((24 * SS, 752 * SS), str(year), font=F_YEAR, fill='#fff', anchor='ls')
    d.text((300 * SS, 712 * SS), f'{total:,}', font=F_TOTAL, fill='#fff', anchor='ls')
    d.text((300 * SS, 750 * SS), 'locations', font=F_SMALL, fill=SOFT, anchor='ls')
    # stacked bar per year; future years stay as faint outlines
    peak = max(map(sum, D['counts'])); bw, gap, x0, y1 = 42, 9, 474, 752
    for i, c in enumerate(D['counts']):
        y = Y0 + i; c = n if y == year else c; x = x0 + i * (bw + gap); top = y1
        if y > year:
            d.rectangle((x * SS, (y1 - 3) * SS, (x + bw) * SS, y1 * SS), fill=LINE); continue
        for b, v in enumerate(c):
            h = v / peak * 112
            if h: d.rectangle((x * SS, (top - h) * SS, (x + bw) * SS - 1, max(top - h, top - 1 / SS) * SS), fill=INK[b] if y == year else mix(rgb(SEA), INK[b], .62)); top -= h
    return im.resize((W, H), Image.LANCZOS)

# one fixed palette: every brand color plus its edge blends, so small brands are never merged away
pal = [rgb(c) for c in (SEA, LAND, LINE, SOFT, '#FFFFFF')]
pal += [mix(rgb(a), rgb(b), t) for a, b in ((SEA, '#FFFFFF'), (SEA, SOFT), (LAND, LINE), (SEA, LINE)) for t in (.25, .5, .75)]
for c in INK: pal += [c, mix(rgb(SEA), c, .62)] + [mix(rgb(bg), c, t) for bg in (LAND, SEA) for t in (.3, .55, .8)]
P = Image.new('P', (1, 1)); P.putpalette([v for c in dict.fromkeys(pal) for v in c])
frames, ms = [], []
def add(year, p, t): frames.append(frame(year, p).quantize(palette=P, dither=Image.Dither.NONE)); ms.append(t)
for year in range(Y0, Y1 + 1):
    for k in range(1, STEPS): add(year, k / STEPS, STEP_MS)
    add(year, 1, HOLD.get(year, 900))
frames[-1].save(path('assets/img/flynn-map.png'), optimize=True)
frames[0].save(path('assets/img/flynn-map.gif'), save_all=True, append_images=frames[1:], duration=ms, loop=0, optimize=False, disposal=1)
print(len(frames), 'frames', sum(ms) / 1000, 's', *(f'{f} {os.path.getsize(path("assets/img", f)) / 1e6:.2f} MB' for f in ('flynn-map.gif', 'flynn-map.png')))
