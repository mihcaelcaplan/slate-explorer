// Neighbours on the map: the shows nearest to the pinned one in the full vectors of the layer, each with its title. The picture squashes distances, so true
// neighbours lie scattered: showing that is the point. Who is near, the knots and the places of the names come from src/tabs/space/neighbours.js.
import { h } from '../../core/dom.js';
import { measure, stamp } from '../../lib3d/labels.js';
import { blob, drawNames, neighbours, openSpaces, placeNames } from '../space/neighbours.js';

const FROM = 5, TO = 150, USUAL = 25;
// count(): how many shows, as kept in the address, or null. A number of shows is kept and not a radius, since distances run differently in each layer.
export function createAround({ pool, count, put, changed, again }) {
  const word = h('span'), bar = h('input', { type: 'range', min: FROM, max: TO, 'data-k': 'radius', 'aria-label': 'Radius of the neighbourhood, as a number of shows' }), slot = h('span', { class: 'radius' }, bar, word);
  const layers = {}, memory = new Map(); let near = null, other = null, names = null, when = 0, open = null, held = null, wait = 0;
  const many = () => held ?? Math.max(FROM, Math.min(TO, count() || USUAL)), say = () => { bar.value = many(); word.textContent = near?.members.length ? `${near.members.length} shows within ${near.R.toFixed(2)}` : ''; };
  // null while a layer loads; false if it cannot be had
  function space(l) { if (layers[l] === undefined) { layers[l] = null; openSpaces(pool).then(all => all.layer(l)).then(x => { layers[l] = x; changed(); }, e => { console.warn('No neighbours:', e.message); layers[l] = false; }); } return layers[l]; }
  bar.addEventListener('input', () => { held = +bar.value; clearTimeout(wait); wait = setTimeout(() => { const v = held; held = null; put(v === USUAL ? null : v); }, 140); word.textContent = `${held} shows`; });
  const at = w => i => [w.X[i], w.Y[i]];
  return {
    knot: id => near?.groups.find(G => G.id === id), slot, stop: () => clearTimeout(wait), step: d => put(Math.max(FROM, Math.min(TO, Math.round(many() * (d > 0 ? 1.5 : 1 / 1.5))))), press(id) { open = open === id ? null : id; when = 0; again(); },
    // k: the pinned row; second: another pinned row, whose own neighbours are named faintly. -> null, or what neighbours() returns, plus `second`
    around(layer, k, second) {
      const S = space(layer); if (!S || !S.has[k]) return near = null; if (near?.i !== k || near.S !== S) { open = null; memory.clear(); } near = neighbours(S, k, { count: many(), was: near }); other = second != null && S.has[second] ? neighbours(S, second, { count: many() }) : null; when = 0; say(); return { ...near, second: other };
    },
    under: (g, w) => { if (near) for (const G of near.groups) blob(g, G.rows.map(at(w)), { color: w.tone ? w.tone(G.color) : G.color, alpha: open == null || open === G.id ? .13 : .04 }); return []; },
    over(g, w) {
      if (!near) return []; const now = performance.now(), own = [];
      for (const i of [near.i, other?.i]) if (i != null) {      // the pinned shows' own titles come first, beside their dots
        const t = { text: near.S.title(i), font: '700 14px system-ui, sans-serif' }; t.w = measure(g, t.font, t.text); const x = w.X[i] + 14 + t.w < w.W ? w.X[i] + 14 : w.X[i] - 14 - t.w, y = w.Y[i], b = [x - 3, y - 9, x + t.w + 3, y + 9]; w.taken.push(b, [w.X[i] - 11, y - 11, w.X[i] + 11, y + 11]); own.push({ box: b, i, t, x, y }); } if (!w.moving || !names || now - when > 330) { names = placeNames({ g, W: w.W, H: w.H, near, at: at(w), taken: w.taken, skip: new Set(own.map(q => q.i)), second: other, open, memory }); when = now; }
      const boxes = drawNames({ g, names, at: at(w), open, paper: w.halo, tone: w.tone }).map(b => (b.knot ? { box: b.box, node: ['knot', b.knot.id], text: b.knot.text } : { box: b.box, i: b.i })); g.globalAlpha = 1;
      for (const q of own) stamp(g, q.t, q.x, q.y, w.ink || '#191919', w.halo || '#fff'); return [...own.map(q => ({ box: q.box, i: q.i })), ...boxes];
    },
  };
}
