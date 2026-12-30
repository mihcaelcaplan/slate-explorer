// Titles for every show within a radius of the pinned one, gathered into small knots. Who is inside and which knot a show is in come from the full vectors;
// only where a title stands comes from the picture. Who is inside is worked out again only when the pin, the layer or the radius changes (between two shows: a few
// times a second while the point slides); titles choose their places when the view rests and about three times a second while it moves, and ride along in between.
import { measure, stamp } from '../../lib3d/labels.js';
import { common, knots, within } from './knots.js';

const TINT = ['#b3204d', '#1d4ed8', '#0f766e', '#b45309', '#7a48bd', '#15803d', '#be185d', '#0369a1', '#92400e', '#4d7c0f', '#6d28d9', '#475569'], LOOSE = '#555555', SECOND = '#64748b', FONT = 'system-ui, sans-serif', PAD = 3;
const hull = pts => { const p = [...pts].sort((a, b) => a[0] - b[0] || a[1] - b[1]), turn = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]), half = l => { const h = []; for (const q of l) { while (h.length > 1 && turn(h.at(-2), h.at(-1), q) <= 0) h.pop(); h.push(q); } h.pop(); return h; }; return p.length < 3 ? p : [...half(p), ...half(p.reverse())]; };
function blob(g, pts, pad) {      // a soft outline: the hull drawn with a fat round pen
  const q = hull(pts); g.lineJoin = g.lineCap = 'round'; g.beginPath(); q.forEach((x, k) => (k ? g.lineTo(x[0], x[1]) : g.moveTo(x[0], x[1]))); if (q.length === 1) g.lineTo(q[0][0] + .1, q[0][1]); g.closePath(); g.lineWidth = 2 * pad; g.stroke(); g.fill();
}
const area = document.createElement('canvas'), soft = area.getContext('2d');

