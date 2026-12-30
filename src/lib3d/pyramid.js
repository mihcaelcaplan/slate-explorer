// Groups inside groups, like map tiles: 8 large, 40 inside them, some 300 inside those, then the shows. From afar a few large ones are drawn,
// closer by they split. The build stores only who belongs to which group (clusters in map-<layer>.json); middle, size and shape are taken from the
// members as they stand on the screen, which costs one pass over the shows and so follows the filters, the years, turning and mixing for free.
import { free, measure, stamp } from './labels.js';
import { EIGHT } from './themes.js';

export const STEPS = ['big', 'small', 'tiny'], AT = [1.55, 3.6];      // the zoom at which a step splits into the next
export const step = zoom => STEPS[AT.filter(z => zoom >= z).length];
const rgba = (c, a) => `rgba(${[1, 3, 5].map(k => parseInt(c.slice(k, k + 2), 16)).join()},${a})`;

// Count, middle and shape (covariance) of each group on the screen.
export function measureGroups(of, rows, X, Y) {
  const m = new Map(); for (const i of rows) { const c = of[i]; if (c < 0) continue; let q = m.get(c); if (!q) m.set(c, q = { c, n: 0, x: 0, y: 0, a: 0, b: 0, d: 0, all: [] }); q.n++; q.x += X[i]; q.y += Y[i]; q.all.push(i); }
  for (const q of m.values()) { q.x /= q.n; q.y /= q.n; for (const i of q.all) { const x = X[i] - q.x, y = Y[i] - q.y; q.a += x * x; q.b += x * y; q.d += y * y; } q.a = q.a / q.n + 1; q.b /= q.n; q.d = q.d / q.n + 1; }
  return m;
}

// One soft blob per group: area by count, shape by how its members lie, stronger where they lie close. tint(rows, step, c) -> colour.
export function groups(rows, clusters, tint, tone = c => c) {
  return (g, { W, H, zoom, X, Y, alive }) => {
    const live = rows.filter(alive), out = [], base = Math.min(W, H) / 2 * .8 * zoom;
    STEPS.forEach((s, n) => {
      const near = Math.log2(zoom), up = n ? Math.log2(AT[n - 1]) : -9, down = n < 2 ? Math.log2(AT[n]) : 99, show = Math.min(1, Math.max(0, (near - up) / .25 + .5)) * Math.min(1, Math.max(0, (down - near) / .25 + .5)); if (!show) return;      // two steps fade into each other
      const m = [...measureGroups(clusters[s], live, X, Y).values()].filter(q => q.n > 3).sort((a, b) => b.n - a.n), thick = q => q.n / Math.sqrt(Math.max(1, q.a * q.d - q.b * q.b)), top = m.map(thick).sort((a, b) => b - a)[Math.floor(m.length * .1)] || 1;
      for (const q of m) {
        const r = Math.min(base * Math.sqrt(q.n / live.length), 40 + 2.2 * Math.sqrt(q.a + q.d)), turn = Math.atan2(2 * q.b, q.a - q.d) / 2, mid = (q.a + q.d) / 2, off = Math.hypot((q.a - q.d) / 2, q.b), flat = Math.min(1.7, Math.sqrt(Math.sqrt((mid + off) / Math.max(1, mid - off)))); if (q.x < -2 * r || q.y < -2 * r || q.x > W + 2 * r || q.y > H + 2 * r) continue;
        const color = tone(tint?.(q.all, s, q.c) || EIGHT[clusters.big[q.all[0]] % 8]), a = show * (.22 + .4 * Math.min(1, thick(q) / top)); g.save(); g.translate(q.x, q.y); g.rotate(turn); g.scale(r * flat, r / flat);
        const f = g.createRadialGradient(0, 0, 0, 0, 0, 1); f.addColorStop(0, rgba(color, a)); f.addColorStop(.7, rgba(color, a * .7)); f.addColorStop(1, rgba(color, 0)); g.fillStyle = f; g.beginPath(); g.arc(0, 0, 1, 0, 7); g.fill(); g.restore();
        if (show > .5 && q.n >= (n === 2 ? 4 : 6)) out.push({ text: clusters.names[s][q.c], x: q.x, y: q.y, color: '#191919', px: 15 - n, node: [s, q.c] });
      }
    });
    return out.slice(0, W < 500 ? 12 : 30);
  };
}

