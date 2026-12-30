// Experiment 3: one show held still while its surroundings change from one layer to another.
import { h, picker, tag } from '../../core/dom.js';
import { legend, SPACES, swatch } from '../../lib3d/map.js';
import { KEEP, RANK, rgb } from './spaces.js';
import { common } from './knots.js';
import { pca } from './maths.js';
import { morphScene } from './morph.js';
import { lay } from './two.js';

export const other = (lab, from) => { const to = lab.get('to'); return lab.layers.includes(to) && to !== from ? to : from === 'theme' ? 'genre' : 'theme'; };
export const target = (lab, from) => picker('to', SPACES.filter(([l]) => lab.layers.includes(l) && l !== from), other(lab, from), v => lab.put('to', v));

const NEAR = { whole: 'the shows are alike as a whole', hook: 'the stories begin alike', genre: 'the same sort of show in the same sort of world', engine: 'the stories run the same way', character_question: 'the leads face the same inner problem', theme: 'the shows ask the same thing underneath', story: 'the same story, whatever the setting' };
const WAY = { whole: 'taken whole', hook: 'by hook', genre: 'by genre', engine: 'by engine', character_question: 'by question', theme: 'by theme', story: 'by engine, question and theme' }, cap = t => t[0].toUpperCase() + t.slice(1);
const some = (l, n = 3) => (l.length <= n ? l.length > 1 ? `${l.slice(0, -1).join(', ')} and ${l.at(-1)}` : l[0] : `${l.slice(0, n).join(', ')} and ${l.length - n} more`);

