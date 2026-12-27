"""Wraps pages/*.html in the shared header and footer. Run after editing a page:
  python -I tools/build_pages.py
"""
import os, re
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
CV = 'https://drive.google.com/file/d/1bvY2Yx1KFuZhfT6A2aG1k9eS4fOyS69G/view?usp=sharing'
CUR = ' aria-current="page"'
NAV = [('research.html', 'Research'), ('about.html', 'About'), ('graduation-will.html', 'Graduation Will'), (CV, 'CV')]
for f in sorted(os.listdir(os.path.join(ROOT, 'pages'))):
    s = open(os.path.join(ROOT, 'pages', f), encoding='utf-8').read()
    title, desc, body = re.match(r'title: ([^\n]*)\ndescription: ([^\n]*)\n(.*)', s, re.S).groups()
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
<meta name="theme-color" content="#0B2A66">
<link rel="icon" href="assets/icon.svg">
<link rel="preload" href="assets/fonts/overpass-2.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="assets/site.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top"><a class="name" href="index.html">Monroe Gamble</a><nav aria-label="Main">{nav}</nav></header>
<main id="main">
{body.strip()}
</main>
<footer class="foot"><span>jmgamble at mit dot edu</span><a href="https://scholar.google.com/citations?user=ZUn-1l8AAAAJ&amp;hl=en">Google Scholar</a><a href="https://www.linkedin.com/in/monroegamble/">LinkedIn</a><a href="https://github.com/MonroeGamble">GitHub</a></footer>
</body>
</html>
''')
    print(f)
