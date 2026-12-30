// Boundaries between classes on the flat picture: support vector machines, one class against the rest, trained in the browser.
// The bell-curve (RBF) kernel is approximated with random waves (Rahimi and Recht 2007), so that thousands of shows take a moment.
// Every class counts the same however many shows it has. Pure functions, no page.
import { crossings } from './themes.js';

const WAVES = 90, SIDE = 1.3, GRID = 104;
export function dice(seed) { let a = seed; return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const WAVE = (() => { const r = dice(7), bell = () => Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(2 * Math.PI * r()), s = Math.sqrt(2 * 2.5); return Array.from({ length: WAVES }, () => [s * bell(), s * bell(), 2 * Math.PI * r()]); })();      // width of the kernel: gamma 2.5 on a picture of radius 1
const D = WAVES + 1;
function lift(xy, n) { const F = new Float32Array(n * D), s = Math.sqrt(2 / WAVES); for (let i = 0; i < n; i++) { for (let k = 0; k < WAVES; k++) { const w = WAVE[k]; F[i * D + k] = s * Math.cos(w[0] * xy[2 * i] + w[1] * xy[2 * i + 1] + w[2]); } F[i * D + WAVES] = 1; } return F; }

// Linear SVM on the lifted points by dual coordinate descent (Hsieh et al. 2008). rows: which points; y: class per point.
function train(F, y, rows, c, C = 1, rounds = 14) {
  const w = new Float64Array(D), a = new Float64Array(rows.length), mine = rows.reduce((t, i) => t + (y[i] === c), 0), r = dice(3), order = rows.map((_, k) => k); if (!mine || mine === rows.length) return null;
  const up = C * rows.length / (2 * mine), down = C * rows.length / (2 * (rows.length - mine));
  for (let n = 0; n < rounds; n++) for (let j = order.length - 1; j >= 0; j--) {
    const q = Math.floor(r() * (j + 1)), k = order[q]; order[q] = order[j]; order[j] = k; const o = rows[k] * D, s = y[rows[k]] === c ? 1 : -1; let f = 0, qq = 0; for (let d = 0; d < D; d++) { f += w[d] * F[o + d]; qq += F[o + d] * F[o + d]; }
    const next = Math.min(s > 0 ? up : down, Math.max(0, a[k] - (s * f - 1) / qq)), step = (next - a[k]) * s; if (step) { a[k] = next; for (let d = 0; d < D; d++) w[d] += step * F[o + d]; }
  }
  return w;
}
const fit = (F, y, rows, n) => (n === 2 ? (w => [w, w && w.map(x => -x)])(train(F, y, rows, 0)) : Array.from({ length: n }, (_, c) => train(F, y, rows, c)));
const says = (W, F, i) => { let best = -1, top = -1e9; W.forEach((w, c) => { if (!w) return; let f = 0; for (let d = 0; d < D; d++) f += w[d] * F[i * D + d]; if (f > top) { top = f; best = c; } }); return best; };

// xy: x, y per point, radius 1; y: class per point (0 … n-1). -> { right, chance, score: a grid of values per class } or null if a class pair is missing.
// right: shows held back from training (four turns of a quarter each) that fall on the right side, the mean over the classes.
export function boundaries(xy, y, n) {
  const N = y.length, size = new Array(n).fill(0); for (const c of y) size[c]++; const live = size.filter(s => s >= 4).length; if (live < 2) return null;
  const F = lift(xy, N), seen = new Array(n).fill(0), fold = new Uint8Array(N), hit = new Array(n).fill(0), r = dice(5), order = Array.from({ length: N }, (_, i) => i); for (let j = N - 1; j > 0; j--) { const q = Math.floor(r() * (j + 1)); [order[q], order[j]] = [order[j], order[q]]; }
  for (const i of order) fold[i] = seen[y[i]]++ % 4;      // each class is spread over the four quarters
  const real = Array.from({ length: N }, (_, i) => i).filter(i => size[y[i]] >= 4);
  for (let t = 0; t < 4; t++) { const W = fit(F, y, real.filter(i => fold[i] !== t), n); for (const i of real) if (fold[i] === t && says(W, F, i) === y[i]) hit[y[i]]++; }
  const W = fit(F, y, real, n), at = new Float32Array(2 * GRID * GRID); for (let j = 0; j < GRID; j++) for (let i = 0; i < GRID; i++) { at[2 * (j * GRID + i)] = (i / (GRID - 1) * 2 - 1) * SIDE; at[2 * (j * GRID + i) + 1] = (1 - j / (GRID - 1) * 2) * SIDE; }
  const G = lift(at, GRID * GRID), score = W.map(w => { if (!w) return null; const v = new Float32Array(GRID * GRID); for (let k = 0; k < v.length; k++) { let f = 0; for (let d = 0; d < D; d++) f += w[d] * G[k * D + d]; v[k] = f; } return v; });
  return { placed: Array.from({ length: N }, (_, i) => says(W, F, i)), right: hit.reduce((t, x, c) => t + (size[c] >= 4 ? x / size[c] : 0), 0) / live, chance: 1 / live, score };
}

// The layer behind the dots: each region in a light tint of its class, a line where two meet.
export function regions(score, colors, tone) {
  const im = document.createElement('canvas'), who = new Int8Array(GRID * GRID), rgb = c => [1, 3, 5].map(k => parseInt(c.slice(k, k + 2), 16)); im.width = im.height = GRID; const q = im.getContext('2d'), d = q.createImageData(GRID, GRID), edge = [], margin = new Float32Array(GRID * GRID);
  for (let k = 0; k < who.length; k++) { let b = -1; score.forEach((v, c) => { if (v && (b < 0 || v[k] > score[b][k])) b = c; }); who[k] = b; d.data.set([...rgb(tone(colors[b])), 46], 4 * k); } q.putImageData(d, 0, 0);
  score.forEach((v, c) => { if (!v || !who.includes(c) || (score.length === 2 && c)) return; for (let k = 0; k < who.length; k++) { let o = -1e9; score.forEach((u, e) => { if (u && e !== c && u[k] > o) o = u[k]; }); margin[k] = v[k] - o; } edge.push([c, crossings(margin, GRID, GRID, 0)]); });
  const xy = p => [(p[0] / (GRID - 1) * 2 - 1) * SIDE, (1 - p[1] / (GRID - 1) * 2) * SIDE];
  return (g, { project }) => {
    const a = project(-SIDE, SIDE), b = project(SIDE, -SIDE), cw = (b[0] - a[0]) / (GRID - 1), ch = (b[1] - a[1]) / (GRID - 1);
    g.save(); g.beginPath(); g.ellipse((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (b[0] - a[0]) / 2, (b[1] - a[1]) / 2, 0, 0, 7); g.clip();
    g.imageSmoothingEnabled = true; g.drawImage(im, a[0] - cw / 2, a[1] - ch / 2, cw * GRID, ch * GRID); g.lineWidth = 1.8;
    for (const [c, pts] of edge) { g.strokeStyle = tone(score.length === 2 ? '#191919' : colors[c]); g.beginPath(); for (let k = 0; k < pts.length; k += 2) { g.moveTo(...project(...xy(pts[k]))); g.lineTo(...project(...xy(pts[k + 1]))); } g.stroke(); }
    g.restore(); return [];
  };
}