export function layers(lab) {
  const caption = h('p', { class: 'space-caption', 'aria-live': 'off' }), endsRow = h('div', { class: 'space-ends' }), under = endsRow; let lines = null, step = -1, states = null;
  // One sentence for each part of the morph.
  function tick(t) { if (!lines) return; const n = t < .1 ? 0 : t < .44 ? 1 : t < .56 ? 2 : t < .94 ? 3 : 4; if (n !== step) { step = n; caption.replaceChildren(...lines[n]); lab.titles.tell({ main: states[n < 3 ? 0 : 1], parts: [[states[0], 1], [states[1], 0]] }); } }
  function morph() {
    const [A, B] = pair, i = pin, a = lab.titles.state(A, i), b = lab.titles.state(B, i, a.members.length, a), nm = S => WAY[S.id], t = lab.stage.scene()?.flat ? lab.stage.t() : 0; clearTimeout(timer); states = [a, b]; step = -1;
    if (a.members.length < 3) { lines = null; caption.replaceChildren(`Only ${a.members.length} show${a.members.length === 1 ? ' is' : 's are'} inside this radius ${nm(A)}. Widen it to see neighbours change.`); lab.titles.tell({ main: a, parts: [[a, 1], [b, 0]] }); sets = { stay: [], leave: a.members.map(m => m.i), come: [] }; draw(); return; }
    const M = morphScene(lab, A, B, i, a, b), share = (S, q) => common(q.members.map(m => m.i), [], S.terms, S.often, 3), n = a.members.length, words = w => (w.length ? ['share ', h('b', {}, w.join(', '))] : ['share no word that sets them apart']), names = l => some(l.map(lab.titles.name), innerWidth < 760 ? 2 : 3); sets = M.sets;
    lines = [[`${cap(nm(A))}, the ${n} shows nearest to ${lab.name(i)} `, ...words(share(A, a)), '.'], [h('b', { style: `color:${KEEP.leave}` }, sets.leave.length ? `${sets.leave.length} leave: ` : 'None leaves. '), sets.leave.length ? `${names(sets.leave)} ${sets.leave.length > 1 ? 'are' : 'is'} near ${nm(A)} only.` : ''],
      [h('b', { style: `color:${KEEP.stay}` }, sets.stay.length ? `${sets.stay.length} stay${sets.stay.length === 1 ? 's' : ''}: ` : 'None stays. '), sets.stay.length ? `${names(sets.stay)}, near both ways.` : `No show is near both ${nm(A)} and ${nm(B)}.`], [h('b', { style: `color:${KEEP.come}` }, `${sets.come.length} arrive: `), sets.come.length ? `${names(sets.come)} ${sets.come.length > 1 ? 'are' : 'is'} near ${nm(B)} only.` : 'nobody new.'],
      [`${cap(nm(B))}, the ${n} nearest `, ...words(share(B, b)), `. ${sets.stay.length ? `${sets.stay.length} of them ${sets.stay.length > 1 ? 'were' : 'was'} near ${nm(A)} too` : `None was near ${nm(A)}`}.`]];
    endsRow.replaceChildren(...[[A, `${n} near ${nm(A)}`], [B, `${sets.stay.length} of them still near ${nm(B)}`]].map(([S, count]) => h('div', {}, h('b', {}, lab.layerName(S.id)), h('span', {}, ` near means ${NEAR[S.id]}`), h('span', { class: 'muted' }, count)))); lab.stage.show(M.scene, t); tick(t); draw(); if (loop) timer = setTimeout(sway, t ? 300 : 1600);
  }
  const N = 50, bar = h('div'); let pair = null, pin = null, loop = true, timer = 0, sets = null;
  const now = () => (lab.layers.includes(lab.layer_()) ? lab.layer_() : 'whole');
  function sway() { clearTimeout(timer); if (loop) lab.stage.play(lab.stage.t() > .5 ? 0 : 1, lab.titles.wanted() ? 7000 : 3400, () => { timer = setTimeout(sway, lab.titles.wanted() ? 2600 : 1300); }); }
  const stop = () => { loop = false; clearTimeout(timer); draw(); };
  function draw() {
    if (!pair || !sets) return; const [A, B] = pair, nm = l => lab.layerName(l).toLowerCase(), a = nm(A.id), b = nm(B.id);
    bar.replaceChildren(h('div', { class: 'controls' }, target(lab, A.id), h('button', { type: 'button', class: 'go', 'aria-pressed': String(loop), onclick: () => { loop = !loop; if (loop) sway(); else { clearTimeout(timer); lab.stage.stop(); } draw(); } }, loop ? 'Stop the loop' : 'Loop')));
    if (lab.titles.wanted()) { lab.say(['The ring holds the same number of shows in both layers. How far a dot stands from the middle follows its true distance, stretched so that the near ones spread out; which way it stands is only a projection. ', tag({ tag: 'calculated', method: `Distance between the full vectors of each layer (${A.dims} and ${B.dims} numbers a show). Direction: how a neighbour differs from the average neighbour, along the two widest contrasts of both sets together, the second layer turned to fit the first. A few dots are nudged sideways so that they do not hide each other.` })]); lab.list([['stay', 'Near in both'], ['leave', `Near by ${a} only`], ['come', `Near by ${b} only`]].map(([k, t]) => [h('h2', { style: `color:${KEEP[k]}` }, `${t} (${sets[k].length})`), sets[k].map(lab.button)])); return lab.key(''); }
    lab.say([h('b', {}, `${sets.stay.length} of the 50 shows nearest in ${a} are still among the 50 nearest in ${b}`), ` (chance alone: about ${(N * N / A.rows.length).toFixed(1)}). Here shows really move: another text of theirs is compared. The new layer was first turned as a whole to fit the old one around ${lab.name(pin)}, so what moves has moved against the rest.`]);
    lab.list([['stay', `Near in both`], ['leave', `Near in ${a} only`], ['come', `Near in ${b} only`]].map(([k, t]) => [h('h2', { style: `color:${KEEP[k]}` }, `${t} (${sets[k].length})`), sets[k].slice(0, 12).map(lab.button)]));
    lab.key(legend([[swatch(KEEP.stay), 'near in both'], [swatch(KEEP.leave), `near in ${a} only`], [swatch(KEEP.come), `near in ${b} only`], [swatch(RANK.rest), 'the rest']]));
  }
  return {
    controls: bar, under, caption, wants: ['layer'], colours: false, lists: true, tick, get quiet() { return lab.titles.wanted(); }, get nofar() { return lab.titles.wanted(); }, get plain() { return lab.titles.wanted(); }, resize() { if (pair && lab.titles.wanted()) morph(); }, layers: () => [now(), other(lab, now())], at: () => (lab.stage.t() > .5 ? 1 : 0),
    pose([A, B], i) {
      clearTimeout(timer); pair = [A, B]; pin = i; if (lab.titles.wanted()) return morph(); lines = null; endsRow.replaceChildren(); caption.replaceChildren(); const a = A.near(i), b = B.near(i), na = a.order.slice(0, 120), nb = b.order.slice(0, 120), here = [...new Set([...na, ...nb])].filter(j => A.has[j] && B.has[j]);
      const L = lay(A, B, pca(here.map(A.vec), 12, 30).dirs, pca(here.map(B.vec), 12, 30).dirs, A.vec(i), B.vec(i), here), kind = j => (a.rank[j] <= N ? (b.rank[j] <= N ? 'stay' : 'leave') : b.rank[j] <= N ? 'come' : null);
      const by = k => A.rows.concat(B.rows.filter(j => !A.has[j])).filter(j => j !== i && kind(j) === k), best = j => Math.min(a.rank[j], b.rank[j]); sets = { stay: by('stay'), leave: by('leave'), come: by('come') }; for (const k in sets) sets[k].sort((p, q) => best(p) - best(q));
      const far = [0, 1].map(w => here.map(j => Math.hypot(...L.spot(j, w))).sort((p, q) => p - q)[Math.floor(here.length * .8)]), s = 1 / Math.max(...far), size = new Float32Array(lab.n).fill(1.6), streak = new Float32Array(lab.n).fill(.15); for (const [k, r] of [['leave', 4], ['come', 4], ['stay', 5.5]]) for (const j of sets[k]) { size[j] = r; streak[j] = .9; } size[i] = 7;
      const rest = A.rows.filter(j => B.has[j] && j !== i && !kind(j)), named = k => sets[k].slice(0, 11), fade = { stay: () => 1, leave: t => 1 - 1.4 * t, come: t => 1.4 * t - .4 }, mixed = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10].flatMap(n => ['stay', 'leave', 'come'].flatMap(k => (named(k)[n] != null ? [{ i: named(k)[n], text: lab.name(named(k)[n]), color: KEEP[k], fade: fade[k] }] : [])));
      const scale = a.far / b.far; lab.stage.show({ order: [...rest, ...sets.leave, ...sets.come, ...sets.stay, i], trueS: 1 / a.far, focus: [[a.rank, () => N], [b.rank, () => N]], at: t => ({ ...L.at(t), S: s }), load: { P: L.P, Q: L.Q, size, streak, color: j => rgb(j === i ? RANK.pin : kind(j) ? KEEP[kind(j)] : RANK.rest, j === i ? 1 : kind(j) ? .95 : .5), dist: [a.dist, b.dist.map(x => x * scale)], has: [A.has, B.has] },
        names: [{ i, text: lab.name(i), strong: true }, ...mixed], rings: [{ i, r: 11 }], ties: ['stay', 'leave', 'come'].flatMap(k => sets[k].slice(0, 12).map(j => ({ i: j, color: KEEP[k], fade: fade[k] }))) }, 0);
      draw(); if (loop) timer = setTimeout(sway, 900);
    },
    // The show has no text in one of the layers: the menu to choose another stays.
    bare(from) { clearTimeout(timer); lab.stage.stop(); pair = lines = null; endsRow.replaceChildren(); caption.replaceChildren(); bar.replaceChildren(h('div', { class: 'controls' }, target(lab, from))); },
    replay: () => { loop = true; sway(); draw(); }, touch: () => { if (loop) stop(); }, halt: stop, end: () => clearTimeout(timer),
  };
}
