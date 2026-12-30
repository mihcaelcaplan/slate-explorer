// The bubble of a slate at a point in time: a soft skin around its shows, with great circles in 3D to give it depth. The skin is not a mesh. Every
// show spreads a small blot on a coarse sheet of the screen; the skin is the line where the blots together are as thick as at nine in ten of the
// shows. So two separate territories give two bubbles, it is right from every side, and it costs a few passes over a small grid per frame.
import { crossings } from './themes.js';

const CELL = 7, HOLDS = .9;
// slates: [{ color, rows, weight(i, year): 0 to 1, text(year, n) }]; circles: false on UMAP, where size and direction mean little
export function bubbles(slates, { circles = true, tone = c => c, last }) {
  const im = document.createElement('canvas');
  return (g, { W, H, zoom, X, Y, P, project, year, flat }) => {
    const now = Math.min(year, last), w = Math.ceil(W / CELL) + 9, h = Math.ceil(H / CELL) + 9, r = Math.max(1, Math.round(Math.min(W, H) * .031 * zoom / CELL)), names = [];
    slates.forEach((s, at) => {
      const live = [], color = tone(s.color), rgb = [1, 3, 5].map(k => parseInt(color.slice(k, k + 2), 16)); for (const i of s.rows) { const q = s.weight(i, now); if (q > .02) live.push([i, q]); } const n = live.filter(q => q[1] > .5).length; if (!live.length) return;
      let v = new Float32Array(w * h), t = new Float32Array(w * h); const cell = i => [Math.round(X[i] / CELL) + 4, Math.round(Y[i] / CELL) + 4]; for (const [i, q] of live) { const [x, y] = cell(i); if (x >= 0 && y >= 0 && x < w && y < h) v[y * w + x] += q; }
      for (let p = 0; p < 3; p++) for (const [step, len, lines, jump] of [[1, w, h, w], [w, h, w, 1]]) { for (let l = 0; l < lines; l++) { const o = l * jump; let sum = 0; for (let k = -r; k < len; k++) { if (k + r < len) sum += v[o + (k + r) * step]; if (k - r - 1 >= 0) sum -= v[o + (k - r - 1) * step]; if (k >= 0) t[o + k * step] = sum / (2 * r + 1); } } [v, t] = [t, v]; }
      const thick = live.map(([i, q]) => { const [x, y] = cell(i); return x >= 0 && y >= 0 && x < w && y < h ? [v[y * w + x], q, i] : null; }).filter(Boolean).sort((a, b) => b[0] - a[0]); let sum = 0, all = thick.reduce((a, q) => a + q[1], 0), level = 0; for (const q of thick) { sum += q[1]; level = q[0]; if (sum >= all * HOLDS) break; } level *= .97;
      let mx = 0, my = 0, m = 0; const C = [0, 0, 0]; for (const [i, q] of live) { m += q; mx += X[i] * q; my += Y[i] * q; for (let k = 0; k < 3; k++) C[k] += P[3 * i + k] * q; } mx /= m; my /= m; for (let k = 0; k < 3; k++) C[k] /= m;
      if (n >= 4 && level > 0) {
        let top = 0; for (const x of v) if (x > top) top = x; im.width = w; im.height = h; const c = im.getContext('2d'), d = c.createImageData(w, h); for (let k = 0; k < v.length; k++) if (v[k] > level * .8) { const e = Math.min(1, (v[k] - level * .8) / (level * .3)), deep = Math.min(1, (v[k] - level) / (top - level || 1)); d.data.set([...rgb, e * (34 + 46 * Math.max(0, deep))], 4 * k); }
        c.putImageData(d, 0, 0); g.imageSmoothingEnabled = true; g.globalAlpha = 1; g.drawImage(im, -4.5 * CELL, -4.5 * CELL, w * CELL, h * CELL); g.strokeStyle = color; g.lineWidth = 2; g.beginPath(); const p = crossings(v, w, h, level); for (let k = 0; k < p.length; k += 2) { g.moveTo((p[k][0] - 4) * CELL, (p[k][1] - 4) * CELL); g.lineTo((p[k + 1][0] - 4) * CELL, (p[k + 1][1] - 4) * CELL); } g.stroke();
        if (circles && !flat) rings(g, live, m, C, P, project, color);
      }
      g.strokeStyle = g.fillStyle = color; g.lineWidth = .7; for (const [x, q, i] of thick) { if (x < level && n >= 4) { g.globalAlpha = .4 * q; g.beginPath(); g.moveTo(X[i], Y[i]); g.lineTo(mx, my); g.stroke(); } g.globalAlpha = q; g.beginPath(); g.arc(X[i], Y[i], (x < level ? 2.6 : 3.2) * Math.min(2.2, zoom ** .4), 0, 7); g.fill(); } g.globalAlpha = 1;
      let ty = my; while (names.some(q => Math.abs(q.x - mx) < 170 && Math.abs(q.y - ty) < 21)) ty += 21;      // two middles in one place: the names stand one under the other
      names.push({ text: s.text(Math.floor(now + 1e-6), n), x: mx, y: ty, color: s.color, px: 15, node: ['slate', at] });
    });
    return names;
  };
}

// Three great circles of the ellipsoid that has the middle and the spread of the shows, wide enough for nine in ten.
function rings(g, live, m, C, P, project, color) {
  const S = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]; for (const [i, q] of live) for (let a = 0; a < 3; a++) for (let b = 0; b < 3; b++) S[a][b] += q * (P[3 * i + a] - C[a]) * (P[3 * i + b] - C[b]) / m; for (let a = 0; a < 3; a++) S[a][a] += 1e-4;
  const V = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]; for (let n = 0; n < 8; n++) for (const [a, b] of [[0, 1], [0, 2], [1, 2]]) { const t = Math.atan2(2 * S[a][b], S[a][a] - S[b][b]) / 2, c = Math.cos(t), s = Math.sin(t); for (let k = 0; k < 3; k++) { const x = S[k][a], y = S[k][b]; S[k][a] = c * x + s * y; S[k][b] = c * y - s * x; } for (let k = 0; k < 3; k++) { const x = S[a][k], y = S[b][k]; S[a][k] = c * x + s * y; S[b][k] = c * y - s * x; } for (let k = 0; k < 3; k++) { const x = V[k][a], y = V[k][b]; V[k][a] = c * x + s * y; V[k][b] = c * y - s * x; } }      // Jacobi's turns
  const L = [0, 1, 2].map(k => Math.sqrt(Math.max(1e-6, S[k][k]))), far = live.map(([i, q]) => [Math.hypot(...[0, 1, 2].map(k => [0, 1, 2].reduce((t, a) => t + (P[3 * i + a] - C[a]) * V[a][k], 0) / L[k])), q]).sort((a, b) => a[0] - b[0]); let sum = 0, R = 1; for (const [d, q] of far) { sum += q; R = d; if (sum >= m * HOLDS) break; }
  g.strokeStyle = color; g.lineWidth = 1; g.globalAlpha = .45; for (const [a, b] of [[0, 1], [0, 2], [1, 2]]) { g.beginPath(); for (let t = 0; t <= 48; t++) { const u = t / 24 * Math.PI, x = Math.cos(u) * L[a] * R, y = Math.sin(u) * L[b] * R, q = project(...[0, 1, 2].map(k => C[k] + V[k][a] * x + V[k][b] * y)); t ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1]); } g.stroke(); } g.globalAlpha = 1;
}
