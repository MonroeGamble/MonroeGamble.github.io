# MonroeGamble.github.io

Personal academic website of J. Monroe Gamble IV, served by GitHub Pages at https://monroegamble.github.io. Plain HTML, CSS and JavaScript with no dependencies.

- Edit text in `pages/`, then run `python tools/build_pages.py` to rebuild the pages at the top level. The CV link and menu are in that script.
- `assets/network-map.js` draws the home-page map from `data/flynn.json`. To show another franchisee, export a file in the same format and change `data-src` in `pages/index.html`. Brand colors are at the top of the script.
- Preview with `python -m http.server`, since the map does not load when the file is opened directly.
