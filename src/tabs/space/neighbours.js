// Who is near a show, which knots they form, what to call the knots, and where their names fit on any picture. For every tab that wants titled neighbours:
// nothing here knows about a tab, the store or the page. Nearness, membership and knots come from the full vectors of one layer, never from the picture.
//
//   const spaces = await openSpaces(pool)              pool: ctx.pool. Read once however often it is asked for. Throws when the Space data is older than the map (see scripts/space/build.sh).
//   const layer = await spaces.layer('genre')          whole, hook, genre, engine, character_question, theme or story. layer.has[i]: 0 when show i has no text there; ask before pinning.
//   const near = neighbours(layer, i, { count: 25 })   or { radius: .8 }. i: row in the pool. Up to 150 shows; radius wins over count. Kept, so cheap to ask again.
//     near.R                                           the radius, a distance between vectors of length 1 (0 to 2). Distances run differently per layer: do not carry a radius over, carry the count.
//     near.members   [{ i, d }]                        nearest first, d the true distance
//     near.groups    [{ id, rows, text, color, middle }]   the knots, largest first: rows nearest first, text its name, middle its most typical show
//     near.loose     [i]                               members in no knot;   near.of: Map row -> knot;   near.at: Map row -> place in members
//   const names = placeNames({ g, W, H, near, at })    at(i) -> [x, y] on the screen, whatever the projection. Call it when the view rests or a few times a second, not every frame.
//   const boxes = drawNames({ g, names, at })          every frame: names keep their place beside their dot. boxes: [{ i | knot, box: [x0, y0, x1, y1] }] for tapping.
//   blob(g, G.rows.map(at), { color: G.color, alpha: .13 })   a soft tint round a knot G; draw it before the dots and names
//
// For Whole this can differ a little from core/taste-maths near(), which adds shared genres to the texts.
// Say on screen: knots are handy slices, not islands. They stand no further apart than slices of a shapeless cloud (see knots.js).
import { measure, stamp } from '../../lib3d/labels.js';
import { common, knots, within } from './knots.js';
export { openSpaces } from './spaces.js';
export { within } from './knots.js';

const FONT = 'system-ui, sans-serif', PAD = 3;
export const TINT = ['#b3204d', '#1d4ed8', '#0f766e', '#b45309', '#7a48bd', '#15803d', '#be185d', '#0369a1', '#92400e', '#4d7c0f', '#6d28d9', '#475569'], LOOSE = '#555555', SECOND = '#64748b';

export const hull = pts => { const p = [...pts].sort((a, b) => a[0] - b[0] || a[1] - b[1]), turn = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]), half = l => { const h = []; for (const q of l) { while (h.length > 1 && turn(h.at(-2), h.at(-1), q) <= 0) h.pop(); h.push(q); } h.pop(); return h; }; return p.length < 3 ? p : [...half(p), ...half(p.reverse())]; };
const sheet = document.createElement('canvas'), soft = sheet.getContext('2d');      // drawn solid on a sheet of its own first: see-through, line and filling would darken where they meet
export function blob(g, points, { color, alpha = .13, pad = 11 }) {
  if (!points.length) return; const c = g.canvas, m = g.getTransform(), q = hull(points); if (sheet.width !== c.width || sheet.height !== c.height) { sheet.width = c.width; sheet.height = c.height; }
  soft.setTransform(1, 0, 0, 1, 0, 0); soft.clearRect(0, 0, c.width, c.height); soft.setTransform(m); soft.strokeStyle = soft.fillStyle = color; soft.lineJoin = soft.lineCap = 'round'; soft.lineWidth = 2 * pad; soft.beginPath(); q.forEach((x, k) => (k ? soft.lineTo(x[0], x[1]) : soft.moveTo(x[0], x[1]))); if (q.length === 1) soft.lineTo(q[0][0] + .1, q[0][1]); soft.closePath(); soft.stroke(); soft.fill();
  g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = alpha; g.drawImage(sheet, 0, 0); g.restore();
}

