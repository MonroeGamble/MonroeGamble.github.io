"""Wraps pages/*.html in the shared header and footer. Run after editing a page:
  python -I tools/build_pages.py
"""
import json, os, re
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
CV = 'https://drive.google.com/file/d/1bvY2Yx1KFuZhfT6A2aG1k9eS4fOyS69G/view?usp=sharing'
# yearly totals and the brand legend for the home page; colors and icon names live in network-map.js
D = json.load(open(os.path.join(ROOT, 'data', 'flynn-counts.json'), encoding='utf-8'))
JS = open(os.path.join(ROOT, 'assets', 'network-map.js'), encoding='utf-8').read()
pairs = lambda val: {a or b: v for a, b, v in re.findall(r'''(?:"([^"]+)"|'([^']+)'): '(%s)\'''' % val, JS)}
COLORS, ICONS = pairs('#[0-9A-F]{6}'), pairs('[a-z0-9-]+')
now = [f'{n} open, {q} signed' if q else f'{n:,}' for n, q in zip(D['counts'][-1], D['planned'])]
FILL = {
    '{{first}}': f"{sum(D['counts'][0]):,}", '{{last}}': f"{sum(D['counts'][-1]):,}",
    '{{legend}}': ''.join(f'<li style="--c:{COLORS[b]}"><img class="ring" src="assets/img/brands/{ICONS[b]}.png" width="160" height="160" alt=""><b>{b}</b><span>{n}</span></li>' for b, n in zip(D['brands'], now)),
    '{{counts}}': '<tr><th scope="col">Year</th>' + ''.join(f'<th scope="col">{b}</th>' for b in D['brands']) + '<th scope="col">Total</th></tr>'
        + ''.join(f"<tr><td>{D['years'][0] + i}</td>" + ''.join(f"<td>{v or ''}</td>" for v in c) + f'<td><b>{sum(c):,}</b></td></tr>' for i, c in enumerate(D['counts'])),
}
FILL['{{cv}}'] = CV
CUR = ' aria-current="page"'
NAV = [('index.html', 'Home'), ('research.html', 'Research'), ('about.html', 'About'), ('graduation-will.html', 'Graduation Will'), (CV, 'CV')]
for f in sorted(os.listdir(os.path.join(ROOT, 'pages'))):
    s = open(os.path.join(ROOT, 'pages', f), encoding='utf-8').read()
    title, desc, body = re.match(r'title: ([^\n]*)\ndescription: ([^\n]*)\n(.*)', s, re.S).groups()
    for k, v in FILL.items(): body = body.replace(k, v)
    nav = ''.join(f'<a href="{u}"{CUR if u == f else ""}>{t}</a>' for u, t in NAV)
    open(os.path.join(ROOT, f), 'w', encoding='utf-8', newline='\n').write(f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="https://monroegamble.github.io/assets/img/share.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#FFFFFF">
<link rel="icon" href="assets/icon.svg">
<link rel="preload" href="assets/fonts/overpass-2.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="assets/site.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top"><nav aria-label="Main">{nav}</nav></header>
<div class="page">
<aside class="side">
<img src="assets/img/portrait-square.jpg" width="200" height="200" alt="Monroe Gamble">
<div>
<p class="who">Monroe Gamble</p>
<p>PhD Candidate, MIT Sloan</p>
<ul><li>Cambridge, MA</li><li>jmgamble at mit dot edu</li><li><a href="https://scholar.google.com/citations?user=ZUn-1l8AAAAJ&amp;hl=en">Google Scholar</a></li><li><a href="https://github.com/MonroeGamble">GitHub</a></li><li><a href="https://www.linkedin.com/in/monroegamble/">LinkedIn</a></li></ul>
</div>
</aside>
<main id="main">
{body.strip()}
</main>
</div>
</body>
</html>
''')
    print(f)
