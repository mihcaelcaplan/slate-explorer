// Plain linear algebra for the Space tab. Pure: runs in node too. A direction is a Float64Array of unit length; a frame is three of them, at right angles.
export const dot = (a, b) => { let s = 0; for (let k = 0; k < a.length; k++) s += a[k] * b[k]; return s; };
const scaled = (a, s) => a.map(x => x * s), len = a => Math.sqrt(dot(a, a));
export const unit = a => scaled(a, 1 / (len(a) || 1));
export const mix = (a, b, s, t) => a.map((x, k) => x * s + b[k] * t);
export const ease = t => t * t * (3 - 2 * t);
const less = (v, dirs) => { for (let n = 0; n < 2; n++) for (const d of dirs) { const s = dot(v, d); for (let k = 0; k < v.length; k++) v[k] -= s * d[k]; } return v; };

// Unit directions at right angles that span everything given; what adds nothing new is left out.
export function span(list) { const out = []; for (const x of list) { const v = less(Float64Array.from(x), out); if (len(v) > 1e-5) out.push(unit(v)); } return out; }

// The k main directions of rows X (each a list of numbers) around their middle, by repeated multiplication. share: how much of the differences each holds.
export function pca(X, k, rounds = 60) {
  const D = X[0].length, mid = new Float64Array(D); for (const x of X) for (let j = 0; j < D; j++) mid[j] += x[j] / X.length;
  const C = X.map(x => Float64Array.from(x, (v, j) => v - mid[j])); let total = 0; for (const c of C) total += dot(c, c);
  let seed = 7; const rnd = () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296 - .5), extra = Math.min(k + 4, D);
  let Q = span(Array.from({ length: extra }, () => Float64Array.from({ length: D }, rnd)));
  for (let n = 0; n < rounds; n++) Q = span(Q.map(q => { const o = new Float64Array(D); for (const c of C) { const s = dot(c, q); for (let j = 0; j < D; j++) o[j] += s * c[j]; } return o; }));
  const held = Q.map(q => C.reduce((s, c) => s + dot(c, q) ** 2, 0) / (total || 1)), at = held.map((_, i) => i).sort((a, b) => held[b] - held[a]).slice(0, k);
  return { mid, dirs: at.map(i => Q[i]), share: at.map(i => held[i]) };
}

// Eigenvectors of a small symmetric matrix (Jacobi), largest first.
export function eigen(M) {
  const n = M.length, A = M.map(r => [...r]), V = A.map((_, i) => A.map((_, j) => +(i === j)));
  for (let sweep = 0; sweep < 40; sweep++) {
    let off = 0; for (let p = 0; p < n; p++) for (let q = p + 1; q < n; q++) off += A[p][q] ** 2; if (off < 1e-18) break;
    for (let p = 0; p < n; p++) for (let q = p + 1; q < n; q++) {
      if (Math.abs(A[p][q]) < 1e-15) continue; const th = (A[q][q] - A[p][p]) / (2 * A[p][q]), t = (th >= 0 ? 1 : -1) / (Math.abs(th) + Math.sqrt(th * th + 1)), c = 1 / Math.sqrt(t * t + 1), s = t * c;
      for (let k = 0; k < n; k++) { const a = A[k][p], b = A[k][q]; A[k][p] = c * a - s * b; A[k][q] = s * a + c * b; }
      for (let k = 0; k < n; k++) { const a = A[p][k], b = A[q][k]; A[p][k] = c * a - s * b; A[q][k] = s * a + c * b; const u = V[k][p], v = V[k][q]; V[k][p] = c * u - s * v; V[k][q] = s * u + c * v; }
    }
  }
  const at = A.map((_, i) => i).sort((a, b) => A[b][b] - A[a][a]); return { values: at.map(i => A[i][i]), vectors: at.map(i => V.map(r => r[i])) };
}
export function svd(M) {      // square: M = U diag(s) V'; U and V as lists of columns
  const n = M.length, { values, vectors: V } = eigen(M.map((_, i) => M.map((_, j) => M.reduce((s, r) => s + r[i] * r[j], 0)))), s = values.map(x => Math.sqrt(Math.max(0, x))), U = [];
  for (let i = 0; i < n; i++) { let u = Float64Array.from(M, r => dot(r, V[i])); if (s[i] > 1e-7) u = unit(less(scaled(u, 1 / s[i]), U)); else for (let k = 0; k < n; k++) { u = less(Float64Array.from({ length: n }, (_, j) => +(j === k)), U); if (len(u) > .3) { u = unit(u); break; } } U.push(u); }
  return { U, s, V };
}
// The turn R (n by n, rows) for which R b lies closest to a. pairs: [a, b]
export function fitTurn(pairs, n) {
  const M = Array.from({ length: n }, (_, r) => Array.from({ length: n }, (_, c) => pairs.reduce((s, [a, b]) => s + a[r] * b[c], 0))), { U, V } = svd(M);
  return Array.from({ length: n }, (_, r) => Float64Array.from({ length: n }, (_, c) => U.reduce((s, u, i) => s + u[r] * V[i][c], 0)));
}

