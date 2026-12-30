// Experiment 4: shows that make the same move from one layer to another, drawn as streams.
// First tried: k-means on the displacements themselves. It fails its own check (scripts/space/flow-check.mjs): in five of six pairs of layers eight such clusters hold
// no more of the displacements than after pairing the shows at random (genre to theme .28 against .31); engine to question is barely above (.30 against .29).
// So a flow here is a pair of groups, one in each layer, shared by more shows than chance would give.
import { h, tag } from '../../core/dom.js';
import { legend, swatch } from '../../lib3d/map.js';
import { EIGHT } from '../../lib3d/themes.js';
import { KEEP, RANK, rgb } from './spaces.js';
import { target, other } from './layers.js';
import { lay } from './two.js';

export function flows(lab) {
  const bar = h('div'); let list = [], only = null, pair = null, pin = null, L = null, scene = null, drift = true, scale = 1;
  const now = () => (lab.layers.includes(lab.layer_()) ? lab.layer_() : 'whole'), short = t => t.split(': ').pop();
  function find(A, B) {
    const a = A.clusters.big, b = B.clusters.big, both = A.rows.filter(i => B.has[i]), ca = new Float64Array(8), cb = new Float64Array(8), m = new Map(); for (const i of both) { ca[a[i]]++; cb[b[i]]++; const k = a[i] * 8 + b[i]; if (!m.has(k)) m.set(k, []); m.get(k).push(i); }
    return [...m].map(([k, rows]) => { const from = Math.floor(k / 8), to = k % 8, chance = ca[from] * cb[to] / both.length, sd = Math.sqrt(chance * (1 - ca[from] / both.length) * (1 - cb[to] / both.length)); return { from: A.clusters.names.big[from], to: B.clusters.names.big[to], rows, of: ca[from], times: rows.length / chance, z: (rows.length - chance) / sd }; }).filter(f => f.rows.length >= 25 && f.z > 4).sort((p, q) => q.z - p.z).slice(0, 8).map((f, k) => ({ ...f, color: EIGHT[k] }));
  }
  // ---- the same move: shows whose step from A to B points the same way as the pinned show's, wherever they start ----
  // Checked on 3,307 shows and six pairs of layers (scripts/space/moves-check.py). Of a show's ten nearest by move, 21 to 49% are near it in neither layer, so it does say something
  // else than nearness. But they are no more alike than when shows are paired at random, and it does not help to tell one maker's shows. Measuring a move against
  // what shows that start nearby do was tried too: 73 to 92% of the nearest are then simply near in the second layer.
  let same = false, ask = 0;
  const middles = (A, B) => { const both = A.rows.filter(j => B.has[j]); return [A, B].map(S => { const m = new Float64Array(S.dims); for (const j of both) { const v = S.vec(j); for (let k = 0; k < m.length; k++) m[k] += v[k] / both.length; } return m; }).concat([both]); };
  const own = i => { const [A, B] = pair, [ma, mb, both] = middles(A, B); return lay(A, B, A.main, B.main, ma, mb, both, i); };
  const KIND = { away: KEEP.stay, start: KEEP.leave, end: KEEP.come };
  async function alike() {
    const [A, B] = pair, mine = ++ask, L = own(pin), find = await lab.moves(A, B); if (mine !== ask || !same) return; const near = find(pin), ra = A.near(pin).rank, rb = B.near(pin).rank, kind = j => (ra[j] <= 200 ? 'start' : rb[j] <= 200 ? 'end' : 'away'), top = near.slice(0, 12), away = near.filter(q => kind(q.i) === 'away').slice(0, 12), on = new Map([...away, ...top].map(q => [q.i, kind(q.i)]));
    const both = A.rows.filter(j => B.has[j]), size = new Float32Array(lab.n).fill(1.3), streak = new Float32Array(lab.n), phase = Float32Array.from({ length: lab.n }, (_, j) => (j * .618034) % 1); for (const j of on.keys()) { size[j] = 4; streak[j] = 0; } size[pin] = 6;
    const a = lab.layerName(A.id), b = lab.layerName(B.id), named = [...new Map([...away.slice(0, 8), ...top].map(q => [q.i, q])).values()];
    scene = { flow: false, calm: true, order: both.filter(j => !on.has(j) && j !== pin), trueS: null, at: t => ({ ...L.at(t), S: scale }), load: { P: L.P, Q: L.Q, size, streak, phase, color: () => rgb(RANK.rest, .16), dist: [], has: [A.has, B.has] },
      marks(kit, t) {
        const g = kit.g, at = v => kit.shot(kit.turned(v).map(x => x * kit.S)), step = j => { const p = L.spot(j, 0), q = L.spot(j, 1); return [at(p), at(q), at(p.map((x, k) => x + (q[k] - x) * t))]; }; g.lineCap = 'round';
        const arrow = ([p, q, now], color, wide) => { const d = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, u = [(q[0] - p[0]) / d, (q[1] - p[1]) / d]; g.globalAlpha = .6; g.strokeStyle = g.fillStyle = color; g.lineWidth = wide; g.beginPath(); g.moveTo(p[0], p[1]); g.lineTo(q[0], q[1]); g.stroke(); if (d > 14) { g.beginPath(); g.moveTo(q[0], q[1]); g.lineTo(q[0] - u[0] * 9 - u[1] * 5, q[1] - u[1] * 9 + u[0] * 5); g.lineTo(q[0] - u[0] * 9 + u[1] * 5, q[1] - u[1] * 9 - u[0] * 5); g.fill(); } g.globalAlpha = 1; g.beginPath(); g.arc(now[0], now[1], wide + 2.5, 0, 7); g.fill(); };
        const mine = step(pin); for (const [j, k] of on) arrow(step(j), KIND[k], 1.8); arrow(mine, RANK.pin, 4); kit.text(lab.titles.name(pin), mine[2][0], mine[2][1] - 16, { bold: 700, size: 15 });
        for (const q of named) { const s = step(q.i)[2]; for (const y of [-13, 14, -27, 28]) if (kit.text(lab.titles.name(q.i), s[0], s[1] + y, { color: KIND[on.get(q.i)], size: 12.5, bold: on.get(q.i) === 'away' ? 700 : 500 })) break; }
      } };
    lab.stage.show(scene, 0); draw(); const n = k => top.filter(q => kind(q.i) === k).length, item = q => [lab.button(q.i), h('span', { class: 'muted' }, `${q.sim.toFixed(2)} `)];
    lab.say([h('b', {}, `Of the 12 shows whose move from ${a} to ${b} is most like ${lab.name(pin)}’s, ${n('start')} already start near it, ${n('end')} end near it and ${n('away')} do neither. `), `The last kind is what this distance adds: other shows, the same step. Read them as ideas, not findings: over all shows such matches are no closer than chance pairs would give, and they do not help to spot shows by one maker. The view is turned so that ${lab.name(pin)}’s own move runs from left to right. `, tag({ tag: 'calculated', method: `The second layer is turned as a whole to fit the first; a move is the difference between a show’s two full vectors, less the average move. Moves are compared by the angle between them (1 = the same way, 0 = unrelated). Near: among the 200 nearest.` })]);
    lab.list(h('h2', { style: `color:${KIND.away}` }, 'The same step from somewhere else'), away.map(item), h('h2', {}, 'The 12 most alike of all'), top.map(item)); lab.key(legend([[swatch(KIND.away), 'same step, near in neither layer'], [swatch(KIND.start), `near by ${a}`], [swatch(KIND.end), `near by ${b}`]])); if (drift) lab.stage.play(1, 4200);
  }
  function build() {
    if (same) return alike();
    const [A, B] = pair, both = A.rows.filter(i => B.has[i]), of = new Int8Array(lab.n).fill(-1); list.forEach((f, k) => f.rows.forEach(i => { of[i] = k; })); const on = i => of[i] >= 0 && (only == null || of[i] === only), size = new Float32Array(lab.n).fill(1.3), streak = new Float32Array(lab.n), phase = Float32Array.from({ length: lab.n }, (_, i) => (i * .618034) % 1);
    for (const i of both) if (on(i)) { size[i] = 2.8; streak[i] = only == null ? .16 : .4; } size[pin] = 6; streak[pin] = 1; const mids = list.map(f => [0, 1].map(w => { const m = [0, 0, 0]; for (const i of f.rows) L.spot(i, w).forEach((x, k) => { m[k] += x / f.rows.length; }); return m; }));
    const names = []; list.forEach((f, k) => { if (only === k) [...f.rows].sort((p, q) => lab.rank[p] - lab.rank[q]).slice(0, 10).forEach(i => names.push({ i, text: lab.name(i), color: f.color })); });
    scene = { flow: drift, order: [...both.filter(i => !on(i) && i !== pin), ...both.filter(i => on(i) && i !== pin), pin], trueS: null, inside: { states: [[pair[0], pin], [pair[1], pin]] }, at: t => ({ ...L.at(t), S: scale }), load: { P: L.P, Q: L.Q, size, streak, phase, color: i => (i === pin ? rgb(RANK.pin) : on(i) ? rgb(list[of[i]].color, .85) : rgb(RANK.rest, only == null ? .12 : .06)), dist: [], has: [A.has, B.has] },
      names: () => (scene.flow ? [] : names),
      marks(kit) {
        const g = kit.g, at = v => kit.shot(kit.turned(v).map(x => x * kit.S)); list.forEach((f, k) => { if (only != null && only !== k) return; const a = at(mids[k][0]), b = at(mids[k][1]), d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, u = [(b[0] - a[0]) / d, (b[1] - a[1]) / d], w = 2 + Math.sqrt(f.rows.length) / 5; g.lineCap = 'round'; for (const [c, x] of [['#fff', 3], [f.color, 0]]) { g.strokeStyle = g.fillStyle = c; g.lineWidth = w + x; g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0] - u[0] * 9, b[1] - u[1] * 9); g.stroke(); } g.beginPath(); g.moveTo(b[0], b[1]); g.lineTo(b[0] - u[0] * 13 - u[1] * 7, b[1] - u[1] * 13 + u[0] * 7); g.lineTo(b[0] - u[0] * 13 + u[1] * 7, b[1] - u[1] * 13 - u[0] * 7); g.fill();
          const words = kit.W < 500 ? short(f.to) : `${short(f.from)} → ${short(f.to)}`; if (!lab.titles.wanted() || only === k) for (const y of [15, -15, 30, -30]) if (kit.text(words, b[0], b[1] + y, { color: f.color })) break; });
        const a = at(L.spot(pin, 0)), b = at(L.spot(pin, 1)); g.strokeStyle = RANK.pin; g.lineWidth = 1.5; g.setLineDash([4, 3]); g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke(); g.setLineDash([]); g.fillStyle = RANK.pin; g.beginPath(); g.arc(b[0], b[1], 4, 0, 7); g.fill(); kit.text(lab.name(pin), b[0], b[1] - 14, { bold: 700, size: 14 });
      } };
    lab.stage.show(scene, scene.flow ? 0 : lab.stage.t()); draw();
  }
  function draw() {
    const [A, B] = pair, a = lab.layerName(A.id), b = lab.layerName(B.id), mine = list.find(f => f.rows.includes(pin)), inAll = list.reduce((t, f) => t + f.rows.length, 0), total = A.rows.filter(i => B.has[i]).length;
    const twin = h('button', { type: 'button', 'aria-pressed': String(same), onclick: () => { same = !same; only = null; if (same) lab.stage.home(); build(); } }, 'Same move');
    if (same) return bar.replaceChildren(h('div', { class: 'controls' }, target(lab, A.id), twin));
    bar.replaceChildren(h('div', { class: 'controls' }, target(lab, A.id), twin, h('button', { type: 'button', class: 'go', 'aria-pressed': String(drift), onclick: () => { drift = !drift; build(); } }, drift ? 'Stop the drift' : 'Drift'), only == null ? '' : h('button', { type: 'button', onclick: () => { only = null; build(); } }, 'All flows')));
    lab.say([`Each stream is shows that share a group in ${a} and also one in ${b}, more of them than chance would pair (${inAll} of ${total} shows are in one). `, mine ? h('span', {}, `${lab.name(pin)} (black) goes with `, h('b', { style: `color:${mine.color}` }, `${mine.from} → ${mine.to}`), '. ') : `${lab.name(pin)} (black) is in none: it makes an unusual move. `, 'The two layers were turned to fit as wholes. Grouping the moves by direction alone was tried on six pairs of layers and gave little or nothing beyond chance.']);
    lab.list(h('h2', {}, `Flows from ${a} to ${b}`), list.length ? list.map((f, k) => h('div', {}, h('button', { type: 'button', 'aria-pressed': String(only === k), style: `border-color:${f.color};color:${f.color};font-weight:600`, onclick: () => { only = only === k ? null : k; build(); } }, `${f.from} → ${f.to}`), h('span', { class: 'muted' }, `${f.rows.length} shows, ${f.times.toFixed(1)} times what chance gives; ${Math.round(100 * f.rows.length / f.of)}% of those who start there`), only === k ? h('div', {}, [...f.rows].sort((p, q) => lab.rank[p] - lab.rank[q]).slice(0, 14).map(lab.button)) : null)) : h('p', {}, 'No pair of groups is shared beyond chance.'));
    lab.key('');
  }
  return {
    controls: bar, wants: ['layer'], colours: false, lists: true, quiet: true, nofar: true, layers: () => [now(), other(lab, now())],
    pose([A, B], i) {
      pin = i; if (!pair || pair[0] !== A || pair[1] !== B) { pair = [A, B]; only = null; list = find(A, B); const both = A.rows.filter(j => B.has[j]); { const [ma, mb] = middles(A, B); L = lay(A, B, A.main, B.main, ma, mb, both); } scale = 1 / both.map(j => Math.hypot(...L.spot(j, 0))).sort((p, q) => p - q)[Math.floor(both.length * .93)]; }
      build();
    },
    bare(from) { ask++; pair = null; bar.replaceChildren(h('div', { class: 'controls' }, target(lab, from))); },
    replay: () => { if (same) { lab.stage.seek(0); return lab.stage.play(1, 4200); } if (scene?.flow) { drift = false; build(); } if (lab.stage.t() > .98) lab.stage.seek(0); lab.stage.play(1, 4200); }, touch: () => { if (scene?.flow) { drift = scene.flow = false; draw(); } }, end() {},
  };
}
