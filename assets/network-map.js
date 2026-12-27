// Animated ownership map. One JSON file per franchisee (see tools/build_network.py):
// add another owner by exporting data/<owner>.json and changing data-src in index.html.
const COLORS = { // fixed per brand; checked for color-vision deficiency on the map's blue
  "Applebee's": '#E4A52E', 'Taco Bell': '#AA64FE', 'Panera Bread': '#9DFA7F',
  "Arby's": '#4BB3E6', 'Pizza Hut': '#EB403E', "Wendy's": '#FAD7EF',
  'Planet Fitness': '#E500A8', '7 Brew': '#00CC88',
};
const ICONS = {
  "Applebee's": 'applebees', 'Taco Bell': 'taco-bell', 'Panera Bread': 'panera-bread',
  "Arby's": 'arbys', 'Pizza Hut': 'pizza-hut', "Wendy's": 'wendys',
  'Planet Fitness': 'planet-fitness', '7 Brew': '7-brew',
};
const icon = (name) => ICONS[name] ? `<img class="ring" src="assets/img/brands/${ICONS[name]}.png" width="160" height="160" alt="">` : '<i class="ring"></i>';
const NOTES = {
  2017: 'Three brands to start: Applebee’s, Taco Bell and Panera Bread.',
  2019: 'Arby’s appears all at once. Flynn bought 368 restaurants from U.S. Beef Corp. in 2018.',
  2022: 'The map nearly doubles. Flynn <a href="https://www.otpp.com/en-ca/about-us/news-and-insights/2021/flynn-restaurant-group-acquires-937-pizza-hut-locations-and-194-wendy-s-locations-in-the-u-s-from-npc-international/">bought 937 Pizza Huts and 194 Wendy’s</a> from the bankrupt NPC International in 2021.',
  2024: 'Gyms arrive. Flynn bought Alder Partners, a Planet Fitness operator in Georgia and Massachusetts, in 2023.',
  2026: 'Flynn bought 98 more Planet Fitness clubs in March and opened its first 7 Brew in November. Hollow circles are 7 Brew sites signed but not open.',
};
const W = 1000, H = 622, OY = 16, YEAR_MS = 1000, HOLD = { 2017: 1200, 2019: 2600, 2022: 3400, 2024: 2600 };
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const $ = (s) => document.querySelector(s);
const fmt = (n) => n.toLocaleString('en-US');

const root = $('#network'), cv = $('#map'), ctx = cv.getContext('2d'), stage = $('.stage'), tip = $('.tip');
let D, planned, states, sites, year, p = 1, playing = false, only = -1, hover = null, raf = 0, last = 0, hold = 0;
let view = { k: 1, x: 0, y: 0 }, scale = 1;

init().catch((e) => { console.error(e); $('.note').textContent = 'The map data could not be loaded. Please refresh the page.'; });

async function init() {
  const [d, st] = await Promise.all([root.dataset.src, 'data/states.json'].map((u) => fetch(u).then((r) => { if (!r.ok) throw Error(u); return r.json(); })));
  D = d; states = new Path2D(st.join('')); planned = (D.planned ?? []).map(([b, x, y]) => ({ b, x, y: y + OY }));
  // New locations spread outward from the middle of that year's additions for the brand.
  const groups = {};
  sites = D.sites.map(([b, x, y, a, z, pl]) => ({ b, x, y: y + OY, a, z, pl }));
  for (const s of sites) (groups[s.b + '-' + s.a] ??= []).push(s);
  for (const g of Object.values(groups)) {
    const cx = g.reduce((t, s) => t + s.x, 0) / g.length, cy = g.reduce((t, s) => t + s.y, 0) / g.length;
    const far = Math.max(1, ...g.map((s) => Math.hypot(s.x - cx, s.y - cy)));
    g.forEach((s, i) => { s.in = 0.7 * Math.hypot(s.x - cx, s.y - cy) / far + (i * 37 % 10) / 100; s.out = (i * 53 % 80) / 100; });
  }
  buildBars(); buildBrands(); buildTable(); size();
  new ResizeObserver(size).observe(cv);
  $('#play').onclick = () => (playing ? pause() : play());
  if (still) go(D.years[1]); else { go(D.years[0]); p = 0; play(); }
}

/* ---------- time ---------- */
// amount of a site that is on the map right now, 0..1
function amount(s) {
  if (s.a > year || s.z < year - 1) return 0;
  if (s.a === year) return clamp((p - s.in) / 0.2);
  if (s.z === year - 1) return 1 - clamp((p - s.out) / 0.2);
  return 1;
}
const clamp = (v) => Math.max(0, Math.min(1, v));

