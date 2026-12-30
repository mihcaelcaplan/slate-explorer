// Boundaries by a small neural net, trained in the browser while one looks: place on the flat picture in, one share per class out.
// Two layers of 24 units; the place is also given as a few waves so that the borders can bend. First it learns from the middles of the small
// groups (lib3d/pyramid.js), then from the shows. A quarter of the shows is never trained on and says how well it separates. No library.
import { dice } from './svm.js';
import { crossings } from './themes.js';

const WAVES = 6, IN = 2 + 2 * WAVES, HID = 24, STEPS = 420, BATCH = 192, DECAY = 2e-3, GRID = 96, CROWD = 56, SPAN = 1.5;

// xy: x, y per show (radius 1); y: class per show; n: classes; group: small group per show
export function neural(xy, y, n, group) {
  const N = y.length, r = dice(9), wave = Array.from({ length: WAVES }, () => { const a = r() * Math.PI * 2, f = 1.2 + 2.6 * r(); return [Math.cos(a) * f, Math.sin(a) * f]; });
  const size = new Array(n).fill(0); for (const c of y) size[c]++; const live = size.filter(s => s >= 4).length; if (live < 2) return null;
  const seen = new Array(n).fill(0), order = Array.from({ length: N }, (_, i) => i); for (let j = N - 1; j > 0; j--) { const q = Math.floor(r() * (j + 1)); [order[q], order[j]] = [order[j], order[q]]; }
  const kept = new Uint8Array(N); for (const i of order) kept[i] = seen[y[i]]++ % 4 === 3 ? 1 : 0; const learn = order.filter(i => !kept[i] && size[y[i]] >= 4), held = order.filter(i => kept[i] && size[y[i]] >= 4);
  const weight = size.map(s => (s >= 4 ? N / (live * s) : 0));      // every class counts the same
  const nodes = new Map(); for (const i of learn) { let q = nodes.get(group[i]); if (!q) nodes.set(group[i], q = { x: 0, y: 0, n: 0, t: new Float32Array(n) }); q.n++; q.x += xy[2 * i]; q.y += xy[2 * i + 1]; q.t[y[i]] += weight[y[i]]; } const mids = [...nodes.values()].map(q => ({ x: q.x / q.n, y: q.y / q.n, t: q.t }));

  // weights and Adam's two memories, layer by layer
  const shape = [[IN, HID], [HID, HID], [HID, n]], bell = () => Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(2 * Math.PI * r()), L = shape.map(([a, b]) => ({ a, b, w: Float32Array.from({ length: (a + 1) * b }, (_, k) => (k % (a + 1) === a ? 0 : bell() / Math.sqrt(a))), g: new Float32Array((a + 1) * b), m: new Float32Array((a + 1) * b), v: new Float32Array((a + 1) * b) }));
  const act = [new Float32Array(IN), new Float32Array(HID), new Float32Array(HID), new Float32Array(n)], err = act.map(a => new Float32Array(a.length)); let step = 0;
  function run(px, py) {
    const f = act[0]; f[0] = px; f[1] = py; for (let k = 0; k < WAVES; k++) { const t = wave[k][0] * px + wave[k][1] * py; f[2 + 2 * k] = Math.sin(t); f[3 + 2 * k] = Math.cos(t); }
    L.forEach(({ a, b, w }, l) => { const i = act[l], o = act[l + 1]; for (let q = 0; q < b; q++) { let s = w[q * (a + 1) + a]; for (let k = 0; k < a; k++) s += w[q * (a + 1) + k] * i[k]; o[q] = l < 2 ? Math.tanh(s) : s; } });
    const o = act[3]; let top = -1e9, sum = 0; for (let c = 0; c < n; c++) if (size[c] >= 4 && o[c] > top) top = o[c]; for (let c = 0; c < n; c++) sum += o[c] = size[c] >= 4 ? Math.exp(o[c] - top) : 0; for (let c = 0; c < n; c++) o[c] /= sum; return o;
  }
  function back(t, whole) {      // t: wanted weight per class
    let sum = 0; for (const x of t) sum += x; for (let c = 0; c < n; c++) err[3][c] = (act[3][c] * sum - t[c]) / whole;
    for (let l = 2; l >= 0; l--) { const { a, b, w, g } = L[l], i = act[l], e = err[l + 1], d = err[l]; d.fill(0); for (let q = 0; q < b; q++) { const o = act[l + 1][q], s = l < 2 ? e[q] * (1 - o * o) : e[q], at = q * (a + 1); for (let k = 0; k < a; k++) { g[at + k] += s * i[k]; d[k] += s * w[at + k]; } g[at + a] += s; } }
  }
  function move() { step++; const rate = .012 * (step < STEPS * .7 ? 1 : .3), c1 = 1 - .9 ** step, c2 = 1 - .999 ** step; for (const { a, w, g, m, v } of L) { for (let k = 0; k < w.length; k++) { const d = g[k]; m[k] += .1 * (d - m[k]); v[k] += .001 * (d * d - v[k]); w[k] -= rate * (m[k] / c1 / (Math.sqrt(v[k] / c2) + 1e-7) + (k % (a + 1) === a ? 0 : DECAY * w[k])); } g.fill(0); } }
  const one = new Float32Array(n), total = mids.reduce((s, q) => s + q.t.reduce((a, b) => a + b, 0), 0);
  function teach() {
    if (step < STEPS * .4) for (const q of mids) { run(q.x, q.y); back(q.t, total); }
    else for (let k = 0; k < BATCH; k++) { const i = learn[Math.floor(r() * learn.length)]; one.fill(0); one[y[i]] = weight[y[i]]; run(xy[2 * i], xy[2 * i + 1]); back(one, BATCH); }
    move();
  }
  // How crowded each place is, so that the shapes end where the shows end.
  const crowd = (() => { let v = new Float32Array(CROWD * CROWD), t = v.slice(), top = 0; for (let i = 0; i < N; i++) { const a = Math.round((xy[2 * i] / SPAN + 1) / 2 * (CROWD - 1)), b = Math.round((xy[2 * i + 1] / SPAN + 1) / 2 * (CROWD - 1)); if (a >= 0 && b >= 0 && a < CROWD && b < CROWD) v[b * CROWD + a]++; }
    for (let k = 0; k < 6; k++) { for (let b = 0; b < CROWD; b++) for (let a = 0; a < CROWD; a++) { let s = 0; for (const d of [-1, 0, 1]) { const p = k % 2 ? a : a + d, q = k % 2 ? b + d : b; if (p >= 0 && q >= 0 && p < CROWD && q < CROWD) s += v[q * CROWD + p]; } t[b * CROWD + a] = s / 3; } [v, t] = [t, v]; } for (const x of v) if (x > top) top = x;
    return (px, py) => { const a = (px / SPAN + 1) / 2 * (CROWD - 1), b = (py / SPAN + 1) / 2 * (CROWD - 1), i = Math.floor(a), j = Math.floor(b); if (i < 0 || j < 0 || i >= CROWD - 1 || j >= CROWD - 1) return 0; const u = a - i, w = b - j; return ((v[j * CROWD + i] * (1 - u) + v[j * CROWD + i + 1] * u) * (1 - w) + (v[(j + 1) * CROWD + i] * (1 - u) + v[(j + 1) * CROWD + i + 1] * u) * w) / top; }; })();
  return {
    n, run, crowd, done: () => step >= STEPS, step: () => step,
    train(ms) { const t0 = performance.now(); do teach(); while (step < STEPS && performance.now() - t0 < ms); },
    placed() { return Array.from({ length: N }, (_, i) => { const o = run(xy[2 * i], xy[2 * i + 1]); let b = 0; for (let c = 1; c < n; c++) if (o[c] > o[b]) b = c; return b; }); },
    right() { const hit = new Array(n).fill(0), all = new Array(n).fill(0); for (const i of held) { const o = run(xy[2 * i], xy[2 * i + 1]); let b = 0; for (let c = 1; c < n; c++) if (o[c] > o[b]) b = c; all[y[i]]++; if (b === y[i]) hit[y[i]]++; } const l = all.map((a, c) => (a ? hit[c] / a : null)).filter(x => x != null); return l.reduce((a, b) => a + b, 0) / l.length; },
  };
}