export function createTitles(lab, { onchange }) {
  let on = true, r = null, count = 25, home = null, sc = null, open = null, placed = [], tags = [], when = 0, kept = new Map(), slid = null, colour = new Map(), stay = false, told = '', shades = new Map();
  const memo = new Map(), twice = new Map(); lab.p.shows.forEach(x => twice.set(x.title, (twice.get(x.title) || 0) + 1)); const name = i => lab.name(i) + (twice.get(lab.name(i)) > 1 && lab.year(i) ? ` (${lab.year(i)})` : '');
  const second = i => lab.pins().find(j => j !== i);

  // ---- who is inside ----
  const radius = (S, i) => { const { order, dist } = S.near(i), far = dist[order[Math.min(149, order.length - 1)]]; return Math.min(far, r != null && home === S.id ? r : dist[order[Math.min(count, order.length) - 1]] + 1e-6); };
  function gather(S, members, was) {      // members: [{ i, d }], nearest first; was: the state before, whose tints are kept where most of a knot is the same
    const rows = members.map(m => m.i), K = knots(S.vec, rows), of = new Map(), free = new Set(TINT), old = was?.groups || [], groups = K.groups.map(g => ({ rows: g, said: common(g, rows.filter(i => !g.includes(i)), S.terms, S.often) })).filter(g => g.rows.length);
    for (const g of groups) { let best = null, n = 0; for (const o of old) { const c = g.rows.filter(i => o.set.has(i)).length; if (c > n && free.has(o.color)) { n = c; best = o; } } if (best && n * 2 >= g.rows.length) { g.color = best.color; free.delete(g.color); } }
    groups.forEach((g, k) => { g.color ||= [...free][0] || LOOSE; free.delete(g.color); g.set = new Set(g.rows); const at = new Map(rows.map((i, n) => [i, n])); g.rows.sort((a, b) => at.get(a) - at.get(b)); g.middle = g.rows.map(i => [g.rows.reduce((s, j) => s + (i === j ? 0 : S.vec(i).reduce((t, x, q) => t + x * S.vec(j)[q], 0)), 0), i]).sort((a, b) => b[0] - a[0])[0][1]; g.text = g.said.join(', ') || `around ${name(g.middle)}`; g.id = k; g.rows.forEach(i => of.set(i, g)); });
    return { S, members, groups, of, loose: K.loose, at: new Map(members.map((m, n) => [m.i, n])) };
  }
  function state(S, i, take = null, was = null) {
    const R = take == null ? radius(S, i) : S.near(i).dist[S.near(i).order[Math.max(0, take - 1)]] + 1e-6, key = `${S.id}/${i}/${take ?? R.toFixed(4)}`; let q = memo.get(key);
    if (!q) { q = { ...gather(S, take === 0 ? [] : within(S.near(i).order, S.near(i).dist, R), was), i, R }; memo.set(key, q); if (memo.size > 40) memo.delete(memo.keys().next().value); } return q;
  }
  function sliding(t) {      // around a point between shows, scaled to length 1 so that distances mean the same as from a show
    const { S, point } = sc.inside, w = point(t), key = `${S.id}/${w}/${r}/${count}`; if (slid?.key === key) return slid; const now = performance.now(); if (slid && slid.sc === sc && now - slid.when < 260) { stay = true; return slid; } stay = false;
    const sim = w.map(([i]) => S.near(i).sim); let l = 0; for (const [i, x] of w) for (const [j, y] of w) l += x * y * (i === j ? 1 : S.near(i).sim[j]); l = Math.sqrt(Math.max(1e-9, l)); const dist = new Float32Array(lab.n).fill(9), rows = []; for (const j of S.rows) { let s = 0; for (let k = 0; k < w.length; k++) s += w[k][1] * sim[k][j]; dist[j] = Math.sqrt(Math.max(0, 2 - 2 * s / l)); }
    rows.push(...S.rows); rows.sort((a, b) => dist[a] - dist[b]); const R = Math.min(dist[rows[149]], r != null && home === S.id ? r : dist[rows[count - 1]] + 1e-6);      // a point between shows is nearer to everything than a show is, so by default it takes in the same number, not the same distance
    slid = { ...gather(S, within(rows, dist, R), slid?.sc === sc ? slid : null), key, sc, R, when: now, i: null }; return slid;
  }
  // What counts at playhead t: [[state, how strongly]], and the second pin's own radius.
  function now(t) {
    if (sc.inside.point) { const q = sliding(t); return { parts: [[q, 1]], main: q }; } const [[A, i], [B, j]] = sc.inside.states, a = state(A, i), b = A === B ? state(B, j) : state(B, j, a.members.length, a), main = t > .5 ? b : a;
    const k = A === B && i !== j && t < 1 ? null : second(main.i), other = k != null && main.S.has[k] ? state(main.S, k, null) : null; return { parts: a === b ? [[a, 1]] : [[a, 1 - t], [b, t]], main, other };
  }

  // ---- drawing ----
  let seen = null;
  function under(k) {      // the radius, the knots' tints and the dots, below the names
    const { g } = k, q = now(k.t); seen = q; shades = new Map(); const dots = new Map(), centre = q.main.i == null ? k.shot(k.turned(sc.inside.spot(k.t)).map(x => x * k.S)) : k.place(q.main.i);
    for (const [s, w] of q.parts) for (const m of s.members) { const d = dots.get(m.i); if (d) d.w = Math.min(1, d.w + w); else dots.set(m.i, { w }); } for (const [i, d] of dots) d.at = k.place(i); shades = dots;
    if (area.width !== g.canvas.width || area.height !== g.canvas.height) { area.width = g.canvas.width; area.height = g.canvas.height; } const layer = (alpha, draw) => { const s = devicePixelRatio; soft.setTransform(1, 0, 0, 1, 0, 0); soft.clearRect(0, 0, area.width, area.height); soft.setTransform(s, 0, 0, s, 0, 0); draw(soft); g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = alpha; g.drawImage(area, 0, 0); g.restore(); };
    const edge = (rows, c, R, color) => {      // at true distance the radius is a ball; in a projection, the outline of the shows inside it
      const ball = q.main.i != null && k.near > .98; g.save(); g.lineWidth = 1.5; g.strokeStyle = color; g.fillStyle = color; g.setLineDash([5, 5]); g.beginPath();
      if (ball) { const d = Math.max(.7, 3.2 - (c[2] ? 3.2 - 3.2 / c[2] : 0)), a = R * k.S; g.arc(c[0], c[1], a * 3.2 / Math.sqrt(Math.max(.3, d * d - a * a)) * k.R, 0, 7); }
      else { const h = hull([...rows, c]); if (h.length > 2) { const mx = h.reduce((s, p) => s + p[0], 0) / h.length, my = h.reduce((s, p) => s + p[1], 0) / h.length, o = h.map(p => { const l = Math.hypot(p[0] - mx, p[1] - my) || 1, f = 1 + 16 / l; return [mx + (p[0] - mx) * f, my + (p[1] - my) * f]; }); o.forEach((p, n) => { const e = o[(n + 1) % o.length], m = [(p[0] + e[0]) / 2, (p[1] + e[1]) / 2]; if (!n) { const z = o.at(-1); g.moveTo((z[0] + p[0]) / 2, (z[1] + p[1]) / 2); } g.quadraticCurveTo(p[0], p[1], m[0], m[1]); }); g.closePath(); } }
      g.globalAlpha = .035; g.fill(); g.globalAlpha = .5; g.stroke(); g.restore();
    };
    edge([...dots.values()].filter(d => d.w > .5).map(d => d.at), centre, q.main.R, '#191919'); if (q.other) edge(q.other.members.map(m => k.place(m.i)), k.place(q.other.i), q.other.R, SECOND);
    for (const [s, w] of q.parts) if (w > .02) for (const G of s.groups) { const far = open != null && s === q.main && open !== G.id; layer((far ? .05 : .13) * w, c => { c.strokeStyle = c.fillStyle = G.color; blob(c, G.rows.map(i => dots.get(i).at), 11); }); }
    for (const [i, d] of dots) { const G = q.main.of.get(i), c = d.at; g.globalAlpha = Math.max(.15, d.w); g.fillStyle = G?.color || LOOSE; const stays = q.parts.length === 2 && q.parts[0][0].S !== q.parts[1][0].S && q.parts.every(x => x[0].at.has(i)); g.beginPath(); g.arc(c[0], c[1], (stays ? 6.5 : 4.2) * Math.min(1.5, c[2]), 0, 7); g.fill(); if (stays) { g.strokeStyle = '#191919'; g.lineWidth = 1.5; g.stroke(); } }
    if (q.other) for (const m of q.other.members) { const c = dots.get(m.i)?.at || k.place(m.i), both = q.main.at.has(m.i); g.globalAlpha = both ? 1 : .7; g.strokeStyle = both ? '#191919' : SECOND; g.lineWidth = both ? 2 : 1.3; g.beginPath(); g.arc(c[0], c[1], both ? 7.5 : 4.5, 0, 7); g.stroke(); }
    g.globalAlpha = 1; tell(q);
  }

  function lay(k) {
    const { g, W, H } = k, q = seen, taken = k.taken.map(b => [...b]), items = [], phone = W < 500, room = Math.round(Math.max(phone ? 14 : 20, W * H / (phone ? 9500 : 11000))), pins = new Set(lab.pins().concat(q.main.i ?? [])), fits = b => b[0] >= 2 && b[1] >= 2 && b[2] <= W - 2 && b[3] <= H - 2 && !taken.some(t => b[0] < t[2] && b[2] > t[0] && b[1] < t[3] && b[3] > t[1]);
    const at = i => shades.get(i)?.at || k.place(i), show = q.main.groups.map(G => ({ G, mid: G.rows.map(at).reduce((s, c) => [s[0] + c[0] / G.rows.length, s[1] + c[1] / G.rows.length], [0, 0]) })), out = [];
    const spots = q.main.members.map(m => at(m.i));      // dots a name should not cover, if there is another place
    const put = (t, x0, y0, gap, places, key) => { const had = kept.get(key), all = had ? [had, ...places] : places; for (const clear of [true, false]) for (const [dx, dy, lead] of all) { const x = x0 + dx, y = y0 + dy, b = [x - PAD, y - t.h / 2, x + t.w + PAD, y + t.h / 2]; if (!fits(b) || clear && spots.some(c => c[0] > b[0] - 3 && c[0] < b[2] + 3 && c[1] > b[1] - 2 && c[1] < b[3] + 2)) continue; taken.push(b); out.push({ ...t, dx, dy, lead, key }); kept.set(key, [dx, dy, lead]); return true; } kept.delete(key); return false; };
    const round = (w, gap) => { const p = [[gap, 0], [-gap - w, 0], [-w / 2, -gap - 6], [-w / 2, gap + 6]]; for (const d of [24, 38, 54, 72, 92]) for (let a = 0; a < 12; a++) { const x = Math.cos(a / 6 * Math.PI) * d * 1.3, y = Math.sin(a / 6 * Math.PI) * d; p.push([x > 5 ? x : x < -5 ? x - w : -w / 2, y, true]); } return p; };
    // First the knots' names, at the side of the knot that looks away from the middle of the picture; then titles, the nearest of each knot first.
    for (const { G, mid } of show) { const font = `700 ${phone ? 12 : 13}px ${FONT}`, text = G.text, w = measure(g, font, `${text} +88`), ys = G.rows.map(i => at(i)[1]), top = Math.min(...ys) - mid[1] - 20, low = Math.max(...ys) - mid[1] + 20, side = mid[1] < H / 2 ? [top, low] : [low, top]; put({ knot: G, text, font, w: w + 10, h: 20, color: G.color }, mid[0], mid[1], 0, [...side.flatMap(y => [0, -40, 40, -80, 80].map(x => [x - w / 2, y])), ...round(w, 14)], `k${G.color}`); }
    const list = q.main.members.map((m, n) => { const G = q.main.of.get(m.i); return { ...m, n, G, turn: (G ? G.rows.indexOf(m.i) : 0) - (open != null && G?.id === open ? 1000 : 0) }; }).filter(m => !pins.has(m.i) && (open == null || !m.G || m.G.id === open || m.turn < 1)).sort((a, b) => a.turn - b.turn || a.n - b.n); let n = 0; const total = Math.max(1, q.main.members.length);
    for (const m of list) { if (n >= room) break; const close = m.n / total, size = close < .34 ? 13 : 12, font = `${close < .34 ? 700 : close < .67 ? 600 : 400} ${size}px ${FONT}`, text = name(m.i), w = measure(g, font, text), c = at(m.i); if (c[0] < 0 || c[1] < 0 || c[0] > W || c[1] > H) continue; if (put({ i: m.i, text, font, w, h: 15, color: m.G?.color || LOOSE }, c[0], c[1], 8, round(w, 8), `i${m.i}`)) { n++; items.push(m.i); } }
    if (q.other && open == null) for (const m of q.other.members) { if (n >= room + (phone ? 0 : 6)) break; if (q.main.at.has(m.i) || pins.has(m.i)) continue; const font = `400 11.5px ${FONT}`, text = name(m.i), w = measure(g, font, text), c = k.place(m.i); if (put({ i: m.i, text, font, w, h: 14, color: SECOND }, c[0], c[1], 7, round(w, 7).slice(0, 16), `i${m.i}`)) n++; }
    const named = new Set([...items, ...pins]); for (const t of out) if (t.knot) { const more = t.knot.rows.filter(i => !named.has(i)).length; t.full = t.text + (more ? ` +${more}` : ''); } if (kept.size > 400) kept = new Map(); tags = out;
  }
  function over(k, at) {
    if (!seen) return; if (!k.moving || at - when > 330) { lay(k); when = at; } const { g } = k; placed = []; const q = seen;
    for (const t of tags) {
      const c = t.knot ? t.knot.rows.map(i => shades.get(i)?.at || k.place(i)).reduce((s, x) => [s[0] + x[0] / t.knot.rows.length, s[1] + x[1] / t.knot.rows.length], [0, 0]) : shades.get(t.i)?.at || k.place(t.i), x = c[0] + t.dx, y = c[1] + t.dy, alpha = t.knot ? 1 : Math.max(.25, shades.get(t.i)?.w ?? (q.other?.at.has(t.i) ? .85 : 0)); g.globalAlpha = alpha;
      if (t.lead && !t.knot) { g.strokeStyle = t.color; g.lineWidth = .8; g.globalAlpha = .55 * alpha; g.beginPath(); g.moveTo(c[0], c[1]); g.lineTo(x > c[0] ? x - 1 : x + t.w < c[0] ? x + t.w + 1 : c[0], y); g.stroke(); g.globalAlpha = alpha; }
      if (t.knot) { const text = t.full, w = measure(g, t.font, text) + 12, on = open === t.knot.id; g.fillStyle = on ? t.color : '#fff'; g.strokeStyle = t.color; g.lineWidth = 1.4; g.beginPath(); g.roundRect(x, y - 10, w, 20, 10); g.fill(); g.stroke(); g.font = t.font; g.textBaseline = 'middle'; g.textAlign = 'left'; g.fillStyle = on ? '#fff' : t.color; g.fillText(text, x + 6, y + .5); placed.push({ knot: t.knot, box: [x, y - 11, x + w, y + 11] }); }
      else { stamp(g, { text: t.text, font: t.font, w: t.w }, x, y, t.color, '#fff'); placed.push({ i: t.i, box: [x - 2, y - 8, x + t.w + 2, y + 8] }); }
    } g.globalAlpha = 1;
  }
  function tell(q) { const key = [q.main.S.id, q.main.i, q.main.R.toFixed(4), q.main.members.length, q.main.key || '', q.other?.i, q.other?.members.length, open].join('|'); if (key === told) return; told = key; onchange(q, { open, name, slider: ends(q) }); }
  const ends = q => { const S = (sc?.inside ? q.main : q.parts[0][0]).S, i = q.main.i ?? sc.inside.point(0)[0][0], { order, dist } = S.near(i); return [Math.max(.05, dist[order[0]] * .8), dist[order[149]] ?? 1.4]; };

  return {
    on: () => on && !!sc?.inside, wanted: () => on, set(x) { on = x; open = null; told = ''; }, moving: () => on && stay,
    scene(s) { if (!sc || JSON.stringify(s.inside?.states?.map(x => [x[0].id, x[1]])) !== JSON.stringify(sc.inside?.states?.map(x => [x[0].id, x[1]]))) open = null; sc = s; told = ''; when = 0; stay = false; },
    // The radius is a distance in one layer. In another, where distances run differently, it starts again at the 25 nearest.
    radius(x, layer) { r = x; home = layer; open = null; when = 0; }, now: () => seen, under, over,
    hit(x, y) { for (const p of [...placed].reverse()) if (x >= p.box[0] - 2 && x <= p.box[2] + 2 && y >= p.box[1] - 3 && y <= p.box[3] + 3) return p; return null; },
    // A knot's name opens it: all its titles, the others folded. Pressed again, one walks to its most typical show.
    // For a scene that draws its own neighbours (morph.js): the sets of a layer, and the words beside the slider.
    state, name, tell(q) { seen = q; told = ''; tell(q); }, stop() { seen = null; placed = []; },
    press(G) { if (!sc?.inside) return lab.pick(G.middle); if (open === G.id) lab.pick(G.middle); else { open = G.id; when = 0; told = ''; } }, close() { open = null; when = 0; told = ''; },
  };
}
