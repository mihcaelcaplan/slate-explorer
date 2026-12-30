// Thousands of points. Drag turns (3D) or moves (flat), pinch or wheel zooms, tap picks. Nothing per point in the page.
//   const sky = createStars(el, { label, onpick(q, deep), onhover(q | null) })      q: { i }, { shape } { pole: [axis, 0 low or 1 high] } or { node: [step, number] }; deep: a double tap
//   sky.draw({ flat, pos: Int16 values, radius, shown: Uint8 per point, years: Float32 per point, groups: [{ color, size, alpha, points: [i], hollow: drawn as rings }],
//              marks: [{ i, ring, color }], lines: [{ from, to (points) or a, b (x, y, z), color, dash, width }], paths: [{ color, pts: [[x, y, z, year]] }],
//              shapes: [{ xyz, color, on, r, text }] (diamonds), labels: see labels.js,
//              links: { pairs: Uint16 (a, b, a, b …), strength: 0 to 1 per pair, color(a, b), quiet: fainter }, gain: 0 to 1, axes: see axes.js, axesFade(t): how strongly they show, 0 to 1, at this mix,
//              theme: { bg, ink, halo, glow, tone(color) }, under: [(g, view) => names of areas, see themes.js], quick: these are cheap, draw them every frame, settle: draw them once more when the map rests, live: they follow the year closely,
//              other: Float32 x, y, z per point, to mix with (see mix), arrows(zoom), bundled(zoom): links are drawn as bundles, fade(zoom) of small dots })
//   over in draw(): [(g, view) => [{ box, i or node, text }]], drawn in front of the dots before the map chooses its own names (it leaves out these shows); view as for under, with taken (put boxes there), moving, tone, halo, ink.
//              Or it returns { hit(x, y) => { i } or { node } or null, rows: the shows it names }; the boxes it put into taken are then kept clear of.
//              What it returns can be picked like any label; a node's first entry is its kind for onmenu.
//   sky.avoid(el): names keep clear of this element, which lies on the map.
//   sky.idle(on): the slow turn while nobody touches the map (idle.js); without a value it says whether it is wanted.
//   onmenu(kind, id, x, y): right click, long press, or the menu key on the focused label. kind: show (row), group, slate or region (node), axis (pole), myth (shape), map (null); x, y in the window.
//   Keys on the map: arrows go from label to label, Enter picks, + and - zoom, Escape leaves the label.
//   sky.fit(rows) shows them all; sky.goto(i, zoom) glides to one; sky.centre(i, all) moves the point the view turns around just far
//   enough for it to stay in the frame through a full turn (all: onto the show); sky.release() forgets it; sky.year(y) lets the years run (null: all).
//
// Three sheets: areas behind (2D canvas), dots and links (gl.js), names, marks and shapes in front (2D canvas). It draws only on change. While
// the map moves the names chosen last travel along; they are chosen again when it rests, or a few times a second while zooming.
import { h } from '../core/dom.js';
import { createGL } from './gl.js';
import { poles, triad } from './axes.js';
import { arrows, STEPS } from './pyramid.js';
import { free, measure, names, stamp } from './labels.js';
import { createIdle } from './idle.js';

