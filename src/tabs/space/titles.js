// Titles for every show within a radius of the pinned one, gathered into small knots. Who is inside and which knot a show is in come from the full vectors;
// only where a title stands comes from the picture. Who is inside is worked out again only when the pin, the layer or the radius changes (between two shows: a few
// times a second while the point slides); titles choose their places when the view rests and about three times a second while it moves, and ride along in between.
import { blob, drawNames, gather, hull, LOOSE, neighbours, placeNames, SECOND, within } from './neighbours.js';


export function createTitles(lab, { onchange }) {
  let on = true, r = null, count = 25, home = null, sc = null, open = null, placed = [], tags = [], when = 0, kept = new Map(), slid = null, colour = new Map(), stay = false, told = '', shades = new Map();
  const name = lab.title;
  const second = i => lab.pins().find(j => j !== i);

  // ---- who is inside ----
  const radius = (S, i) => { const { order, dist } = S.near(i), far = dist[order[Math.min(149, order.length - 1)]]; return Math.min(far, r != null && home === S.id ? r : dist[order[Math.min(count, order.length) - 1]] + 1e-6); };
  const state = (S, i, take = null, was = null) => neighbours(S, i, take == null ? { radius: radius(S, i), was } : { count: take, was });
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
    const edge = (rows, c, R, color) => {      // at true distance the radius is a ball; in a projection, the outline of the shows inside it
      const ball = q.main.i != null && k.near > .98; g.save(); g.lineWidth = 1.5; g.strokeStyle = color; g.fillStyle = color; g.setLineDash([5, 5]); g.beginPath();
      if (ball) { const d = Math.max(.7, 3.2 - (c[2] ? 3.2 - 3.2 / c[2] : 0)), a = R * k.S; g.arc(c[0], c[1], a * 3.2 / Math.sqrt(Math.max(.3, d * d - a * a)) * k.R, 0, 7); }
      else { const h = hull([...rows, c]); if (h.length > 2) { const mx = h.reduce((s, p) => s + p[0], 0) / h.length, my = h.reduce((s, p) => s + p[1], 0) / h.length, o = h.map(p => { const l = Math.hypot(p[0] - mx, p[1] - my) || 1, f = 1 + 16 / l; return [mx + (p[0] - mx) * f, my + (p[1] - my) * f]; }); o.forEach((p, n) => { const e = o[(n + 1) % o.length], m = [(p[0] + e[0]) / 2, (p[1] + e[1]) / 2]; if (!n) { const z = o.at(-1); g.moveTo((z[0] + p[0]) / 2, (z[1] + p[1]) / 2); } g.quadraticCurveTo(p[0], p[1], m[0], m[1]); }); g.closePath(); } }
      g.globalAlpha = .035; g.fill(); g.globalAlpha = .5; g.stroke(); g.restore();
    };
    edge([...dots.values()].filter(d => d.w > .5).map(d => d.at), centre, q.main.R, '#191919'); if (q.other) edge(q.other.members.map(m => k.place(m.i)), k.place(q.other.i), q.other.R, SECOND);
    for (const [s, w] of q.parts) if (w > .02) for (const G of s.groups) { const far = open != null && s === q.main && open !== G.id; blob(g, G.rows.map(i => dots.get(i).at), { color: G.color, alpha: (far ? .05 : .13) * w }); }
    for (const [i, d] of dots) { const G = q.main.of.get(i), c = d.at; g.globalAlpha = Math.max(.15, d.w); g.fillStyle = G?.color || LOOSE; const stays = q.parts.length === 2 && q.parts[0][0].S !== q.parts[1][0].S && q.parts.every(x => x[0].at.has(i)); g.beginPath(); g.arc(c[0], c[1], (stays ? 6.5 : 4.2) * Math.min(1.5, c[2]), 0, 7); g.fill(); if (stays) { g.strokeStyle = '#191919'; g.lineWidth = 1.5; g.stroke(); } }
    if (q.other) for (const m of q.other.members) { const c = dots.get(m.i)?.at || k.place(m.i), both = q.main.at.has(m.i); g.globalAlpha = both ? 1 : .7; g.strokeStyle = both ? '#191919' : SECOND; g.lineWidth = both ? 2 : 1.3; g.beginPath(); g.arc(c[0], c[1], both ? 7.5 : 4.5, 0, 7); g.stroke(); }
    g.globalAlpha = 1; tell(q);
  }

  function over(k, at) {
    if (!seen) return; const q = seen, spot = i => shades.get(i)?.at || k.place(i); if (!k.moving || at - when > 330) { tags = placeNames({ g: k.g, W: k.W, H: k.H, near: q.main, at: spot, name, taken: k.taken, skip: new Set(lab.pins()), open, second: q.other, memory: kept }); when = at; }
    placed = drawNames({ g: k.g, names: tags, at: spot, open, alpha: i => Math.max(.25, shades.get(i)?.w ?? (q.other?.at.has(i) ? .85 : 0)) });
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
