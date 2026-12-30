// Experiment 3: one show held still while its surroundings change from one layer to another.
import { h, picker } from '../../core/dom.js';
import { legend, SPACES, swatch } from '../../lib3d/map.js';
import { KEEP, RANK, rgb } from './spaces.js';
import { pca } from './maths.js';
import { lay } from './two.js';

export const other = (lab, from) => { const to = lab.get('to'); return lab.layers.includes(to) && to !== from ? to : from === 'theme' ? 'genre' : 'theme'; };
export const target = (lab, from) => picker('to', SPACES.filter(([l]) => lab.layers.includes(l) && l !== from), other(lab, from), v => lab.put('to', v));

export function layers(lab) {
  const N = 50, bar = h('div'); let pair = null, pin = null, loop = true, timer = 0, sets = null;
  const now = () => (lab.layers.includes(lab.layer_()) ? lab.layer_() : 'whole');
  function sway() { clearTimeout(timer); if (loop) lab.stage.play(lab.stage.t() > .5 ? 0 : 1, 3400, () => { timer = setTimeout(sway, 1300); }); }
  const stop = () => { loop = false; clearTimeout(timer); draw(); };
  function draw() {
    if (!pair || !sets) return; const [A, B] = pair, nm = l => lab.layerName(l).toLowerCase(), a = nm(A.id), b = nm(B.id);
    bar.replaceChildren(h('div', { class: 'controls' }, target(lab, A.id), h('button', { type: 'button', class: 'go', 'aria-pressed': String(loop), onclick: () => { loop = !loop; if (loop) sway(); else { clearTimeout(timer); lab.stage.stop(); } draw(); } }, loop ? 'Stop the loop' : 'Loop')));
    lab.say([h('b', {}, `${sets.stay.length} of the 50 shows nearest in ${a} are still among the 50 nearest in ${b}`), ` (chance alone: about ${(N * N / A.rows.length).toFixed(1)}). Here shows really move: another text of theirs is compared. The new layer was first turned as a whole to fit the old one around ${lab.name(pin)}, so what moves has moved against the rest.`]);
    lab.list([['stay', `Near in both`], ['leave', `Near in ${a} only`], ['come', `Near in ${b} only`]].map(([k, t]) => [h('h2', { style: `color:${KEEP[k]}` }, `${t} (${sets[k].length})`), sets[k].slice(0, 12).map(lab.button)]));
    lab.key(lab.titles.wanted() ? legend(['Colours are the knots inside the radius. Titles come and go with the layer; large dots with a dark edge are inside it in both.']) : legend([[swatch(KEEP.stay), 'near in both'], [swatch(KEEP.leave), `near in ${a} only`], [swatch(KEEP.come), `near in ${b} only`], [swatch(RANK.rest), 'the rest']]));
  }
  return {
    controls: bar, wants: ['layer'], colours: false, lists: true, layers: () => [now(), other(lab, now())], at: () => (lab.stage.t() > .5 ? 1 : 0),
    pose([A, B], i) {
      clearTimeout(timer); pair = [A, B]; pin = i; const a = A.near(i), b = B.near(i), na = a.order.slice(0, 120), nb = b.order.slice(0, 120), here = [...new Set([...na, ...nb])].filter(j => A.has[j] && B.has[j]);
      const L = lay(A, B, pca(here.map(A.vec), 12, 30).dirs, pca(here.map(B.vec), 12, 30).dirs, A.vec(i), B.vec(i), here), kind = j => (a.rank[j] <= N ? (b.rank[j] <= N ? 'stay' : 'leave') : b.rank[j] <= N ? 'come' : null);
      const by = k => A.rows.concat(B.rows.filter(j => !A.has[j])).filter(j => j !== i && kind(j) === k), best = j => Math.min(a.rank[j], b.rank[j]); sets = { stay: by('stay'), leave: by('leave'), come: by('come') }; for (const k in sets) sets[k].sort((p, q) => best(p) - best(q));
      const far = [0, 1].map(w => here.map(j => Math.hypot(...L.spot(j, w))).sort((p, q) => p - q)[Math.floor(here.length * .8)]), s = 1 / Math.max(...far), plain = lab.titles.wanted(), size = new Float32Array(lab.n).fill(1.6), streak = new Float32Array(lab.n).fill(.15); if (!plain) for (const [k, r] of [['leave', 4], ['come', 4], ['stay', 5.5]]) for (const j of sets[k]) { size[j] = r; streak[j] = .9; } size[i] = 7;
      const rest = A.rows.filter(j => B.has[j] && j !== i && !kind(j)), named = k => sets[k].slice(0, 11), fade = { stay: () => 1, leave: t => 1 - 1.4 * t, come: t => 1.4 * t - .4 }, mixed = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10].flatMap(n => ['stay', 'leave', 'come'].flatMap(k => (named(k)[n] != null ? [{ i: named(k)[n], text: lab.name(named(k)[n]), color: KEEP[k], fade: fade[k] }] : [])));
      const scale = a.far / b.far; lab.stage.show({ order: [...rest, ...sets.leave, ...sets.come, ...sets.stay, i], trueS: 1 / a.far, inside: { states: [[A, i], [B, i]] }, at: t => ({ ...L.at(t), S: s }), load: { P: L.P, Q: L.Q, size, streak, color: j => rgb(j === i ? RANK.pin : kind(j) && !plain ? KEEP[kind(j)] : RANK.rest, j === i ? 1 : kind(j) && !plain ? .95 : .22), dist: [a.dist, b.dist.map(x => x * scale)], has: [A.has, B.has] },
        names: [{ i, text: lab.name(i), strong: true }, ...mixed], rings: [{ i, r: 11 }], ties: ['stay', 'leave', 'come'].flatMap(k => sets[k].slice(0, 12).map(j => ({ i: j, color: KEEP[k], fade: fade[k] }))) }, 0);
      draw(); if (loop) timer = setTimeout(sway, 900);
    },
    replay: () => { loop = true; sway(); draw(); }, touch: () => { if (loop) stop(); }, halt: stop, end: () => clearTimeout(timer),
  };
}
