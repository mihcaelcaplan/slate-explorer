// Experiment 2: the main contrasts right around one show, found among its true neighbours, and how that frame turns when one walks to a neighbour.
import { h, picker } from '../../core/dom.js';
import { AXIS } from './spaces.js';
import { dot, pca, turn } from './maths.js';
import { oneScene } from './one.js';

export function closeup(lab) {
  let S = null, pin = null, frame = null, local = false, been = [], walking = false, timer = 0, angle = null, mean = 0; const bar = h('div'), memo = new Map(), count = () => +lab.get('n') || 200, avg = l => l.reduce((a, b) => a + b, 0) / l.length;
  // Main directions among a show's nearest: { dirs, share, given: what the map's three axes hold of the same differences, ends, sure }
  function near(i) {
    const n = count(), key = `${S.id}/${i}/${n}`; if (memo.has(key)) return memo.get(key); const rows = S.near(i).order.slice(0, n), X = rows.map(S.vec), all = pca(X, 3, 40), a = pca(X.filter((_, k) => k % 2), 3, 30), b = pca(X.filter((_, k) => !(k % 2)), 3, 30);
    let total = 0, held = 0; for (const x of X) { const d = Float64Array.from(x, (v, k) => v - all.mid[k]); total += dot(d, d); for (let k = 0; k < 3; k++) held += dot(d, S.main[k]) ** 2; }
    const ends = all.dirs.map(d => { const z = rows.map((r, k) => [dot(X[k], d), r]).sort((p, q) => p[0] - q[0]).map(q => q[1]), m = Math.floor(n / 5), low = z.slice(0, m), high = z.slice(-m), known = l => [...l].sort((p, q) => lab.rank[p] - lab.rank[q]); return { low: { word: lab.apart(low, high), shows: known(z.slice(0, 12)).slice(0, 4) }, high: { word: lab.apart(high, low), shows: known(z.slice(-12)).slice(0, 4) } }; });
    const out = { dirs: all.dirs, share: all.share, given: held / total, ends, sure: avg(turn(a.dirs, b.dirs).angles) }; memo.set(key, out); return out;
  }
  const say = e => (e.word ? `${e.word}: ${lab.name(e.shows[0])}` : `like ${lab.name(e.shows[0])}`);
  const localAxes = L => L.dirs.map((dir, k) => ({ dir, color: AXIS[k], low: say(L.ends[k].low), high: say(L.ends[k].high) })), mapAxes = () => [0, 1, 2].map(k => ({ dir: S.main[k], color: '#777777', low: S.axes[k].low, high: S.axes[k].high }));
  const target = (i, on) => (on ? near(i).dirs : [0, 1, 2].map(k => S.main[k]));

  function show(from, to, was, will, ms, then) {
    const path = turn(frame || target(from, was), target(to, will)); angle = path.angles; mean = avg(angle); const n = count(), ax = will ? localAxes(near(to)) : mapAxes(), old = was ? (from === to ? localAxes(near(from)) : []) : mapAxes();
    const scene = oneScene(lab, S, { path, from, to, local: will ? n : 0, axes: will === was && from === to ? ax : [...ax, ...old] }), r0 = S.near(from).rank, r1 = S.near(to).rank, dim = (r, on) => Float32Array.from(S.has, (v, j) => (v && (!on || r[j] <= n) ? 1 : 0)); scene.load.has = [dim(r0, was), dim(r1, will)];
    if (from === to && will !== was) { const s = oneScene(lab, S, { path: { at: () => path.at(0) }, from, to, local: was ? n : 0, axes: [] }); scene.at = (at => t => { const p = at(t); return { ...p, S: s.fit[0] ** (1 - t) * scene.fit[1] ** t }; })(scene.at); }
    frame = path.end; local = will; lab.stage.show(scene, 0); draw(); lab.stage.play(1, ms, then);
  }
  const toggle = () => { stop(); show(pin, pin, local, !local, 2600, draw); };
  function step() { const next = S.near(pin).order.find(i => !been.includes(i)); if (next != null) lab.pick(next); }
  const later = ms => { clearTimeout(timer); timer = setTimeout(() => (lab.stage.free() ? step() : later(300)), ms); };      // a hand on the picture holds the walk, it does not end it
  const stop = () => { walking = false; clearTimeout(timer); };
  function draw() {
    bar.replaceChildren(h('div', { class: 'controls' }, h('button', { type: 'button', class: 'go', onclick: toggle }, local ? 'Back to the map’s axes' : 'Glide into its own frame'), h('button', { type: 'button', disabled: !local, onclick: () => { stop(); step(); } }, 'Walk to the nearest'), h('button', { type: 'button', disabled: !local, 'aria-pressed': String(walking), onclick: () => { if (walking) { stop(); return draw(); } walking = true; step(); draw(); } }, walking ? 'Stop walking' : 'Keep walking'),
      picker('Among its nearest', [100, 200, 300].map(n => [n, n]), count(), v => lab.put('n', +v === 200 ? null : v))));
    const L = near(pin), pct = x => `${Math.round(100 * x)}%`;
    lab.say([local ? `These three directions hold ${pct(L.share.reduce((a, b) => a + b, 0))} of the differences among the ${count()} shows nearest to ${lab.name(pin)}; the map’s own three hold ${pct(L.given)}. ` : `The map’s three axes hold ${pct(L.given)} of the differences among the ${count()} shows nearest to ${lab.name(pin)}; its own frame would hold ${pct(L.share.reduce((a, b) => a + b, 0))}. `,
      been.length > 1 && local ? `That step turned the frame by ${Math.round(mean)}° on average, ${mean > L.sure + 8 ? 'more than' : 'no more than'} its own looseness: ` : 'The frame is loose: ', `two halves of these same shows give frames ${Math.round(L.sure)}° apart (90° would share nothing). Shows farther away are hidden in this frame, since many of them would fall on the centre only because it leaves out what sets them apart.`]);
    lab.nearList(S); lab.add(h('h2', {}, `Contrasts right around ${lab.name(pin)}`), L.ends.map((e, k) => h('p', {}, h('b', { style: `color:${AXIS[k]}` }, `${e.low.word || '…'} – ${e.high.word || '…'} `), e.low.shows.map(lab.button), ' against ', e.high.shows.map(lab.button))), h('p', { class: 'muted' }, 'The word is the genre that differs most between the two outer fifths, where one differs clearly.'));
  }
  return {
    controls: bar, wants: ['layer'], at: () => 0,
    pose([space], i, changed) {
      const other = S !== space, was = pin; S = space; pin = i; clearTimeout(timer); if (other || was == null) { frame = null; been = [i]; return show(i, i, false, local, local ? 2600 : 1); }
      if (was === i) { frame = local ? near(i).dirs : frame; return show(i, i, local, local, 1); }
      if (!been.includes(i)) been.push(i); show(was, i, local, local, 2200, () => { if (walking) later(1100); });
    },
    replay: () => { lab.stage.seek(0); lab.stage.play(1, 2600); }, touch() { if (walking) later(300); }, halt() { stop(); draw(); }, end: stop,
  };
}