// ---- members and knots ----
const dot = (a, b) => { let s = 0; for (let k = 0; k < a.length; k++) s += a[k] * b[k]; return s; }, kept = new WeakMap();
// members: [{ i, d }], nearest first. was: an earlier answer, whose colours are kept where most of a knot is the same.
export function gather(layer, members, was = null) {
  const rows = members.map(m => m.i), at = new Map(rows.map((i, n) => [i, n])), K = knots(layer.vec, rows), of = new Map(), free = new Set(TINT), groups = K.groups.map(g => ({ rows: g, said: common(g, rows.filter(i => !g.includes(i)), layer.terms, layer.often) }));
  for (const G of groups) { let best = null, n = 0; for (const o of was?.groups || []) { const c = G.rows.filter(i => o.set.has(i)).length; if (c > n && free.has(o.color)) { n = c; best = o; } } if (best && n * 2 >= G.rows.length) { G.color = best.color; free.delete(G.color); } }
  groups.forEach((G, k) => {
    G.color ||= [...free][0] || LOOSE; free.delete(G.color); G.id = k; G.set = new Set(G.rows); G.rows.sort((a, b) => at.get(a) - at.get(b)); G.rows.forEach(i => of.set(i, G));
    let top = -Infinity; for (const i of G.rows) { let s = 0; for (const j of G.rows) if (j !== i) s += dot(layer.vec(i), layer.vec(j)); if (s > top) { top = s; G.middle = i; } } G.text = G.said.join(', ') || `around ${layer.title(G.middle)}`;
  });
  return { layer, S: layer, members, groups, of, loose: K.loose, at };
}
export function neighbours(layer, i, { radius = null, count = 25, was = null } = {}) {
  const { order, dist } = layer.near(i), last = n => (n < 1 ? -1 : dist[order[Math.min(n, order.length) - 1]] + 1e-6), R = radius != null ? Math.min(radius, last(150)) : last(Math.min(count, 150)); if (!kept.has(layer)) kept.set(layer, new Map());
  const memo = kept.get(layer), key = `${i}/${R.toFixed(5)}`; if (!memo.has(key)) { memo.set(key, { ...gather(layer, within(order, dist, R), was), i, R }); if (memo.size > 40) memo.delete(memo.keys().next().value); } return memo.get(key);
}