// From afar the links run group to group: one line per pair, thicker and darker the more and the stronger they are. gain: from the few strongest pairs to all, the weak ones clearer too.
export const bundled = zoom => zoom < AT[1];
export function bundles(links, clusters, shown, color) {
  const made = {}; const of = s => (made[s] ||= (() => { const m = new Map(), c = clusters[s], N = clusters.names[s].length; links.strength.forEach((t, k) => { const i = links.pairs[2 * k], j = links.pairs[2 * k + 1]; if (!shown[i] || !shown[j]) return; const a = Math.min(c[i], c[j]), b = Math.max(c[i], c[j]); if (a < 0 || a === b) return; m.set(a * N + b, (m.get(a * N + b) || 0) + .3 + t); }); return [...m].sort((p, q) => q[1] - p[1]).slice(0, 700).map(([k, w]) => [Math.floor(k / N), k % N, w]); })());
  const rows = Array.from(shown.keys()).filter(i => shown[i]);
  return (g, { zoom, X, Y, alive, gain }) => {
    if (!bundled(zoom)) return []; const s = zoom < AT[0] ? 'small' : 'tiny', L = of(s).slice(0, 8 + 400 * gain ** 1.5), at = measureGroups(clusters[s], rows.filter(alive), X, Y), top = L[0]?.[2] || 1; g.strokeStyle = color; g.lineCap = 'round';
    for (const [a, b, w] of L) { const p = at.get(a), q = at.get(b); if (!p || !q) continue; const t = (w / top) ** (1.1 - .35 * gain); g.globalAlpha = .12 + .06 * gain + .42 * t; g.lineWidth = .7 + (6 - 2 * gain) * t; g.beginPath(); g.moveTo(p.x, p.y); g.lineTo(q.x, q.y); g.stroke(); }
    g.globalAlpha = 1; return [];
  };
}

