// Neighbours on the map: every show within a radius of the pinned one, in the full vectors of the layer, with its title. The picture squashes distances, so
// true neighbours lie scattered: showing that is the point. Who is near, the knots and the titles are the Space tab's (src/tabs/space).
import { h } from '../../core/dom.js';
import { openSpaces } from '../space/spaces.js';
import { createTitles } from '../space/titles.js';

export function createAround({ pool, name, year, n, pins, pick, get, put, changed }) {
  const lab = { p: null, n, name, year, pins, pick }, word = h('span', {}, ''), bar = h('input', { type: 'range', min: 0, max: 1000, 'data-k': 'radius', 'aria-label': 'Radius of the neighbourhood' }), slot = h('span', { class: 'radius' }, bar, word);
  let spaces = null, layers = {}, titles = null, S = null, i = null, span = [0, 1.4], said = null;
  const say = q => { word.textContent = q.main.members.length ? `${q.main.members.length} shows within ${q.main.R.toFixed(2)}` : ''; };
  // Loads the space of a layer when first wanted; returns null meanwhile.
  function ready(layer) {
    if (layers[layer]) return layers[layer] === 'waits' ? null : layers[layer]; layers[layer] = 'waits';
    spaces ||= openSpaces(pool); spaces.then(async all => { lab.p = all.p; titles ||= createTitles(lab, { onchange(q, { slider }) { said = q; span = slider; if (document.activeElement !== bar || !bar.matches(':active')) bar.value = 1000 * (q.main.R - span[0]) / (span[1] - span[0]); say(q); } }); layers[layer] = await all.layer(layer); changed(); }).catch(e => { console.error(e); layers[layer] = 'waits'; });
    return null;
  }
  const kit = (g, w) => ({ ...w, g, t: 0, near: 0, R: 1, S: 1, place: k => [w.X[k], w.Y[k], w.K[k]] });
  // -> null while loading, or the neighbourhood of row k: { members: [{ i, d }], groups: [{ rows, color, text }], of, R }
  function around(layer, k) {
    S = ready(layer); i = k; if (!S || !S.has[k]) return null; const [l, r] = get().split(':'); titles.radius(l === layer && +r > 0 ? +r : null, layer); titles.scene({ inside: { states: [[S, k], [S, k]] } }); const q = titles.state(S, k); return q;
  }
  const widen = r => { const x = Math.max(span[0], Math.min(span[1], r)); titles.radius(x, S.id); return x; };
  let wait = 0; bar.addEventListener('input', () => { const x = widen(span[0] + (span[1] - span[0]) * bar.value / 1000); say({ main: titles.state(S, i) }); clearTimeout(wait); wait = setTimeout(() => put(`${S.id}:${x.toFixed(3)}`), 160); });
  return {
    around, slot, under: (g, w) => { titles.under(kit(g, w)); return []; },
    over: (g, w) => { titles.over(kit(g, w), performance.now()); return { hit(x, y) { const t = titles.hit(x, y); return !t ? null : t.knot ? { node: ['knot', t.knot.id] } : { i: t.i }; } }; },
    // By a tenth of the scale wider or narrower.
    step: d => { if (S && said) put(`${S.id}:${widen(said.main.R + d * (span[1] - span[0]) / 10).toFixed(3)}`); }, press: id => { const G = said?.main.groups.find(q => q.id === id); if (G) titles.press(G); }, stop: () => clearTimeout(wait),
  };
}