function go(y, animate) {
  year = y; p = animate && !still ? 0 : 1; hold = HOLD[y] ?? 450;
  const i = y - D.years[0], c = D.counts[i], total = sum(c), prev = i ? sum(D.counts[i - 1]) : 0, diff = total - prev;
  $('.year').textContent = y;
  $('.note').innerHTML = NOTES[y] ?? (Math.abs(diff) < 15 ? 'A quiet year: the map barely changes.' : `A net ${diff > 0 ? 'gain' : 'loss'} of ${fmt(Math.abs(diff))} mapped locations.`);
  $('#nstates').textContent = D.states[i];
  document.querySelectorAll('.bars button').forEach((b, j) => {
    b.classList.toggle('past', j < i);
    j === i ? b.setAttribute('aria-current', 'true') : b.removeAttribute('aria-current');
  });
  hideTip(); tally(); request();
}
function play() {
  if (year === D.years[1] && p === 1) go(D.years[0], true);
  playing = true; $('#play').textContent = 'Pause'; last = 0; request();
}
function pause() { playing = false; p = 1; $('#play').textContent = year === D.years[1] ? 'Replay' : 'Play'; tally(); request(); }
function pick(y) { const anim = y === year + 1; playing = false; go(y, anim); $('#play').textContent = y === D.years[1] ? 'Replay' : 'Play'; last = 0; request(); }

function tick(t) {
  raf = 0;
  const dt = last ? Math.min(250, t - last) : 0; last = t;
  if (p < 1) { p = Math.min(1, p + dt / YEAR_MS); tally(); request(); }
  else if (playing) {
    if (year === D.years[1]) pause();
    else { hold -= dt; if (hold <= 0) go(year + 1, true); if (still && playing) p = 1; request(); }
  } else last = 0;
  draw();
}
function request() { raf ||= requestAnimationFrame(tick); }

function tally() {
  const n = D.brands.map(() => 0);
  if (p === 1) D.counts[year - D.years[0]].forEach((v, i) => (n[i] = v));
  else for (const s of sites) if (amount(s) > 0.5) n[s.b]++;
  $('#ntotal').textContent = fmt(sum(n));
  $('#nbrands').textContent = n.filter(Boolean).length;
  document.querySelectorAll('.brands button').forEach((b, i) => { const q = year === D.years[1] && p === 1 ? planned.filter((s) => s.b === i).length : 0; b.lastChild.textContent = (n[i] ? fmt(n[i]) : 'not yet') + (q ? ` open, ${q} signed` : ''); b.classList.toggle('zero', !n[i]); });
}
const sum = (a) => a.reduce((t, v) => t + v, 0);

/* ---------- drawing ---------- */
function size() {
  const r = cv.getBoundingClientRect(), dpr = Math.min(2, devicePixelRatio || 1);
  if (!r.width) return;
  cv.width = r.width * dpr; cv.height = r.height * dpr; scale = r.width / W; hideTip(); request();
}
function draw() {
  const dpr = cv.width / (W * scale), k = view.k, px = 1 / (scale * k);
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, cv.width, cv.height);
  ctx.setTransform(scale * dpr * k, 0, 0, scale * dpr * k, view.x * scale * dpr, view.y * scale * dpr);
  ctx.save(); ctx.translate(0, OY);
  ctx.fillStyle = '#1C4188'; ctx.fill(states);
  ctx.lineWidth = px; ctx.strokeStyle = '#3A60AB'; ctx.stroke(states); ctx.restore();
  const base = Math.max(1.7, 2.9 * Math.min(1.15, scale)) * Math.pow(k, 0.45) * px;
  for (const s of sites) {
    const a = amount(s); if (!a) continue;
    const dim = only >= 0 && s.b !== only, c = COLORS[D.brands[s.b]] ?? '#fff';
    const fresh = s.a === year && a < 1;
    ctx.globalAlpha = dim ? 0.09 : fresh ? a : 0.92 * a;
    ctx.fillStyle = c; ctx.beginPath();
    ctx.arc(s.x, s.y, base * (fresh ? 1 + 2.4 * (1 - a) : a), 0, 7); ctx.fill();
  }
  ctx.globalAlpha = 1;
  if (year === D.years[1] && p === 1) for (const s of planned) { // signed, not open
    if (only >= 0 && s.b !== only) continue;
    ctx.lineWidth = 1.8 * px; ctx.strokeStyle = COLORS[D.brands[s.b]]; ctx.beginPath(); ctx.arc(s.x, s.y, base + 1.5 * px, 0, 7); ctx.stroke();
  }
  if (hover) { ctx.lineWidth = 2 * px; ctx.strokeStyle = '#fff'; ctx.beginPath(); ctx.arc(hover.x, hover.y, base + 3 * px, 0, 7); ctx.stroke(); }
}