const ALL = 1e4, REST = 130, PRESS = 500, MAC = /Mac/.test(navigator.platform);
const bytes = c => (/^#\w{3}$/.test(c) ? [1, 2, 3].map(k => parseInt(c[k] + c[k], 16)) : [1, 3, 5].map(k => parseInt(c.slice(k, k + 2), 16)));

export function createStars(el, { label, onpick, onhover, onmenu }) {
  const sheet = 'position:absolute;inset:0;width:100%;height:100%', back = h('canvas', { 'aria-hidden': 'true', style: sheet }), mid = h('canvas', { 'aria-hidden': 'true', style: sheet });
  const canvas = h('canvas', { role: 'application', tabindex: 0, 'aria-label': `${label} Arrow keys go from label to label, Enter opens one.`, style: `${sheet};touch-action:none;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none;outline-offset:-3px` }), told = h('span', { 'aria-live': 'polite', style: 'position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)' });
  const box = h('div', { style: 'position:relative;height:var(--map-height,58vh);min-height:320px;border:1px solid var(--line);border-radius:4px;overflow:hidden' }, back, mid, canvas, told); el.append(box);
  const g = canvas.getContext('2d'), gb = back.getContext('2d'), INK = getComputedStyle(document.documentElement).getPropertyValue('--ink').trim() || '#191919';
  let gl = createGL(mid), sc = null, W = 0, H = 0, frame = 0, rest = 0, moving = false, named = 0, tags = [], ends = [], areas = [], drawn = null, grid = null, glide = 0;
  let X = new Float32Array(0), Y = X, K = X, size = X, P = X, A = X, t_ = 0;      // P: where the points are, in units of the picture's radius; A: where they are before mixing with sc.other
  // The view: how it is turned, how near, C the point it turns around, and where on the screen that point sits.
  let v = { yaw: 0.5, pitch: 0.3, zoom: 1, C: [0, 0, 0], ox: 0, oy: 0 }, year = ALL, running = 0;

  const scale = () => Math.min(W, H) / 2 * 0.92 * v.zoom, wide = () => Math.min(1.5, Math.max(1, W / H)), grow = () => Math.min(2.6, Math.max(.8, v.zoom ** .45));
  function project(x, y, z = 0) {
    const R = scale(); x -= v.C[0]; y -= v.C[1]; z -= v.C[2];
    if (sc.flat) return [W / 2 + v.ox + x * wide() * R, H / 2 + v.oy - y * R, 1];
    const cx = Math.cos(v.yaw), sx = Math.sin(v.yaw), cy = Math.cos(v.pitch), sy = Math.sin(v.pitch), a = x * cx + z * sx, b = -x * sx + z * cx, k = 3.2 / Math.max(0.6, 3.2 - (y * sy + b * cy));
    return [W / 2 + v.ox + a * R * k, H / 2 + v.oy - (y * cy - b * sy) * R * k, k];
  }
  // A step across the screen (right, down; in units of the radius) as a step in the picture.
  function across(a, d) { if (sc.flat) return [a / wide(), -d, 0]; const cx = Math.cos(v.yaw), sx = Math.sin(v.yaw), y = -d * Math.cos(v.pitch), b = d * Math.sin(v.pitch); return [a * cx - b * sx, y, a * sx + b * cx]; }
  function pan(dx, dy) { const R = scale(), s = across(-dx / R, -dy / R); v.C = v.C.map((c, k) => c + s[k]); }
  const of = i => project(P[3 * i], P[3 * i + 1], P[3 * i + 2]);
  function place() { const n = P.length / 3; if (X.length !== n) [X, Y, K] = [0, 1, 2].map(() => new Float32Array(n)); for (let i = 0; i < n; i++) { const q = of(i); X[i] = q[0]; Y[i] = q[1]; K[i] = q[2]; } }
  const alive = i => !sc.years || year >= sc.years[i], visible = i => sc.shown[i] && alive(i) && X[i] > -9 && Y[i] > -9 && X[i] < W + 9 && Y[i] < H + 9;

  // ---- data to the graphics card: once per draw(), not per frame ----
  function load() {
    const d = sc.flat ? 2 : 3, n = sc.pos.length / d, s = 1 / (1000 * sc.radius), tone = sc.theme?.tone || (c => c);
    if (P.length !== 3 * n) { P = new Float32Array(3 * n); size = new Float32Array(n); } size.fill(0);
    for (let i = 0; i < n; i++) { P[3 * i] = sc.pos[i * d] * s; P[3 * i + 1] = sc.pos[i * d + 1] * s; P[3 * i + 2] = d === 3 ? sc.pos[i * d + 2] * s : 0; }
    let m = 0; for (const q of sc.groups) { q.live = q.points.filter(i => sc.shown[i]); m += q.live.length; for (const i of q.live) size[i] = Math.max(size[i], q.size); }
    if (sc.other) { A = P.slice(); blend(); } else A = P;
    if (!gl) return;
    const p = new Float32Array(3 * m), b = sc.other && new Float32Array(3 * m), c = new Uint8Array(4 * m), a = new Float32Array(2 * m); let j = 0;
    for (const q of sc.groups) { const base = q.colors ? null : bytes(tone(q.color)); q.live.forEach((i, at) => { const col = base || bytes(tone(q.colors(i))); for (let k = 0; k < 3; k++) { p[3 * j + k] = A[3 * i + k]; if (b) b[3 * j + k] = sc.other[3 * i + k]; } c.set(col, 4 * j); c[4 * j + 3] = 255 * q.alpha; a[2 * j] = q.hollow ? -q.size : q.size; a[2 * j + 1] = sc.years?.[i] ?? 0; j++; }); }
    gl.dots({ p, c, m: a, q: b, n: m });
    const L = sc.links, e = L ? Array.from(L.strength.keys()).filter(k => sc.shown[L.pairs[2 * k]] && sc.shown[L.pairs[2 * k + 1]]) : [], all = e.length;
    const lp = new Float32Array(6 * all), lq = sc.other && new Float32Array(6 * all), lc = new Uint8Array(8 * all), lm = new Float32Array(4 * all); let at = 0;
    for (const k of e) {
      const i1 = L.pairs[2 * k], i2 = L.pairs[2 * k + 1], col = bytes(tone(L.color(i1, i2))), t = L.strength[k], when = Math.max(sc.years?.[i1] ?? 0, sc.years?.[i2] ?? 0);
      [i1, i2].forEach((i, w) => { for (let x = 0; x < 3; x++) { lp[6 * at + 3 * w + x] = A[3 * i + x]; if (lq) lq[6 * at + 3 * w + x] = sc.other[3 * i + x]; } lc.set([...col, (18 + 112 * t * t) * (L.quiet ? .4 : 1) * (sc.theme?.glow ? 1.5 : 1)], 8 * at + 4 * w); lm.set([t, when], 4 * at + 2 * w); }); at++;
    }
    gl.lines({ p: lp, q: lq, c: lc, m: lm, n: 2 * all });
  }

  function blend() { if (sc?.other) for (let k = 0; k < P.length; k++) P[k] = A[k] + (sc.other[k] - A[k]) * t_; }

  function dots2d(c) {      // without WebGL: the dots on the sheet behind, as before
    const tone = sc.theme?.tone || (x => x), G = grow();
    for (const q of sc.groups) { c.globalAlpha = q.alpha; c.fillStyle = q.colors ? '' : tone(q.color); for (const i of q.live) if (visible(i)) { if (q.colors) c.fillStyle = tone(q.colors(i)); const r = q.size * K[i] * G; if (q.hollow) { c.save(); c.strokeStyle = c.fillStyle; c.fillStyle = sc.theme?.halo || '#fff'; c.lineWidth = 1.2; c.beginPath(); c.arc(X[i], Y[i], Math.max(.6, r - .6), 0, 7); c.fill(); c.stroke(); c.restore(); } else c.fillRect(X[i] - r, Y[i] - r, 2 * r, 2 * r); } }
    c.globalAlpha = 1;
  }

  function paint(now) {
    frame = 0; if (!W || !sc) return;
    if (gl?.lost()) { gl = null; mid.remove(); }
    const th = sc.theme || {}, tone = th.tone || (c => c), ink = th.ink || INK, halo = th.halo || '#fff', G = grow(), dpr = devicePixelRatio, busy = moving || idle.turning(), fly = busy && !!gl, look = [v.zoom, v.yaw, v.pitch, ...v.C, v.ox, v.oy, t_, sc.gain, !!sc.settle && busy, sc.live ? year : Math.floor(year)].join(), quick = !!sc.quick;
    // Behind: areas. Flat, the sheet just slides along until the map rests; in 3D it is redrawn a few times a second.
    const has = sc.under?.length || th.bg || !gl; let fresh = false;
    if (has && drawn?.look !== look) {
      if (fly && !quick && drawn && sc.flat && sc.under?.length) { const z = v.zoom / drawn.zoom, [x, y] = project(...drawn.C); back.style.transformOrigin = '0 0'; back.style.transform = `translate(${x - (W / 2 + drawn.ox) * z}px, ${y - (H / 2 + drawn.oy) * z}px) scale(${z})`; }
      else if (!fly || quick || !drawn || now - drawn.t > 180) {
        place(); fresh = inked = true; back.style.transform = ''; gb.setTransform(dpr, 0, 0, dpr, 0, 0); gb.globalAlpha = 1; gb.clearRect(0, 0, W, H); if (th.bg) { gb.fillStyle = th.bg; gb.fillRect(0, 0, W, H); }
        areas = (sc.under || []).flatMap(f => f(gb, { W, H, zoom: v.zoom, X, Y, K, visible, alive, project, gain: sc.gain ?? 1, rest: !busy, P, year, flat: sc.flat }) || []); gb.setLineDash([]); if (!gl) dots2d(gb);
        drawn = { look, t: now, zoom: v.zoom, C: [...v.C], ox: v.ox, oy: v.oy };
      }
    } else if (!has && inked) { inked = false; back.style.transform = ''; gb.setTransform(1, 0, 0, 1, 0, 0); gb.clearRect(0, 0, back.width, back.height); drawn = null; areas = []; }
    gl?.render({ ...v, W, H, R: scale(), asp: wide(), flat: sc.flat, year, grow: G, dpr, glow: !!th.glow, paper: bytes(halo).map(x => x / 255), mix: sc.other ? t_ : 0, fade: sc.fade ? sc.fade(v.zoom) : 1, gain: sc.bundled?.(v.zoom) ? 0 : sc.gain ?? 1, cut: Math.max(0, .62 - .26 * Math.log2(Math.max(.6, v.zoom)) - .5 * (sc.gain ?? 0)) });

    // In front: marks, own lines, shapes, names.
    g.setTransform(dpr, 0, 0, dpr, 0, 0); g.globalAlpha = 1; g.clearRect(0, 0, W, H);
    for (const l of sc.lines || []) { const a = l.a ? project(...l.a) : of(l.from), b = l.b ? project(...l.b) : of(l.to); g.globalAlpha = l.alpha ?? 1; g.strokeStyle = tone(l.color); g.lineWidth = l.width || 1; g.setLineDash(l.dash || []); g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke(); }
    g.setLineDash([]); g.globalAlpha = 1;
    for (const q of sc.paths || []) {      // a line that thickens towards now, with a square at its end
      const T = q.pts.filter(x => x[3] <= year).map(x => project(x[0], x[1], x[2])); g.strokeStyle = g.fillStyle = tone(q.color);
      for (let k = 1; k < T.length; k++) { g.lineWidth = 1 + 2 * k / T.length; g.beginPath(); g.moveTo(T[k - 1][0], T[k - 1][1]); g.lineTo(T[k][0], T[k][1]); g.stroke(); }
      if (T.length) { const [x, y] = T.at(-1); g.fillRect(x - 6, y - 6, 12, 12); g.strokeStyle = halo; g.lineWidth = 1.5; g.strokeRect(x - 6, y - 6, 12, 12); }
    }
    if (!fly) shy = cover(); const taken = shy ? [shy] : [], kit = { project, W, H, tone, halo, taken };
    const dim = !sc.axes ? 0 : sc.axesFade ? Math.min(1, Math.max(0, sc.axesFade(sc.other && !sliding ? t_ : 0))) : 1; if (dim) triad(g, sc.axes, { ...kit, dim, turn: sc.flat ? (x, y) => [x, -y, 0] : (x, y, z) => { const cx = Math.cos(v.yaw), sx = Math.sin(v.yaw), cy = Math.cos(v.pitch), sy = Math.sin(v.pitch), b = -x * sx + z * cx; return [x * cx + z * sx, -(y * cy - b * sy), y * sy + b * cy]; } });
    ends = dim ? poles(g, sc.axes, { ...kit, dim }) : []; if (sc.arrows) ends.push(...arrows(g, sc.arrows(v.zoom), kit));
    sc.at = (sc.shapes || []).map(q => { const s = project(q.xyz[0], q.xyz[1], q.xyz[2] || 0), r = (q.r || 5) * s[2] * G; g.beginPath(); g.moveTo(s[0], s[1] - r); g.lineTo(s[0] + r, s[1]); g.lineTo(s[0], s[1] + r); g.lineTo(s[0] - r, s[1]); g.closePath(); g.fillStyle = q.fill ? tone(q.fill) : halo; g.fill(); g.strokeStyle = tone(q.color); g.lineWidth = q.on ? 2.5 : 1.5; g.stroke(); return s; });
    for (const m of sc.marks || []) { const s = of(m.i); g.strokeStyle = m.color ? tone(m.color) : ink; g.lineWidth = m.width || 2; g.beginPath(); g.arc(s[0], s[1], m.ring * G, 0, 7); g.stroke(); }

    const title = (text, font, x, y, c, w) => stamp(g, { text, font, w }, x, y, c, halo);
    if (!fly || fresh) for (const a of areas) { a.font = `700 ${a.px || 14}px system-ui, sans-serif`; a.w = measure(g, a.font, a.text); const b = [a.x - a.w / 2 - 4, a.y - 10, a.x + a.w / 2 + 4, a.y + 10]; a.fits = free(taken, b, W, H); if (a.fits) taken.push(b); }
    const slip = drawn && back.style.transform ? new DOMMatrix(back.style.transform) : null;
    for (const a of areas) if (a.fits) { const q = slip ? slip.transformPoint({ x: a.x, y: a.y }) : a; title(a.text, a.font, q.x - a.w / 2, q.y, tone(a.color), a.w); }
    sc.titled = []; sc.shapes?.forEach((q, j) => {      // their names are kept inside the frame
      if (!q.text) return; const font = '600 13px system-ui, sans-serif', w = measure(g, font, q.text), [x0, y0] = sc.at[j], x = Math.max(4, Math.min(W - w - 4, x0 - w / 2));
      for (const y of [y0 - 16, y0 + 17, y0 - 32, y0 + 33]) { const b = [x - 2, y - 8, x + w + 2, y + 8]; if (free(taken, b, W, H)) { taken.push(b); sc.titled.push({ shape: j, text: q.text, box: b }); title(q.text, font, x, y, tone(q.color), w); break; } }
    });
    if (sc.over?.length) { place(); const was = taken.length, view = { W, H, zoom: v.zoom, X, Y, K, visible, alive, project, gain: sc.gain ?? 1, rest: !busy, P, year, flat: sc.flat, taken, moving: busy, tone, halo, ink }, made = sc.over.map(f => f(g, view) || []); hits = made.filter(m => m.hit); overs = [...made.filter(m => !m.hit).flat(), ...hits.flatMap(m => (m.rows || []).map(i => ({ i }))), ...(hits.length ? taken.slice(was).map(box => ({ box })) : [])]; for (const o of overs) if (o.box) taken.push(o.box); g.globalAlpha = 1; g.setLineDash([]); } else overs = hits = [];
    const told_ = new Set(overs.map(o => o.i)); let ride = true; if (!sc.labels) tags = [];
    else if (!fly || (!fingers.size && !running && !sliding && now - named > (moving ? 260 : 1400))) { named = now; ride = false; place(); grid = null; tags = names(g, sc.labels, { X, Y, K, visible: i => visible(i) && !told_.has(i) && (!sc.labels.now || sc.labels.now(i, year)), dot: i => size[i] * K[i] * G }, { W, H, zoom: v.zoom, flat: sc.flat, taken, before: new Set(tags.map(t => t.i)) }); }
    // Names that ride along drift into each other and over the edge: the lesser one steps aside. In the idle turn it stays away until the next choice, so nothing flickers.
    for (const t of tags) { const s = of(t.i); t.box = [s[0] + t.dx - 3, s[1] + t.dy - 8, s[0] + t.dx + t.w + 3, s[1] + t.dy + 8]; if (alive(t.i) && sc.shown[t.i] && !told_.has(t.i) && !(ride && (t.off || !free(taken, t.box, W, H)))) { if (ride) taken.push(t.box); stamp(g, t, s[0] + t.dx, s[1] + t.dy, sc.labels.quiet && !t.strong ? (th.bg ? '#8b98ad' : '#767676') : ink, halo); } else { t.box = null; if (idle.turning()) t.off = true; } }
    const me = aim && document.activeElement === canvas && labels().find(same); if (me) { const b = me.box; g.lineWidth = 2; g.strokeStyle = ink; g.strokeRect(b[0] - 2, b[1] - 2, b[2] - b[0] + 4, b[3] - b[1] + 4); }
  }
  const queue = () => { frame ||= requestAnimationFrame(paint); };
  let sliding = 0, jump = false;      // sliding: shows glide between two pictures; jump: the view is set at once
  let over_ = null, shy = null;      // an element that lies on the map, such as the key, and its place there: no names under it
  const cover = () => { if (!over_?.offsetParent) return null; const a = over_.getBoundingClientRect(), b = canvas.getBoundingClientRect(); return [a.left - b.left - 4, a.top - b.top - 4, a.right - b.left + 4, a.bottom - b.top + 4]; };
  let overs = [], hits = [];      // labels drawn by others
  let inked = false;      // something stands on the sheet behind; only wiping it resets this
  let kept = false;      // a zoom is under way that must keep the held show in the frame
  function stir() { moving = true; clearTimeout(rest); rest = setTimeout(() => { if (fingers.size) return stir(); moving = false; if (kept && !glide) { kept = false; if (held != null) centre(held); } queue(); }, REST); queue(); }

  // ---- picking: points sorted into squares of the screen, made when the map rests ----
  const CELL = 24;
  function squares() { place(); const w = Math.ceil(W / CELL) + 1, m = new Map(); for (let i = 0; i < X.length; i++) if (size[i] && visible(i)) { const k = Math.floor(Y[i] / CELL) * w + Math.floor(X[i] / CELL); if (!m.has(k)) m.set(k, []); m.get(k).push(i); } return { w, m }; }
  function pick(e, reach) {
    if (!sc) return null; const r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, pad = reach > 9 ? 8 : 0, on = t => t.box && x >= t.box[0] - pad && x <= t.box[2] + pad && y >= t.box[1] - pad && y <= t.box[3] + pad; let best = null, far = reach;      // a finger gets more room
    for (const m of hits) { const q = m.hit(x, y); if (q) return q; } const own = overs.find(t => (t.i != null || t.node) && on(t)); if (own) return own.i != null ? { i: own.i } : { node: own.node }; const end = ends.find(on); if (end) return end.pole ? { pole: end.pole } : { node: end.node }; const area = areas.find(t => t.node && t.fits && Math.abs(x - t.x) < t.w / 2 + 4 + pad && Math.abs(y - t.y) < 11 + pad); if (area) return { node: area.node };
    const named_ = sc.titled?.find(on); if (named_) return { shape: named_.shape }; const tagged = tags.find(on);
    (sc?.at || []).forEach((q, j) => { const d = Math.hypot(q[0] - x, q[1] - y); if (d < far) { far = d; best = { shape: j }; } });
    grid ||= squares(); const cx = Math.floor(x / CELL), cy = Math.floor(y / CELL);
    for (let a = cy - 1; a <= cy + 1; a++) for (let b = cx - 1; b <= cx + 1; b++) for (const i of grid.m.get(a * grid.w + b) || []) { const d = Math.hypot(X[i] - x, Y[i] - y) - (size[i] >= 3 ? 4 : 0); if (d < far) { far = d; best = { i }; } }      // the larger dots are easier to hit
    return tagged && far > 5 ? { i: tagged.i } : best;
  }
  const kindOf = q => (!q ? ['map', null] : q.i != null ? ['show', q.i] : q.pole ? ['axis', q.pole] : q.shape != null ? ['myth', q.shape] : [STEPS.includes(q.node[0]) ? 'group' : q.node[0], q.node]);
  // Every label one can go to with the keys: { q: as from pick, text, box }.
  const labels = () => [...overs.filter(o => o.box && (o.i != null || (o.node && o.text))).map(o => ({ q: o.i != null ? { i: o.i } : { node: o.node }, text: o.text || sc.labels?.name(o.i) || '', box: o.box })), ...tags.filter(t => t.box && alive(t.i) && sc.shown[t.i]).map(t => ({ q: { i: t.i }, text: t.text, box: t.box })), ...ends.filter(t => t.text).map(t => ({ q: t.pole ? { pole: t.pole } : { node: t.node }, text: t.text, box: t.box })),
    ...areas.filter(a => a.fits && a.node).map(a => ({ q: { node: a.node }, text: a.text, box: [a.x - a.w / 2 - 4, a.y - 10, a.x + a.w / 2 + 4, a.y + 10] })), ...(sc.titled || []).map(t => ({ q: { shape: t.shape }, text: t.text, box: t.box }))].filter(t => t.box[2] > 0 && t.box[3] > 0 && t.box[0] < W && t.box[1] < H);
  let aim = null, held_ = null;      // the label the keys stand on, and as it was last seen, should its name give way to others meanwhile
  const same = t => String(kindOf(t.q)) === String(kindOf(aim)), mid2 = b => [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2];

  // ---- moving ----
  const fingers = new Map(); let origin = [0, 0], press = 0, pressed = false, asks = false, hovering = false, moved = 0, spread = 0, middle = null, slide = false, tapped = { t: 0 };      // slide: shift or the right button moves the map in 3D
  function zoomAt(f, x, y) { if (!kept) kept = seen(); const z = Math.min(40, Math.max(0.4, v.zoom * f)), k = z / v.zoom, R = scale(), a = (x - W / 2 - v.ox) / R, d = (y - H / 2 - v.oy) / R, s = across(a - a / k, d - d / k); v.zoom = z; v.C = v.C.map((c, n) => c + s[n]); }
  const halt = () => { cancelAnimationFrame(glide); glide = 0; };
  canvas.addEventListener('contextmenu', e => e.preventDefault());      // the pointer and the keys ask for the menu themselves, see lift and keydown
  const menu = (q, x, y) => { idle.touch(); onhover?.(null); hovering = false; onmenu?.(...kindOf(q), x, y); };
  canvas.addEventListener('pointerdown', e => {
    halt(); idle.touch(); aim = null; asks = e.button === 2 || (MAC && e.ctrlKey && e.button === 0); slide = e.shiftKey || e.button === 2; fingers.set(e.pointerId, [e.clientX, e.clientY]); canvas.setPointerCapture(e.pointerId); clearTimeout(press);
    if (fingers.size > 1) { moved = 99; spread = 0; return; } moved = 0; pressed = false; origin = [e.clientX, e.clientY];
    if (onmenu && e.pointerType !== 'mouse') press = setTimeout(() => { if (fingers.size === 1 && moved < SLOP(e)) { pressed = true; menu(pick(e, 20), e.clientX, e.clientY); } }, PRESS);      // a long press neither turns nor picks
  });
  const SLOP = e => (e.pointerType === 'mouse' ? 5 : 9);      // a finger is never quite still
  let over = 0, mouse = [0, 0], since = null;      // since: where the mouse stood when the map changed under it; nothing is hovered until it has left that place
  const parked = e => { mouse = [e.clientX, e.clientY]; if (since && Math.hypot(mouse[0] - since[0], mouse[1] - since[1]) > 4) since = null; return !!since; };
  canvas.addEventListener('pointermove', e => {
    const last = fingers.get(e.pointerId);
    if (!last) { if (e.pointerType === 'mouse' && !parked(e) && !moving && !sliding && sc) { cancelAnimationFrame(over); over = requestAnimationFrame(() => { if (since) return; const q = pick(e, 9); hovering = !!q; if (q) idle.touch(); canvas.style.cursor = q ? 'pointer' : 'grab'; onhover?.(q, e); }); } return; }
    const dx = e.clientX - last[0], dy = e.clientY - last[1]; fingers.set(e.pointerId, [e.clientX, e.clientY]); if (pressed) return; idle.touch(); moved = Math.max(moved, Math.hypot(e.clientX - origin[0], e.clientY - origin[1]));
    if (fingers.size === 2) {
      const [a, b] = [...fingers.values()], s = Math.hypot(a[0] - b[0], a[1] - b[1]), r = canvas.getBoundingClientRect(), m = [(a[0] + b[0]) / 2 - r.left, (a[1] + b[1]) / 2 - r.top];
      if (spread) { zoomAt(s / spread, ...m); pan(m[0] - middle[0], m[1] - middle[1]); } spread = s; middle = m; stir();
    } else if (moved > SLOP(e)) { clearTimeout(press); hovering = false; onhover?.(null); if (sc.flat || slide) pan(dx, dy); else { v.yaw += dx * 0.008; v.pitch = Math.min(1.5, Math.max(-1.5, v.pitch + dy * 0.008)); } stir(); }
  });
  const lift = e => {
    if (!fingers.delete(e.pointerId)) return; spread = 0; clearTimeout(press); idle.touch(); if (e.pointerType === 'mouse') { since = mouse = [e.clientX, e.clientY]; hovering = false; onhover?.(null); } if (e.type !== 'pointerup' || pressed || moved > SLOP(e)) return; if (asks) return menu(pick(e, 9), e.clientX, e.clientY); if (e.button > 0) return;
    const q = pick(e, e.pointerType === 'mouse' ? 9 : 20), twice = q?.i != null && tapped.i === q.i && e.timeStamp - tapped.t < 400; tapped = { i: q?.i, t: e.timeStamp }; if (q) onpick(q, twice);
  };
  canvas.addEventListener('pointerup', lift); canvas.addEventListener('pointercancel', lift);
  canvas.addEventListener('pointerleave', () => { cancelAnimationFrame(over); hovering = false; if (!fingers.size) onhover?.(null); });
  canvas.addEventListener('wheel', e => { e.preventDefault(); if (!sc) return; halt(); idle.touch(); const r = canvas.getBoundingClientRect(); zoomAt(Math.exp(-e.deltaY * 0.0014), e.clientX - r.left, e.clientY - r.top); stir(); }, { passive: false });
  // ---- keys: from label to label ----
  const STEP = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
  canvas.addEventListener('keydown', e => {
    if (!sc || e.altKey || e.metaKey || e.ctrlKey) return; const all = labels(), me = aim && (all.find(same) || held_), way = STEP[e.key], r = canvas.getBoundingClientRect(), asked = e.key === 'ContextMenu' || (e.key === 'F10' && e.shiftKey);
    if (way) {
      const [x, y] = me ? mid2(me.box) : [W / 2, H / 2], far = t => { const [a, b] = mid2(t.box), dx = a - x, dy = b - y, on = dx * way[0] + dy * way[1], off = Math.abs(dx * way[1]) + Math.abs(dy * way[0]); return me ? (t === me || on < 4 ? 1e9 : on + 2.5 * off) : Math.hypot(dx, dy); };
      const next = all.reduce((p, t) => (far(t) < (p ? far(p) : 1e9) ? t : p), null); if (next) { aim = next.q; held_ = next; told.textContent = next.text; }
    } else if (asked) { const b = me?.box; menu(me ? aim : null, r.left + (b ? Math.max(0, b[0]) : W / 2), r.top + (b ? Math.min(H, b[3]) : H / 2)); }
    else if (e.key === 'Enter' || e.key === ' ') { if (me) onpick(aim, false); }
    else if (e.key === '+' || e.key === '=' || e.key === '-') { halt(); zoomAt(e.key === '-' ? 1 / 1.3 : 1.3, W / 2, H / 2); stir(); }
    else if (e.key === 'Escape' && aim) aim = null; else return;
    e.preventDefault(); idle.touch(); queue();
  });
  for (const t of ['focus', 'blur']) canvas.addEventListener(t, () => queue());
  const look_ = new ResizeObserver(() => queue());
  const watch = new ResizeObserver(() => { if (hovering) { hovering = false; onhover?.(null); } since = mouse; W = box.clientWidth; H = box.clientHeight; const d = devicePixelRatio; for (const c of [canvas, back]) { c.width = W * d; c.height = H * d; } gl?.size(W * d, H * d); drawn = null; grid = null; queue(); }); watch.observe(box);

  // The part of the map one can see: not what is scrolled away or under the card.
  function room() {
    const r = canvas.getBoundingClientRect(), t = (canvas.closest('#tab') || document.documentElement).getBoundingClientRect(), a = [Math.max(0, t.left - r.left), Math.max(0, t.top - r.top), Math.min(W, t.right - r.left), Math.min(H, t.bottom - r.top)];
    return a[2] - a[0] > 80 && a[3] - a[1] > 80 ? a : [0, 0, W, H];
  }
  const still_ = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
  // A turn is still while anything else moves the map, and while the map compares two states.
  const idle = createIdle({ box, may: () => !!sc && !sc.flat && !sc.arrows && (!sc.other || !!sliding), held: () => fingers.size > 0 || !!glide || !!sliding || !!running || hovering || (!!aim && document.activeElement === canvas), turn: a => { v.yaw += a; grid = null; queue(); }, settle: () => { grid = null; queue(); } });
  function glideTo(to) {
    if (jump) { v = { ...v, ...to }; return; } halt(); const from = { ...v, C: [...v.C] }, t0 = performance.now(), still = matchMedia('(prefers-reduced-motion: reduce)').matches; to = { ...from, ...to };
    const step = t => {
      const k = still ? 1 : Math.min(1, Math.max(0, (t - t0) / 420)), e = k * k * (3 - 2 * k), mix = (a, b) => a + (b - a) * e;
      v = { yaw: mix(from.yaw, to.yaw), pitch: mix(from.pitch, to.pitch), zoom: from.zoom * (to.zoom / from.zoom) ** e, C: from.C.map((c, n) => mix(c, to.C[n])), ox: mix(from.ox, to.ox), oy: mix(from.oy, to.oy) }; stir(); glide = k < 1 ? requestAnimationFrame(step) : 0;
    };
    glide = requestAnimationFrame(step);
  }
  const given = (to, use) => { const keep = v; v = { ...v, ...to }; const out = use(); v = keep; return out; };      // how things would look from there
  // Does point i stay in the frame while the view turns all the way round and tilts all the way up and down?
  function stays(i, to, r, m) {
    return given(to, () => { for (let t = -1.5; t <= 1.51; t += .5) for (let a = 0; a < 48; a++) { v.pitch = t; v.yaw = a / 48 * 2 * Math.PI; const [x, y] = of(i); if (x < r[0] + m || x > r[2] - m || y < r[1] + m || y > r[3] - m) return false; } return true; });
  }
  // Moves the turning point towards a show only as far as needed for it to stay in the frame through every turn: at its widest it touches the
  // edge. The rest of the map then swings as much as it can. all: turn around the show itself. Flat, the map only slides the show into view.
  let held = null;
  function centre(i, all = false, zoom = v.zoom) {
    if (!sc || !W) return; held = i; const r = room(), m = 26, to = { zoom, ox: (r[0] + r[2]) / 2 - W / 2, oy: (r[1] + r[3]) / 2 - H / 2 }, at = t => v.C.map((c, k) => c + (P[3 * i + k] - c) * t);
    if (all || sc.flat && zoom !== v.zoom) return glideTo({ ...to, C: at(1) });
    if (sc.flat) return reveal(i);
    let lo = 0, hi = 1; if (stays(i, { ...to, C: at(0) }, r, m)) hi = 0; else for (let n = 0; n < 14; n++) { const t = (lo + hi) / 2; if (stays(i, { ...to, C: at(t) }, r, m)) hi = t; else lo = t; }
    if (hi || zoom !== v.zoom || Math.abs(to.ox - v.ox) + Math.abs(to.oy - v.oy) > 1) glideTo({ ...to, C: at(hi) });
  }
  function reveal(i) { if (!sc || !W) return; const r = room(), m = 36, [x, y] = of(i), dx = Math.min(r[2] - m, Math.max(r[0] + m, x)) - x, dy = Math.min(r[3] - m, Math.max(r[1] + m, y)) - y; if (Math.abs(dx) + Math.abs(dy) > 1) glideTo({ ox: v.ox + dx, oy: v.oy + dy }); }
  // After a zoom: if the show the view was centred for was in sight when the zoom began, keep it from leaving in a turn.
  const seen = () => { if (held == null || !sc || sc.flat) return false; const [x, y] = of(held), r = room(); return x > r[0] && y > r[1] && x < r[2] && y < r[3]; };

  return {
    box, zoomed: () => v.zoom, gl: () => !!gl, view: () => ({ ...v }), centre, goto: (i, z = 4) => centre(i, false, Math.max(v.zoom, z)),
    // slide: { keep: row or null, rows }: the picture is another one. The shows glide from where they stand on the screen to their new places; the
    // view is chosen at once so that the show to keep stays in the frame, else so that all rows fit.
    draw(next, slide = null) {
      const from = slide && sc && W && !next.other ? (place(), { X: X.slice(), Y: Y.slice(), shown: sc.shown }) : null; cancelAnimationFrame(sliding); sliding = 0;
      if (sc && sc.flat !== next.flat) v = { ...v, zoom: 1, C: [0, 0, 0], ox: 0, oy: 0 }; sc = next; if (from) t_ = 0; load();
      if (from) {
        halt(); const now_ = still_(); jump = true; if (slide.keep != null) { const k = slide.keep; v = { ...v, zoom: Math.min(v.zoom, 6) }; if (sc.flat) v.C = [P[3 * k], P[3 * k + 1], 0]; else centre(k); } else this.fit(slide.rows); jump = false;
        if (!now_) { const R = scale(), n = P.length / 3, o = new Float32Array(3 * n); for (let i = 0; i < n; i++) { if (!from.shown[i]) { o.set(P.subarray(3 * i, 3 * i + 3), 3 * i); continue; } const s = across((from.X[i] - W / 2 - v.ox) / R, (from.Y[i] - H / 2 - v.oy) / R); for (let k = 0; k < 3; k++) o[3 * i + k] = v.C[k] + s[k]; }
          sc.other = o; t_ = 1; load(); const t0 = performance.now(), go = t => { const k = Math.min(1, Math.max(0, (t - t0) / 1100)); t_ = 1 - k * k * (3 - 2 * k); if (k >= 1) { t_ = 0; sc.other = null; sliding = 0; load(); } else { blend(); sliding = requestAnimationFrame(go); } stir(); }; sliding = requestAnimationFrame(go); }
      } drawn = null; grid = null; queue(); idle.wake(); }, again() { drawn = null; queue(); },      // what stands behind has changed by itself
    mix(t) { t_ = t; blend(); stir(); },      // 0: where the shows are; 1: where sc.other puts them
    idle(on) { if (on != null) idle.set(on); return idle.on(); }, turning: () => idle.turning(), avoid(el) { over_ = el; look_.disconnect(); if (el) look_.observe(el); queue(); },
    gain(x) { if (sc) { sc.gain = x; queue(); } },
    year(y, ms = 600) {
      if (y != null && y !== year) idle.touch();      // the shader does the fading; the names wait until the years pause
      if (y == null) { cancelAnimationFrame(running); running = 0; year = ALL; return queue(); }
      if (year === ALL) { year = y; return queue(); } const from = year, t0 = performance.now(); cancelAnimationFrame(running);
      const step = t => { const k = Math.min(1, (t - t0) / ms); year = from + (y - from) * k; running = k < 1 ? requestAnimationFrame(step) : 0; stir(); }; running = requestAnimationFrame(step);
    },
    // Glides to the rows when few of them are in sight, as after a filter.
    frame(rows) { if (!W || !rows.length) return; place(); const r = room(), seen = rows.filter(i => X[i] > r[0] && X[i] < r[2] && Y[i] > r[1] && Y[i] < r[3]).length; if (seen < Math.min(4, rows.length) || seen < rows.length * .25) this.fit(rows); },
    fit(rows) {
      held = null; rows = rows.filter(i => sc?.shown[i]); if (!W || !rows.length) return; const C = [0, 1, 2].map(k => rows.reduce((a, i) => a + P[3 * i + k], 0) / rows.length), start = { yaw: 0.5, pitch: 0.3, zoom: 1, C, ox: 0, oy: 0 }, q = (l, p) => l[Math.min(l.length - 1, Math.floor(p * l.length))];
      given(start, () => { const S = rows.map(of), xs = S.map(s => s[0]).sort((a, b) => a - b), ys = S.map(s => s[1]).sort((a, b) => a - b), b = [q(xs, .01), q(ys, .01), q(xs, .99), q(ys, .99)], R = scale(), s = across(((b[0] + b[2]) / 2 - W / 2) / R, ((b[1] + b[3]) / 2 - H / 2) / R);
        start.C = C.map((c, k) => c + s[k]); start.zoom = Math.min(12, Math.max(.6, Math.min(W * .88 / Math.max(20, b[2] - b[0]), H * .88 / Math.max(20, b[3] - b[1])))); });
      glideTo(start);
    },
    release() { held = null; },
    groupsAt: () => { const r = canvas.getBoundingClientRect(); return ends.filter(t => t.node).map(t => ({ node: t.node, x: r.left + (t.box[0] + t.box[2]) / 2, y: r.top + (t.box[1] + t.box[3]) / 2 })); },
    poles: () => { const r = canvas.getBoundingClientRect(); return ends.filter(t => t.pole).map(t => ({ pole: t.pole, x: r.left + (t.box[0] + t.box[2]) / 2, y: r.top + (t.box[1] + t.box[3]) / 2 })); },
    named: () => tags.map(t => t.i),
    where: i => { const r = canvas.getBoundingClientRect(), s = of(i); return { x: r.left + s[0], y: r.top + s[1] }; }, whereShape: j => { const r = canvas.getBoundingClientRect(), s = sc.at[j]; return { x: r.left + s[0], y: r.top + s[1] }; },
    destroy() { idle.end(); look_.disconnect(); clearTimeout(press); cancelAnimationFrame(frame); cancelAnimationFrame(sliding); cancelAnimationFrame(running); halt(); clearTimeout(rest); watch.disconnect(); box.remove(); },
  };
}