// ---- names on a picture ----
// g: the canvas it will be drawn on (to measure text); W, H: its size in CSS pixels; near: from neighbours(); at(i) -> [x, y].
// name(i): what to call a show;  taken: boxes to keep clear, [[x0, y0, x1, y1]];  skip: Set of rows that have a name already (the pinned show itself is always skipped);
// open: id of a knot to show in full, the others folded;  second: another neighbours() answer, named faintly where there is room;
// memory: a Map of yours, the same one each time, so that names stay where they are when they can;  most: how many titles at most.
export function placeNames({ g, W, H, near, at, name = near.S.title, taken: before = [], skip = new Set(), open = null, second = null, memory = new Map(), most = null }) {
  const phone = W < 500, room = most ?? Math.round(Math.max(phone ? 14 : 20, W * H / (phone ? 9500 : 11000))), taken = before.map(b => [...b]), done = new Set([...skip, near.i]), out = [], dots = near.members.map(m => at(m.i));
  const fits = b => b[0] >= 2 && b[1] >= 2 && b[2] <= W - 2 && b[3] <= H - 2 && !taken.some(t => b[0] < t[2] && b[2] > t[0] && b[1] < t[3] && b[3] > t[1]), covers = b => dots.some(c => c[0] > b[0] - 3 && c[0] < b[2] + 3 && c[1] > b[1] - 2 && c[1] < b[3] + 2);
  const put = (t, [x0, y0], places, key) => { const had = memory.get(key); for (const clear of [true, false]) for (const [dx, dy, lead] of had ? [had, ...places] : places) { const x = x0 + dx, y = y0 + dy, b = [x - PAD, y - t.h / 2, x + t.w + PAD, y + t.h / 2]; if (!fits(b) || clear && covers(b)) continue; taken.push(b); out.push({ ...t, dx, dy, lead }); memory.set(key, [dx, dy, lead]); return true; } memory.delete(key); return false; };      // first a place that covers no dot, then any
  const round = (w, gap) => { const p = [[gap, 0], [-gap - w, 0], [-w / 2, -gap - 6], [-w / 2, gap + 6]]; for (const d of [24, 38, 54, 72, 92]) for (let a = 0; a < 12; a++) { const x = Math.cos(a / 6 * Math.PI) * d * 1.3, y = Math.sin(a / 6 * Math.PI) * d; p.push([x > 5 ? x : x < -5 ? x - w : -w / 2, y, true]); } return p; };
  if (memory.size > 400) memory.clear();
  // First the knots' names, on the side that looks away from the middle of the picture; then titles, the nearest of each knot first.
  for (const G of near.groups) { const mid = middle(G, at), font = `700 ${phone ? 12 : 13}px ${FONT}`, w = measure(g, font, `${G.text} +88`), ys = G.rows.map(i => at(i)[1]), top = Math.min(...ys) - mid[1] - 20, low = Math.max(...ys) - mid[1] + 20; put({ knot: G, text: G.text, font, w: w + 10, h: 20, color: G.color }, mid, [...(mid[1] < H / 2 ? [top, low] : [low, top]).flatMap(y => [0, -40, 40, -80, 80].map(x => [x - w / 2, y])), ...round(w, 14)], `k${G.color}`); }
  const total = Math.max(1, near.members.length), list = near.members.map((m, n) => { const G = near.of.get(m.i); return { i: m.i, n, G, turn: (G ? G.rows.indexOf(m.i) : 0) - (open != null && G?.id === open ? 1000 : 0) }; }).filter(m => !done.has(m.i) && (open == null || !m.G || m.G.id === open || m.turn < 1)).sort((a, b) => a.turn - b.turn || a.n - b.n); let n = 0;
  for (const m of list) { if (n >= room) break; const c = at(m.i); if (c[0] < 0 || c[1] < 0 || c[0] > W || c[1] > H) continue; const close = m.n / total, font = `${close < .34 ? 700 : close < .67 ? 600 : 400} ${close < .34 ? 13 : 12}px ${FONT}`, text = name(m.i), w = measure(g, font, text); if (put({ i: m.i, text, font, w, h: 15, color: m.G?.color || LOOSE }, c, round(w, 8), `i${m.i}`)) { n++; done.add(m.i); } }
  if (second && open == null) for (const m of second.members) { if (n >= room + (phone ? 0 : 6)) break; if (near.at.has(m.i) || done.has(m.i)) continue; const font = `400 11.5px ${FONT}`, text = name(m.i), w = measure(g, font, text); if (put({ i: m.i, text, font, w, h: 14, color: SECOND }, at(m.i), round(w, 7).slice(0, 16), `i${m.i}`)) n++; }
  for (const t of out) if (t.knot) { const more = t.knot.rows.filter(i => !done.has(i)).length; t.full = t.text + (more ? ` +${more}` : ''); } return out;
}
const middle = (G, at) => { let x = 0, y = 0; for (const i of G.rows) { const c = at(i); x += c[0]; y += c[1]; } return [x / G.rows.length, y / G.rows.length]; };

// alpha(i): how strongly a title shows;  open: as above;  paper: the colour behind the words;  tone(color): for a dark look
export function drawNames({ g, names, at, open = null, alpha = () => 1, paper = '#fff', tone = c => c }) {
  const boxes = [];
  for (const t of names) {
    const c = t.knot ? middle(t.knot, at) : at(t.i), x = c[0] + t.dx, y = c[1] + t.dy, a = t.knot ? 1 : alpha(t.i), color = tone(t.color); g.globalAlpha = a;
    if (t.knot) { const w = measure(g, t.font, t.full) + 12, on = open === t.knot.id; g.fillStyle = on ? color : paper; g.strokeStyle = color; g.lineWidth = 1.4; g.beginPath(); g.roundRect(x, y - 10, w, 20, 10); g.fill(); g.stroke(); g.font = t.font; g.textBaseline = 'middle'; g.textAlign = 'left'; g.fillStyle = on ? paper : color; g.fillText(t.full, x + 6, y + .5); boxes.push({ knot: t.knot, box: [x, y - 11, x + w, y + 11] }); continue; }
    if (t.lead) { g.strokeStyle = color; g.lineWidth = .8; g.globalAlpha = .55 * a; g.beginPath(); g.moveTo(c[0], c[1]); g.lineTo(x > c[0] ? x - 1 : x + t.w < c[0] ? x + t.w + 1 : c[0], y); g.stroke(); g.globalAlpha = a; }
    stamp(g, { text: t.text, font: t.font, w: t.w }, x, y, color, paper); boxes.push({ i: t.i, box: [x - 2, y - 8, x + t.w + 2, y + 8] });
  }
  g.globalAlpha = 1; return boxes;
}