/* ---------- exploring ---------- */
const toMap = (e) => { const r = cv.getBoundingClientRect(); return [((e.clientX - r.left) / scale - view.x) / view.k, ((e.clientY - r.top) / scale - view.y) / view.k]; };
function nearest(e) {
  const [mx, my] = toMap(e); let best = null, bd = (e.pointerType === 'touch' ? 20 : 11) / (scale * view.k);
  for (const s of sites) { if ((only >= 0 && s.b !== only) || amount(s) < 1) continue; const d = Math.hypot(s.x - mx, s.y - my); if (d < bd) { bd = d; best = s; } }
  return best;
}
function showTip(s) {
  hover = s; const since = s.a === D.years[0] ? `Held in ${s.a} or earlier` : `With Flynn on this map since ${s.a}`;
  const name = D.brands[s.b]; tip.style.setProperty('--c', COLORS[name]);
  tip.innerHTML = icon(name) + '<b></b><span></span><span></span>';
  [name, D.places[s.pl], since].forEach((t, i) => (tip.children[i + 1].textContent = t));
  tip.hidden = false;
  const x = (s.x * view.k + view.x) * scale, y = (s.y * view.k + view.y) * scale, w = tip.offsetWidth, h = tip.offsetHeight;
  tip.style.left = Math.max(4, Math.min(cv.clientWidth - w - 4, x - w / 2)) + 'px';
  tip.style.top = (y - h - 14 < 0 ? y + 14 : y - h - 14) + 'px';
  request();
}
function hideTip() { hover = null; tip.hidden = true; }
function setView(k, x, y) {
  view.k = k; view.x = Math.min(0, Math.max(W * (1 - k), x)); view.y = Math.min(0, Math.max(H * (1 - k), y));
  stage.classList.toggle('zoomed', k > 1); $('.zoomout').hidden = k === 1; hideTip(); request();
}
let drag = null;
cv.addEventListener('pointerdown', (e) => { drag = { x: e.clientX, y: e.clientY, vx: view.x, vy: view.y, moved: false }; });
addEventListener('pointermove', (e) => {
  if (!D) return;
  if (drag && view.k > 1) {
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (Math.hypot(dx, dy) > 5) { drag.moved = true; stage.classList.add('dragging'); }
    if (drag.moved) return setView(view.k, drag.vx + dx / scale, drag.vy + dy / scale);
  }
  if (e.target !== cv) { if (hover) { hideTip(); request(); } return; }
  const s = nearest(e); if (s) { if (s !== hover) showTip(s); } else if (hover) { hideTip(); request(); }
});
const drop = () => { stage.classList.remove('dragging'); setTimeout(() => (drag = null)); };
addEventListener('pointerup', drop); addEventListener('pointercancel', drop);
cv.addEventListener('click', (e) => {
  if (!D || drag?.moved) return;
  const s = nearest(e);
  if (s && (e.pointerType === 'touch' || view.k > 1)) { if (playing) pause(); return showTip(s); }
  if (view.k > 1) return;
  if (playing) pause();
  const [x, y] = toMap(e), k = 3.6; setView(k, W / 2 - x * k, H / 2 - y * k);
});
$('.zoomout').onclick = () => setView(1, 0, 0);

/* ---------- controls ---------- */
function buildBars() {
  const max = Math.max(...D.counts.map(sum)), box = $('.bars');
  D.counts.forEach((c, i) => {
    const y = D.years[0] + i, b = document.createElement('button');
    b.type = 'button'; b.setAttribute('aria-label', `${y}: ${fmt(sum(c))} mapped locations`);
    b.innerHTML = `<div class="stack">${c.map((v, j) => (v ? `<i style="height:${(v / max) * 82}px;background:${COLORS[D.brands[j]]}"></i>` : '')).join('')}</div><span>${y}</span>`;
    b.onclick = () => pick(y); box.append(b);
  });
  let on = false;
  box.addEventListener('pointerdown', () => (on = true)); addEventListener('pointerup', () => (on = false));
  box.addEventListener('pointermove', (e) => {
    if (!on) return; const r = box.getBoundingClientRect();
    const i = Math.max(0, Math.min(D.counts.length - 1, Math.floor(((e.clientX - r.left) / r.width) * D.counts.length)));
    if (D.years[0] + i !== year) pick(D.years[0] + i);
  });
}
function buildBrands() {
  D.brands.forEach((name, i) => {
    const b = document.createElement('button'); b.type = 'button'; b.style.setProperty('--c', COLORS[name]); b.setAttribute('aria-pressed', 'false');
    b.innerHTML = icon(name) + '<b></b><span></span>'; b.children[1].textContent = name;
    b.onclick = () => { only = only === i ? -1 : i; document.querySelectorAll('.brands button').forEach((o, j) => o.setAttribute('aria-pressed', String(j === only))); hideTip(); request(); };
    $('.brands').append(b);
  });
}
function buildTable() {
  $('#counts').innerHTML = `<tr><th scope="col">Year</th>${D.brands.map((b) => `<th scope="col">${b}</th>`).join('')}<th scope="col">Total</th></tr>` +
    D.counts.map((c, i) => `<tr><td>${D.years[0] + i}</td>${c.map((v) => `<td>${v ? fmt(v) : ''}</td>`).join('')}<td><b>${fmt(sum(c))}</b></td></tr>`).join('');
}
