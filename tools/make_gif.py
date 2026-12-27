"""Draws the ownership map as a GIF (plus a still of the last year) from data/flynn.json.

data/flynn.json holds location coordinates and stays off GitHub; the GIF and
data/flynn-counts.json (yearly totals only) are what the public site uses.
Needs Pillow. Run after tools/build_network.py:
  python -I tools/make_gif.py
"""
import json, math, os, re
from PIL import Image, ImageDraw, ImageFont, ImageOps
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
path = lambda *p: os.path.join(ROOT, *p)
D = json.load(open(path('data/flynn.json'), encoding='utf-8'))
STATES = json.load(open(path('data/states.json')))
COLORS = dict((a or b, c) for a, b, c in re.findall(r"(?:\"([^\"]+)\"|'([^']+)'): '(#[0-9A-F]{6})'", open(path('assets/network-map.js'), encoding='utf-8').read()))
PAPER, LINE, INK_1, INK_2 = '#FFFFFF', '#B4BDC9', '#1A202C', '#64748B'   # white ground, slate state lines
W, H, OY, SS = 1000, 745, 16, 2
STEP_MS = 60
STEPS = {2017: 18, 2019: 18, 2022: 18, 2026: 18}                           # frames per change of year; 12 in quieter years
HOLD = {2017: 900, 2019: 900, 2022: 1200, 2024: 900, 2026: 5000}           # other years pause briefly
Y0, Y1 = D['years']
rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
mix = lambda a, b, t: tuple(round(x + (y - x) * t) for x, y in zip(a, b))
clamp = lambda v: max(0, min(1, v))
INK = [rgb(COLORS[b]) for b in D['brands']]

def font(size, weight):
    f = ImageFont.truetype(path('tools/overpass.ttf'), size * SS); f.set_variation_by_axes([weight]); return f
F_YEAR, F_TOTAL, F_SMALL = font(74, 800), font(40, 800), font(27, 500)

# new locations spread outward from the middle of each brand's additions, as in network-map.js
sites = [dict(b=s[0], x=s[1], y=s[2] + OY, a=s[3], z=s[4]) for s in D['sites']]
groups = {}
for s in sites: groups.setdefault((s['b'], s['a']), []).append(s)
for g in groups.values():
    cx, cy = (sum(s[k] for s in g) / len(g) for k in 'xy')
    far = max(1, *(math.hypot(s['x'] - cx, s['y'] - cy) for s in g))
    for i, s in enumerate(g):
        s['in'] = .5 * math.hypot(s['x'] - cx, s['y'] - cy) / far + (i * 37 % 10) / 100
        s['out'] = (i * 53 % 80) / 100

ease = lambda t: t * t * (3 - 2 * t)
def amount(s, year, p):
    """Size of a circle, 0 to 1. Arrivals and departures both overlap across most of the change."""
    if s['a'] > year or s['z'] < year - 1: return 0
    if s['a'] == year: return ease(clamp((p - s['in']) / .4))
    if s['z'] == year - 1: return 1 - ease(clamp((p - s['out'] * .6) / .5))
    return 1

base = Image.new('RGB', (W * SS, H * SS), PAPER)
d = ImageDraw.Draw(base)
for part in STATES:
    for ring in part.strip('MZ').split('ZM'):
        pts = [tuple(float(v) * SS + (OY * SS if i else 0) for i, v in enumerate(q.split(' '))) for q in ring.split('L')]
        d.line(pts + pts[:1], fill=LINE, width=SS)