// ---- the difference between two states of the map ----
// Turn, mirror, move and scale b onto a as a whole, so that what still moves has moved against the rest. a, b: xyz per show; rows: shows in both.
export function align(a, b, rows, dim) {
  const mid = v => [0, 1, 2].map(k => rows.reduce((t, i) => t + v[3 * i + k], 0) / rows.length), size = (v, m) => Math.sqrt(rows.reduce((t, i) => t + (v[3 * i] - m[0]) ** 2 + (v[3 * i + 1] - m[1]) ** 2 + (v[3 * i + 2] - m[2]) ** 2, 0) / rows.length);
  const A = mid(a), B = mid(b), s = size(a, A) / (size(b, B) || 1); let M = [0, 1, 2].map(r => [0, 1, 2].map(c => rows.reduce((t, i) => t + (a[3 * i + r] - A[r]) * (b[3 * i + c] - B[c]), 0) / rows.length)); if (dim === 2) M[2][2] = 1;
  const flip = m => { const c = (r, k) => m[(r + 1) % 3][(k + 1) % 3] * m[(r + 2) % 3][(k + 2) % 3] - m[(r + 1) % 3][(k + 2) % 3] * m[(r + 2) % 3][(k + 1) % 3], d = m[0][0] * c(0, 0) + m[0][1] * c(0, 1) + m[0][2] * c(0, 2) || 1e-12; return [0, 1, 2].map(r => [0, 1, 2].map(k => c(r, k) / d)); };      // inverse, transposed
  const len = m => Math.hypot(...m.flat()); for (let n = 0; n < 60; n++) { const I = flip(M), g = Math.sqrt(len(I) / len(M)); M = M.map((r, y) => r.map((x, k) => (x * g + I[y][k] / g) / 2)); }      // Newton's way to the nearest rotation (Higham 1986)
  const out = new Float32Array(b.length); for (let i = 0; i < b.length / 3; i++) for (let r = 0; r < 3; r++) out[3 * i + r] = A[r] + s * (M[r][0] * (b[3 * i] - B[0]) + M[r][1] * (b[3 * i + 1] - B[1]) + M[r][2] * (b[3 * i + 2] - B[2])); return out;
}
// Each group's middle and spread in both states. rowsA, rowsB: the members counted in each.
export function moves(of, a, b, rowsA, rowsB) {
  const sum = (v, rows) => { const m = new Map(); for (const i of rows) { const c = of[i]; if (c < 0) continue; let q = m.get(c); if (!q) m.set(c, q = { n: 0, at: [0, 0, 0], sq: 0 }); q.n++; for (let k = 0; k < 3; k++) { q.at[k] += v[3 * i + k]; q.sq += v[3 * i + k] ** 2; } } for (const q of m.values()) { q.at = q.at.map(x => x / q.n); q.spread = Math.sqrt(Math.max(0, q.sq / q.n - q.at.reduce((t, x) => t + x * x, 0))); } return m; };
  const A = sum(a, rowsA), B = sum(b, rowsB), out = []; for (const [c, p] of A) { const q = B.get(c); if (q && p.n >= 4 && q.n >= 4) out.push({ c, n: p.n, from: p.at, to: q.at, far: Math.hypot(...p.at.map((x, k) => x - q.at[k])), loose: q.spread / (p.spread || 1) }); }
  const mid = out.map(m => m.loose).sort((x, y) => x - y)[out.length >> 1] || 1; for (const m of out) m.held = m.loose < mid * .9 ? 1 : m.loose > mid * 1.1 ? -1 : 0;      // against the usual group, since every group is tightest where it was found
  return out.sort((x, y) => y.far - x.far);
}
export const HELD = { 1: '#0f766e', 0: '#64748b', '-1': '#c2410c' };
export function arrows(g, list, { project, W, H, tone, halo, taken }) {
  const out = []; let named = 0;
  list.forEach((m, k) => {
    const a = project(...m.from), b = project(...m.to), d = Math.hypot(b[0] - a[0], b[1] - a[1]), c = tone(HELD[m.held]), w = m.on ? 4 : m.wide; g.globalAlpha = m.on === false ? .25 : .9; g.strokeStyle = g.fillStyle = c; g.lineCap = 'round';
    if (d < 5) { g.beginPath(); g.arc(b[0], b[1], 3, 0, 7); g.fill(); } else {
      const u = [(b[0] - a[0]) / d, (b[1] - a[1]) / d], h = Math.min(d * .6, 6 + 2 * w); for (const [s, l] of [[halo, w + 2.5], [c, w]]) { g.strokeStyle = s; g.lineWidth = l; g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0] - u[0] * h * .8, b[1] - u[1] * h * .8); g.stroke(); }
      g.beginPath(); g.moveTo(b[0], b[1]); g.lineTo(b[0] - u[0] * h - u[1] * h * .5, b[1] - u[1] * h + u[0] * h * .5); g.lineTo(b[0] - u[0] * h + u[1] * h * .5, b[1] - u[1] * h - u[0] * h * .5); g.closePath(); g.fill();
    }
    g.globalAlpha = 1; out.push({ node: m.node, box: [b[0] - 11, b[1] - 11, b[0] + 11, b[1] + 11] });
    if (!m.on && named >= (W < 500 ? 6 : 14)) return; const font = '600 13px system-ui, sans-serif', t = measure(g, font, m.text), x = Math.max(4, Math.min(W - t - 4, b[0] - t / 2)); for (const y of [b[1] + 14, b[1] - 14]) { const box = [x - 2, y - 8, x + t + 2, y + 8]; if (!free(taken, box, W, H)) continue; taken.push(box); stamp(g, { text: m.text, font, w: t }, x, y, c, halo); out.push({ node: m.node, text: m.text, box }); named++; break; }
  });
  return out;
}
