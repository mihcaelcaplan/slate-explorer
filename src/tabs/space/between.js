// Experiment 5: the line through two shows as an axis, and the step from one to the other taken from a third show.
import { h, tag } from '../../core/dom.js';
import { legend, swatch } from '../../lib3d/map.js';
import { RANK, rgb } from './spaces.js';
import { dot, mix, pca, span } from './maths.js';
import { matrix } from './one.js';

const A_ = '#c2410c', B_ = '#1d4ed8', C_ = '#0d9488', usual = new Map();
export function between(lab) {
  const bar = h('div'); let S = null, a = 0, b = 0, c = null, stepping = false, timer = 0;
  // The shows nearest to a point p = sum of w times shows: by the angle, from the shows' own similarities.
  // With titles on, the radius replaces the rings.
  const sims = i => S.near(i).sim, top = (w, n) => { const s = w.map(([i, x]) => [sims(i), x]), best = []; for (const j of S.rows) { let v = 0; for (const [q, x] of s) v += x * q[j]; if (best.length < n || v > best.at(-1)[0]) { let k = best.length; while (k && best[k - 1][0] < v) k--; best.splice(k, 0, [v, j]); if (best.length > n) best.pop(); } } let l = 0; for (const [i, x] of w) for (const [j, y] of w) l += x * y * sims(i)[j]; return best.map(([v, j]) => ({ i: j, sim: v / Math.sqrt(l) })); };
  // How near the nearest show usually is to a show of this layer: the lowest tenth and the middle of 80 drawn evenly.
  function normal() { if (!usual.has(S.id)) { const v = Array.from({ length: 80 }, (_, k) => { const i = S.rows[Math.floor((k + .5) * S.rows.length / 80)], s = S.along(S.vec(i)); let m = -1; for (const j of S.rows) if (j !== i && s[j] > m) m = s[j]; return m; }).sort((x, y) => x - y); usual.set(S.id, { low: v[8], mid: v[40] }); } return usual.get(S.id); }
  const point = t => (stepping ? [[c, 1], [b, t], [a, -t]] : [[a, 1 - t], [b, t]]);

  function build() {
    const xa = S.vec(a), xb = S.vec(b), xc = c == null ? null : S.vec(c), gap = Float64Array.from(xb, (v, k) => v - xa[k]), near = [...new Set([...S.near(a).order.slice(0, 100), ...S.near(b).order.slice(0, 100), ...(stepping ? S.near(c).order.slice(0, 100) : [])])], F = span([gap, ...(stepping ? [mix(xc, xa, 1, -1)] : []), ...pca(near.map(S.vec), 4, 30).dirs]).slice(0, 3), len = Math.sqrt(dot(gap, gap));
    const from = stepping ? xc : xa, start = F.map(f => dot(f, from)), move = F.map(f => dot(f, gap)), P = S.coords(F), size = new Float32Array(lab.n).fill(1.6), streak = new Float32Array(lab.n).fill(.2), ra = S.near(a).rank, rb = S.near(b).rank, rc = stepping ? S.near(c).rank : null;
    // The view stays still, in the middle of the points in question and the cloud; the plane or the step moves through it.
    const spots = [F.map(f => dot(f, xa)), F.map(f => dot(f, xb)), ...(stepping ? [start, start.map((x, k) => x + move[k])] : [])], cloud = [0, 1, 2].map(k => { let t = 0; for (const j of S.rows) t += P[12 * j + k]; return t / S.rows.length; }), all = [...spots, cloud], mid = [0, 1, 2].map(k => { const v = all.map(q => q[k]); return (Math.min(...v) + Math.max(...v)) / 2; }), s = 1 / Math.max(...all.map(q => Math.hypot(...q.map((x, k) => x - mid[k])) * 1.08), len / 2);
    const paint = j => (j === a ? A_ : j === b ? B_ : j === c && stepping ? C_ : rc && rc[j] <= 50 ? C_ : ra[j] <= 50 && ra[j] <= rb[j] ? A_ : rb[j] <= 50 ? B_ : RANK.rest); for (const j of near) if (paint(j) !== RANK.rest) size[j] = 3.6; for (const j of [a, b, ...(stepping ? [c] : [])]) size[j] = 7;
    let was = -1, now = []; const here = t => { if (t !== was) { was = t; now = top(point(t), 9); } return now; }, tint = j => (paint(j) === RANK.rest ? RANK.pin : paint(j)), keep = new Set([a, b, ...(stepping ? [c] : [])]);
    lab.stage.show({
      order: [...S.rows].sort((p, q) => size[p] - size[q]), trueS: null, focus: [stepping ? c : a, b].map(i => { const rank = S.near(i).rank.slice(); for (const j of keep) rank[j] = 0; return [rank, () => lab.inside(S, i)]; }), inside: { S, point, spot: t => start.map((x, k) => x + t * move[k] - mid[k]) }, load: { P, Q: null, size, streak, color: j => rgb(paint(j), 1), dist: [], has: [S.has, S.has] },
      at: () => ({ M: matrix(F, F), c: mid, S: s }),
      names: t => [{ i: a, text: lab.name(a), strong: true, color: A_ }, { i: b, text: lab.name(b), strong: true, color: B_ }, ...(stepping ? [{ i: c, text: lab.name(c), strong: true, color: C_ }] : []), ...here(t).filter(q => !keep.has(q.i)).map(q => ({ i: q.i, text: lab.name(q.i), color: tint(q.i) }))],
      rings: t => (lab.titles.on() ? [] : here(t)).slice(0, 6).map(q => ({ i: q.i, r: 8, color: RANK.near })),
      marks(kit, t) {
        const g = kit.g, at = v => kit.shot(kit.turned(v).map(x => x * kit.S)), spot = start.map((x, k) => x + t * move[k] - mid[k]), o = at(spot), rel = x => F.map((f, k) => dot(f, x) - mid[k]), arrow = (p, q, color, wide) => { const d = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, u = [(q[0] - p[0]) / d, (q[1] - p[1]) / d]; g.strokeStyle = g.fillStyle = color; g.lineWidth = wide; g.beginPath(); g.moveTo(p[0], p[1]); g.lineTo(q[0], q[1]); g.stroke(); if (d > 16) { g.beginPath(); g.moveTo(q[0], q[1]); g.lineTo(q[0] - u[0] * 11 - u[1] * 5, q[1] - u[1] * 11 + u[0] * 5); g.lineTo(q[0] - u[0] * 11 + u[1] * 5, q[1] - u[1] * 11 - u[0] * 5); g.fill(); } };
        arrow(at(rel(xa)), at(rel(xb)), '#555555', 2);
        if (stepping) arrow(at(rel(xc)), o, C_, 3); else { const r = .55 / s, q = [[0, r, r], [0, r, -r], [0, -r, -r], [0, -r, r]].map(v => at([spot[0], v[1], v[2]])); g.beginPath(); q.forEach((x, k) => (k ? g.lineTo(x[0], x[1]) : g.moveTo(x[0], x[1]))); g.closePath(); g.fillStyle = 'rgba(179,32,77,.07)'; g.fill(); g.strokeStyle = 'rgba(179,32,77,.45)'; g.lineWidth = 1; g.stroke(); }
        g.fillStyle = RANK.near; g.beginPath(); g.moveTo(o[0], o[1] - 7); g.lineTo(o[0] + 7, o[1]); g.lineTo(o[0], o[1] + 7); g.lineTo(o[0] - 7, o[1]); g.fill();
      },
    }, 0); draw(); clearTimeout(timer); timer = setTimeout(() => lab.stage.play(1, stepping ? 3000 : 7000), 700);
  }

  function verdict() {
    const got = top(point(1), 11), rest = got.filter(q => q.i !== c && q.i !== b && q.i !== a), n = normal(), ra = S.near(b).rank, rc = S.near(c).rank, ten = rest.slice(0, 8), own = ten.filter(q => rc[q.i] <= 50 && rc[q.i] <= ra[q.i]).length, theirs = ten.filter(q => ra[q.i] <= 50 && ra[q.i] < rc[q.i]).length, first = got[0];
    const text = rest[0].sim < n.low ? h('b', {}, 'It lands on nothing sensible: empty space. ') : first.i === c ? h('b', {}, `It does not get away: the show nearest to where it lands is still ${lab.name(c)}. `) : first.i === b ? h('b', {}, `It lands next to ${lab.name(b)}: the step swamps where it started. `) : theirs + own < 4 ? h('b', {}, 'It lands somewhere new. ') : h('b', {}, `It lands between the neighbours of ${lab.name(c)} and ${lab.name(b)}. `);
    return [text, `Of the 8 shows nearest to the landing (the three pinned aside), ${own} already were neighbours of ${lab.name(c)}, ${theirs} are neighbours of ${lab.name(b)}, ${ten.length - own - theirs} are neither. The nearest, ${lab.name(rest[0].i)}, is at ${rest[0].sim.toFixed(2)}; a show’s nearest neighbour is usually at ${n.mid.toFixed(2)}. `, tag({ tag: 'calculated', method: `Similarity is the cosine between full vectors (${S.dims} numbers a show). Neighbours: the 50 nearest. Empty: nearer than which nine in ten shows have their nearest neighbour.` }), rest];
  }
  function draw() {
    bar.replaceChildren(h('div', { class: 'controls' }, h('button', { type: 'button', class: 'go', 'aria-pressed': String(stepping), onclick: () => { stepping = !stepping; if (stepping && c == null) c = lab.find(['severance', 'the-pitt', 'silo'].find(x => ![a, b].includes(lab.find(x)))); if (stepping && !S.has[c]) stepping = false; build(); } }, stepping ? 'Back to the line' : 'Take this step from a third show'), stepping ? h('span', { class: 'muted' }, 'Tap or search to choose the third show') : ''));
    lab.key(legend([[swatch(A_), `near ${lab.name(a)}`], [swatch(B_), `near ${lab.name(b)}`], ...(stepping ? [[swatch(C_), `near ${lab.name(c)}`]] : []), lab.titles.wanted() ? 'The radius goes round the red diamond, wherever it is on the line' : 'Ringed: the 6 truly nearest to the point (red diamond) now']));
    if (stepping) { const v = verdict(), rest = v.pop(); lab.say([h('span', {}, `${lab.name(a)} to ${lab.name(b)}, taken from ${lab.name(c)}. `), ...v]); return lab.list(h('h2', {}, 'Nearest to where it lands'), rest.slice(0, 8).map(q => lab.button(q.i))); }
    const seen = new Set([a, b]), stops = []; for (let k = 0; k <= 20; k++) for (const q of top(point(k / 20), 3)) if (!seen.has(q.i)) { seen.add(q.i); stops.push({ i: q.i, t: k / 20 }); } const half = top(point(.5), 12).filter(q => q.i !== a && q.i !== b), n = normal(), ra = S.near(a).rank, rb = S.near(b).rank, both = half.slice(0, 10).filter(q => ra[q.i] <= 200 && rb[q.i] <= 200).length;
    lab.say([h('b', {}, half[0].sim < n.low ? 'The middle of this line is empty. ' : both >= 5 ? 'There is a real middle ground. ' : 'The middle is mostly a mix of both sides. '), `Of the 10 shows nearest to the halfway point, ${both} are among the 200 nearest of both ends. The nearest there is at ${half[0].sim.toFixed(2)}; a show’s nearest neighbour is usually at ${n.mid.toFixed(2)}. The shows named are the closest real ones to a point where no show stands. The two ends stick out of the cloud only because this view is drawn through them. `, tag({ tag: 'calculated', method: `Cosine between full vectors of this layer (${S.dims} numbers a show), never from the picture.` })]);
    lab.list(h('h2', {}, `On the way from ${lab.name(a)} to ${lab.name(b)}`), h('p', {}, stops.map(q => [h('span', { class: 'muted' }, `${Math.round(100 * q.t)}% `), lab.button(q.i)])));
  }
  return {
    controls: bar, wants: ['layer'], colours: false, lists: true, quiet: true, nofar: true,
    pickWord: () => (stepping ? 'Take the step from this show' : null),
    pick(i) { if (!stepping) return false; if (i === a || i === b || !S.has[i]) return true; c = i; build(); return true; },
    pose([space], i) { S = space; b = i; const p = lab.pins(); a = p.length > 1 ? p[0] : lab.find(['ted-lasso', 'severance'].find(x => lab.find(x) !== i)); if (!S.has[a]) a = S.near(b).order.at(-1); if (c === a || c === b || c != null && !S.has[c]) { c = null; stepping = false; } build(); },
    touch: () => clearTimeout(timer), end: () => clearTimeout(timer),
  };
}
