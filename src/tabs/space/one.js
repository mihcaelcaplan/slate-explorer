// A scene within one layer: the frame turns from F0 to F1 (path.at(t)) while the point looked from moves from show a to show b.
import { reach, RANK, rgb } from './spaces.js';
import { dot, ease, span } from './maths.js';

export const matrix = (rows3, D, off = 0, M = new Float32Array(72)) => { rows3.forEach((f, r) => D.forEach((d, k) => { M[24 * r + off + k] = dot(f, d); })); return M; };

// The look by true nearness to a show: size, colour and order of the dots.
export function nearLook(lab, S, i) {
  const { rank } = S.near(i), size = new Float32Array(lab.n), streak = new Float32Array(lab.n), groups = lab.colour() === 'groups';
  for (let j = 0; j < lab.n; j++) { const r = rank[j]; size[j] = r === 0 ? 7 : r <= 12 ? 5 : 1.7 + 2.3 / (1 + Math.max(0, r - 12) / 130); streak[j] = r <= 12 ? .9 : r <= 200 ? .5 : .22; }
  const paint = j => { const r = rank[j]; return r === 0 ? RANK.pin : r <= 12 ? RANK.near : r <= 50 ? RANK.close : r <= 200 ? RANK.wide : r < 900 ? fade[Math.floor((r - 200) / 70)] : RANK.rest; }, fade = Array.from({ length: 10 }, (_, k) => { const a = rgb(RANK.wide), b = rgb(RANK.rest), t = (k + 1) / 11; return '#' + [0, 1, 2].map(c => Math.round(a[c] + (b[c] - a[c]) * t).toString(16).padStart(2, '0')).join(''); });      // beyond 200 the colour drifts into the grey, so that no edge shows
  return { size, streak, color: j => { const r = rank[j]; return rgb(groups && r ? lab.group(S, j) : paint(j), 1); }, order: [...S.near(i).order].reverse().concat(i) };
}

export function oneScene(lab, S, { path, from, to, local = 0, fit, axes, note }) {
  const F0 = path.at(0), F1 = path.at(1), D = span([...F0, ...F1]), P = S.coords(D), A = S.near(from), B = S.near(to), look = nearLook(lab, S, to), xa = S.vec(from), xb = S.vec(to), same = from === to;
  const rowsOf = (i, l) => (l ? S.near(i).order.slice(0, l) : S.rows), s0 = fit?.[0] ?? reach(S, F0, xa, rowsOf(from, local)), s1 = fit?.[1] ?? reach(S, F1, xb, rowsOf(to, local)), named = B.order.slice(0, 22);
  return {
    order: look.order, load: { P, Q: null, size: look.size, streak: look.streak, color: look.color, dist: [A.dist, B.dist], has: [S.has, S.has] }, trueS: 1 / B.far, inside: { states: [[S, from], [S, to]] }, focus: (same ? [to] : [from, to]).map(i => [S.near(i).rank, () => lab.inside(S, i)]), fit: [s0, s1],
    at(t) { const F = path.at(t), e = same ? 1 : t, c = F.map(f => (same ? dot(f, xb) : dot(f, xa) * (1 - e) + dot(f, xb) * e)); return { M: matrix(F, D), c, S: s0 ** (1 - t) * s1 ** t }; },
    names: [{ i: to, text: lab.name(to), strong: true }, ...(same ? [] : [{ i: from, text: lab.name(from), strong: true, color: '#666666' }]), ...named.filter(i => i !== from).map((i, k) => ({ i, text: lab.name(i), color: k < 12 ? RANK.near : '#8a4a1f' }))],
    ties: named.slice(0, 12).map(i => ({ i, color: RANK.near })), rings: [{ i: to, r: 11, color: RANK.pin }], centre: same ? null : t => { const F = path.at(t); return F.map(f => (dot(f, xb) - dot(f, xa)) * (1 - t)); },
    axes: t => { const F = path.at(t); return axes.map(a => ({ ...a, d: F.map(f => dot(f, a.dir)) })); }, note,
  };
}
export { ease };