def frame(year, p):
    im = base.copy(); d = ImageDraw.Draw(im)
    def dot(x, y, r, fill):                                                # white rim keeps neighbors apart
        r *= SS; x *= SS; y = (y) * SS; w = .7 * SS
        d.ellipse((x - r - w, y - r - w, x + r + w, y + r + w), fill=PAPER); d.ellipse((x - r, y - r, x + r, y + r), fill=fill)
    for s in sites:
        a = amount(s, year, p)
        if a > 0: dot(s['x'], s['y'], 3.2 * (a if s['a'] < year else a * (1 + 1.1 * (1 - a))), INK[s['b']])
    if year == Y1:
        t = ease(clamp((p - .6) / .4))
        for b, x, y, _ in D['planned']:
            r = 5 * SS * t; x, y = x * SS, (y + OY) * SS
            if t: d.ellipse((x - r, y - r, x + r, y + r), fill=PAPER, outline=INK[b], width=2 * SS)
    # counts slide from last year's totals to this year's
    i, t = year - Y0, ease(p)
    old = D['counts'][i - 1] if i else [0] * len(INK)
    n = [o + (v - o) * t for o, v in zip(old, D['counts'][i])]
    base_y = 722
    d.text((14 * SS, base_y * SS), str(year), font=F_YEAR, fill=INK_1, anchor='ls')
    d.text((216 * SS, (base_y - 29) * SS), f'{round(sum(n)):,}', font=F_TOTAL, fill=INK_1, anchor='ls')
    d.text((216 * SS, base_y * SS), 'locations', font=F_SMALL, fill=INK_2, anchor='ls')
    peak = max(map(sum, D['counts'])); bw, gap, x0 = 50, 8, 408
    for j, c in enumerate(D['counts']):
        x = x0 + j * (bw + gap); top = base_y
        d.rectangle((x * SS, base_y * SS, (x + bw) * SS, (base_y + 2) * SS), fill=LINE)
        if j > i: continue
        grow = t if j == i else 1; faded = .5 * (t if j == i - 1 else 1) if j < i else 0
        for b, v in enumerate(c):
            h = v / peak * 84 * grow
            if h: d.rectangle((x * SS, (top - h) * SS, (x + bw) * SS - 1, max(top - h, top - 1 / SS) * SS), fill=mix(INK[b], rgb(PAPER), faded)); top -= h
    return im.resize((W, H), Image.LANCZOS)

# one fixed palette: every brand color plus its fades to white, so small brands are never merged away
pal = [rgb(c) for c in (PAPER, LINE, INK_1, INK_2)] + [mix(rgb(PAPER), rgb(c), t) for c in (LINE, INK_1, INK_2) for t in (.2, .4, .6, .8)]
for c in INK: pal += [mix(rgb(PAPER), c, t) for t in (.15, .3, .5, .7, .85, 1)]
P = Image.new('P', (1, 1)); P.putpalette([v for c in dict.fromkeys(pal) for v in c])

def draw(job):
    im = frame(*job[:2])
    if len(job) > 2: im = Image.blend(im, base.resize((W, H), Image.LANCZOS), job[2])     # fade out before looping
    return im.quantize(palette=P, dither=Image.Dither.NONE)

if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    jobs, ms = [], []
    for year in range(Y0, Y1 + 1):
        k_max = STEPS.get(year, 12)
        for k in range(1, k_max): jobs.append((year, k / k_max)); ms.append(STEP_MS)
        jobs.append((year, 1)); ms.append(HOLD.get(year, 450))
    last = len(jobs) - 1
    for k in range(1, 9): jobs.append((Y1, 1, ease(k / 8))); ms.append(STEP_MS)
    with ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as pool: frames = list(pool.map(draw, jobs, chunksize=6))
    frames[last].save(path('assets/img/flynn-map.png'), optimize=True)
    frames[0].save(path('assets/img/flynn-map.gif'), save_all=True, append_images=frames[1:], duration=ms, loop=0, optimize=False, disposal=1)
    # link-preview card
    card = Image.new('RGB', (1200, 630), PAPER); m = frames[last].convert('RGB').resize((805, 600), Image.LANCZOS)
    card.paste(m, (385, 15)); c = ImageDraw.Draw(card)
    face = ImageOps.fit(Image.open(path('assets/img/portrait-square.jpg')).convert('RGB'), (240, 240), Image.LANCZOS); card.paste(face, (60, 130))
    c.text((60, 440), 'Monroe Gamble', font=font(20, 800), fill=INK_1, anchor='ls')
    c.text((60, 482), 'Finance, MIT Sloan', font=font(14, 500), fill=INK_2, anchor='ls')
    card.save(path('assets/img/share.jpg'), quality=88)
    print(len(frames), 'frames', sum(ms) / 1000, 's', *(f'{f} {os.path.getsize(path("assets/img", f)) / 1e6:.2f} MB' for f in ('flynn-map.gif', 'flynn-map.png', 'share.jpg')))
