# MonroeGamble.github.io

Personal academic website of J. Monroe Gamble IV, served by GitHub Pages at https://monroegamble.github.io. Plain HTML, CSS and JavaScript with no dependencies.

- Edit text in `pages/`, then run `python tools/build_pages.py` to rebuild the pages at the top level. The CV link and menu are in that script.
- The home-page map is a GIF, `assets/img/flynn-map.gif` (and `flynn-map-phone.gif`), drawn by `tools/make_gif.py`. The location file it reads (`data/flynn.json`) is not in this repository; `data/flynn-counts.json` holds only yearly totals.
- `assets/network-map.js` is an interactive version of the map, not used on the public site for now. Brand colors and icon names at the top of it are also used by the GIF.
- Preview with `python -m http.server`.