// The straightest turn from frame A to the space frame B spans. at(t) -> frame. It ends in B's space, but turned within it so that no motion is
// wasted on spinning. angles: how far the two spaces lie apart (three angles in degrees, 0 to 90).
export function turn(A, B) {
  const { U, s, V } = svd(A.map(a => B.map(b => dot(a, b)))), comb = (F, c) => F[0].map((_, k) => F[0][k] * c[0] + F[1][k] * c[1] + F[2][k] * c[2]);
  const det = m => dot(m[0], [m[1][1] * m[2][2] - m[1][2] * m[2][1], m[1][2] * m[2][0] - m[1][0] * m[2][2], m[1][0] * m[2][1] - m[1][1] * m[2][0]]); if (det(U) * det(V) < 0 && s[2] < 1e-6) V[2] = V[2].map(x => -x);
  const from = U.map(u => comb(A, u)), to = V.map(v => comb(B, v)), th = s.map(x => Math.acos(Math.min(1, x))), side = from.map((f, i) => { const o = mix(to[i], f, 1, -dot(to[i], f)), l = len(o); return l > 1e-6 ? scaled(o, 1 / l) : o; });
  const at = t => { const G = from.map((f, i) => mix(f, side[i], Math.cos(t * th[i]), Math.sin(t * th[i]))); return [0, 1, 2].map(r => comb(G, [U[0][r], U[1][r], U[2][r]])); };
  return { at, end: at(1), angles: th.map(x => x * 180 / Math.PI) };
}
// Swap one axis for another: row k turns from a to b, in the plane of the two; the other rows stay.
export const swap = (F, k, to) => ({ at: t => F.map((f, i) => (i === k ? mix(f, to, Math.cos(t * Math.PI / 2), Math.sin(t * Math.PI / 2)) : f)), end: F.map((f, i) => (i === k ? to : f)) });

export function kmeans(X, k, { rounds = 40, starts = 4, seed = 3 } = {}) {
  let s = seed; const rnd = () => (s = (Math.imul(s, 1664525) + 1013904223) >>> 0) / 4294967296, D = X[0].length, gap = (a, b) => { let t = 0; for (let j = 0; j < D; j++) t += (a[j] - b[j]) ** 2; return t; }; let best = null;
  for (let n = 0; n < starts; n++) {
    const C = [Float64Array.from(X[Math.floor(rnd() * X.length)])], near = X.map(x => gap(x, C[0]));
    while (C.length < k) { let r = rnd() * near.reduce((a, b) => a + b, 0), i = 0; while (i < X.length - 1 && (r -= near[i]) > 0) i++; C.push(Float64Array.from(X[i])); X.forEach((x, j) => { near[j] = Math.min(near[j], gap(x, C.at(-1))); }); }
    const of = new Int32Array(X.length); let loss = 0;
    for (let r = 0; r < rounds; r++) {
      loss = 0; let moved = 0; X.forEach((x, i) => { let b = 0, d = Infinity; for (let c = 0; c < k; c++) { const g = gap(x, C[c]); if (g < d) { d = g; b = c; } } if (of[i] !== b) moved++; of[i] = b; loss += d; }); if (!moved && r) break;
      const m = Array.from({ length: k }, () => new Float64Array(D)), c = new Float64Array(k); X.forEach((x, i) => { c[of[i]]++; for (let j = 0; j < D; j++) m[of[i]][j] += x[j]; }); m.forEach((v, i) => { if (c[i]) C[i] = v.map(x => x / c[i]); });
    }
    if (!best || loss < best.loss) best = { of, C, loss };
  }
  return best;
}
