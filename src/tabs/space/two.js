// Two layers side by side: each show has numbers in A and in B, and B is turned as a whole to lie as well as it can on A, so that what still moves has moved
// against the rest. The turn is fitted in 12 dimensions, not in the picture, so less of the motion is only a matter of the view.
import { dot, eigen, fitTurn, span } from './maths.js';

// DA, DB: 12 directions in each layer; ca, cb: the points that become the middle; rows: shows the turn is fitted on; along: a show whose own move is to run from left to right
export function lay(A, B, DA, DB, ca, cb, rows, along = null) {
  const P = A.coords(DA), Q = B.coords(DB), pa = DA.map(d => dot(d, ca)), pb = DB.map(d => dot(d, cb)), a = i => pa.map((c, k) => P[12 * i + k] - c), b = i => pb.map((c, k) => Q[12 * i + k] - c), pairs = rows.map(i => [a(i), b(i)]);
  const R = fitTurn(pairs, 12), size = w => Math.sqrt(pairs.reduce((s, p) => s + dot(p[w], p[w]), 0)), scale = size(0) / (size(1) || 1), both = pairs.map(([x, y]) => x.map((v, k) => v + scale * dot(R[k], y)));
  const C = pa.map((_, r) => pa.map((_, c) => both.reduce((s, x) => s + x[r] * x[c], 0))), wide = eigen(C).vectors, F = along == null ? wide.slice(0, 3) : span([b(along).map((_, r) => scale * dot(R[r], b(along)) - a(along)[r]), ...wide.slice(0, 4)]).slice(0, 3);      // the view: where the shows differ most in the two layers taken together
  const G = F.map(f => pb.map((_, k) => scale * f.reduce((s, v, r) => s + v * R[r][k], 0))), off = [F.map(f => dot(f, pa)), G.map(f => dot(f, pb))];
  const at = t => { const M = new Float32Array(72); for (let r = 0; r < 3; r++) for (let k = 0; k < 12; k++) { M[24 * r + k] = (1 - t) * F[r][k]; M[24 * r + 12 + k] = t * G[r][k]; } return { M, c: [0, 1, 2].map(r => (1 - t) * off[0][r] + t * off[1][r]) }; };
  const spot = (i, w) => (w ? G : F).map((f, r) => { let s = -off[w][r]; for (let k = 0; k < 12; k++) s += f[k] * (w ? Q : P)[12 * i + k]; return s; });
  return { P, Q, at, spot };
}