// The layer behind the dots: soft closed shapes, stronger where the net is sure. Worked out again for the part in view when the map rests.
export function hulls(net, colors, tone) {
  const im = document.createElement('canvas'); im.width = im.height = GRID; const q = im.getContext('2d'), d = q.createImageData(GRID, GRID), rgb = colors.map(c => { const t = tone(c); return [1, 3, 5].map(k => parseInt(t.slice(k, k + 2), 16)); }); let made = null, edge = [], LOW = .035;
  function make(x0, y0, x1, y1, key) {
    const P = Array.from({ length: net.n }, () => new Float32Array(GRID * GRID)), near = new Float32Array(GRID * GRID), who = new Set();
    for (let j = 0; j < GRID; j++) for (let i = 0; i < GRID; i++) { const k = j * GRID + i, x = x0 + (x1 - x0) * i / (GRID - 1), y = y0 + (y1 - y0) * j / (GRID - 1), c = net.crowd(x, y); near[k] = c - LOW; if (c < LOW * .3) { d.data[4 * k + 3] = 0; for (const p of P) p[k] = 0; continue; } const o = net.run(x, y); let b = 0; for (let e = 0; e < net.n; e++) { P[e][k] = o[e]; if (o[e] > o[b]) b = e; } who.add(b); const sure = (o[b] - 1 / net.n) / (1 - 1 / net.n); d.data.set([...rgb[b], (22 + 95 * sure) * Math.min(1, c / LOW)], 4 * k); }
    q.putImageData(d, 0, 0); const f = new Float32Array(GRID * GRID); edge = [...who].map(c => { for (let k = 0; k < f.length; k++) { let o = 0; for (let e = 0; e < net.n; e++) if (e !== c && P[e][k] > o) o = P[e][k]; f[k] = Math.min(P[c][k] - o, near[k] * 4); } return [c, crossings(f, GRID, GRID, 0)]; }); made = { x0, y0, x1, y1, key };
  }
  return (g, { project, W, H, rest }) => {
    const [ox, oy] = project(0, 0), sx = project(1, 0)[0] - ox, sy = project(0, 1)[1] - oy, x0 = Math.max(-SPAN, -ox / sx), x1 = Math.min(SPAN, (W - ox) / sx), y0 = Math.max(-SPAN, (H - oy) / sy), y1 = Math.min(SPAN, -oy / sy), key = [x0, x1, y0, y1, net.step()].map(v => v.toFixed(3)).join(); if (x1 <= x0 || y1 <= y0) return [];
    if (!made || (made.key !== key && (rest || !net.done()))) make(x0, y0, x1, y1, key);
    const m = made, cw = (m.x1 - m.x0) / (GRID - 1), ch = (m.y1 - m.y0) / (GRID - 1), at = p => [ox + (m.x0 + p[0] * cw) * sx, oy + (m.y0 + p[1] * ch) * sy]; g.save(); g.imageSmoothingEnabled = true; const a = at([-.5, -.5]), b = at([GRID - .5, GRID - .5]); g.translate(a[0], a[1]); g.scale((b[0] - a[0]) / GRID, (b[1] - a[1]) / GRID); g.drawImage(im, 0, 0); g.restore();
    g.lineWidth = 2; g.lineCap = 'round'; for (const [c, pts] of edge) { g.strokeStyle = tone(colors[c]); g.beginPath(); for (let k = 0; k < pts.length; k += 2) { g.moveTo(...at(pts[k])); g.lineTo(...at(pts[k + 1])); } g.stroke(); }
    return [];
  };
}
