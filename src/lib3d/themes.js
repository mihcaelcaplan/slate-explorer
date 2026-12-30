// Looks for the map, each made to show groups. A look is { theme, under(rows) } for stars.js: what lies behind the dots, and their colours.
const NIGHT = { '#257de0': '#4f9ff2', '#f47230': '#f08a4b', '#00b894': '#1fc9a7', '#f2a600': '#e8b13a', '#ee7fac': '#f08cb4', '#008a17': '#3fc257', '#6a4ce2': '#a08ff5', '#ec4647': '#f07374',
  '#7a7a7a': '#8ea4c4', '#b9b9b9': '#5d6b80', '#8fb4d9': '#5f8fc4', '#191919': '#e8edf4', '#555': '#aebccd', '#0f766e': '#5eead4', '#64748b': '#7f93b2', '#7a48bd': '#b99cf7', '#b3204d': '#ff6a93', '#e3a5b8': '#c97f97', '#c2410c': '#fb9a6a', '#1d4ed8': '#8fb0ff', '#0d9488': '#4fd6c8' };
export const EIGHT = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'];
export const night = { bg: '#0d1320', ink: '#eef2f8', halo: '#0d1320', glow: true, tone: c => NIGHT[c] || c };
export const THEMES = [['', 'Plain'], ['density', 'Density'], ['islands', 'Islands'], ['night', 'Night']];

// Lines where a grid of values crosses a level (marching squares), as pairs of points in grid units.
export function crossings(v, w, h, level) {
  const out = [], mix = (a, b) => (level - a) / (b - a);
  for (let y = 0; y < h - 1; y++) for (let x = 0; x < w - 1; x++) {
    const a = v[y * w + x], b = v[y * w + x + 1], c = v[(y + 1) * w + x + 1], d = v[(y + 1) * w + x], p = [];
    if (a > level !== b > level) p.push([x + mix(a, b), y]); if (b > level !== c > level) p.push([x + 1, y + mix(b, c)]);
    if (d > level !== c > level) p.push([x + mix(d, c), y + 1]); if (a > level !== d > level) p.push([x, y + mix(a, d)]);
    for (let k = 0; k + 1 < p.length; k += 2) out.push(p[k], p[k + 1]);
  }
  return out;
}

// How crowded each place of the screen is: a grid of counts, blurred. Three box blurs each way are close to a bell curve.
function crowd(rows, X, Y, w, h, cell, r) {
  let v = new Float32Array(w * h), t = new Float32Array(w * h), top = 0;
  for (const i of rows) { const x = Math.round(X[i] / cell), y = Math.round(Y[i] / cell); if (x >= 0 && y >= 0 && x < w && y < h) v[y * w + x]++; }
  for (let n = 0; n < 3; n++) for (const [step, len, lines, jump] of [[1, w, h, w], [w, h, w, 1]]) {
    for (let l = 0; l < lines; l++) { const o = l * jump; let sum = 0; for (let k = -r; k < len; k++) { if (k + r < len) sum += v[o + (k + r) * step]; if (k - r - 1 >= 0) sum -= v[o + (k - r - 1) * step]; if (k >= 0) t[o + k * step] = sum / (2 * r + 1); } }
    [v, t] = [t, v];
  }
  for (const x of v) if (x > top) top = x;
  return { v, top };
}
const mid = l => { const s = [...l].sort((a, b) => a - b); return s[s.length >> 1]; }, rgb = c => [1, 3, 5].map(k => parseInt(c.slice(k, k + 2), 16));
function strokes(g, p, cell) { g.beginPath(); for (let k = 0; k < p.length; k += 2) { g.moveTo(p[k][0] * cell, p[k][1] * cell); g.lineTo(p[k + 1][0] * cell, p[k + 1][1] * cell); } g.stroke(); }

// The crowds of the shows given: a tint and four contour lines.
export function density(rows) {
  const im = document.createElement('canvas'), CELL = 7;
  return (g, { W, H, zoom, X, Y, alive }) => {
    const w = Math.ceil(W / CELL) + 1, h = Math.ceil(H / CELL) + 1, { v, top } = crowd(rows.filter(alive), X, Y, w, h, CELL, Math.max(1, Math.round(1.9 * Math.min(3, zoom ** .5)))); if (!top) return [];
    im.width = w; im.height = h; const q = im.getContext('2d'), d = q.createImageData(w, h);
    for (let k = 0; k < v.length; k++) { const s = Math.min(1, v[k] / top) ** .7; d.data[4 * k] = 37 + 40 * (1 - s); d.data[4 * k + 1] = 100 + 60 * (1 - s); d.data[4 * k + 2] = 200 + 40 * (1 - s); d.data[4 * k + 3] = 165 * s; }
    q.putImageData(d, 0, 0); g.imageSmoothingEnabled = true; g.globalAlpha = 1; g.drawImage(im, 0, 0, w * CELL, h * CELL);
    g.strokeStyle = '#1757ac'; g.lineWidth = 1; [.08, .22, .42, .68].forEach((l, n) => { g.globalAlpha = .3 + .12 * n; strokes(g, crossings(v, w, h, l * top), CELL); });
    g.globalAlpha = 1; return [];
  };
}

// Clusters as countries: each place belongs to the cluster most crowded there. Few large ones from afar, more small ones close by.
// clusters: { big: [per show], small: [per show], names: { big, small } }
export function islands(rows, clusters) {
  const im = document.createElement('canvas'), by = k => { const m = new Map(); for (const i of rows) { const c = clusters[k][i]; if (c >= 0) { if (!m.has(c)) m.set(c, []); m.get(c).push(i); } } return [...m]; }, sets = { big: by('big'), small: by('small') };
  return (g, { W, H, zoom, X, Y, alive }) => {
    const k = zoom < 1.9 ? 'big' : 'small', CELL = W > 700 ? 11 : 9, w = Math.ceil(W / CELL) + 1, h = Math.ceil(H / CELL) + 1, r = Math.max(1, Math.round(1.1 * Math.min(3, zoom ** .5))), first = new Float32Array(w * h), second = new Float32Array(w * h), who = new Int16Array(w * h).fill(-1), F = [], out = [];
    for (const [c, all] of sets[k]) {
      const here = all.filter(i => alive(i) && X[i] > -40 && Y[i] > -40 && X[i] < W + 40 && Y[i] < H + 40); if (here.length < 4) continue;
      const f = crowd(here, X, Y, w, h, CELL, r), n = F.length, low = f.top * .14; F.push({ c, all: here, ...f, low });
      for (let j = 0; j < first.length; j++) { const x = f.v[j]; if (x > first[j]) { second[j] = first[j]; first[j] = x; who[j] = x > low ? n : -1; } else if (x > second[j]) second[j] = x; }
    }
    im.width = w; im.height = h; const q = im.getContext('2d'), d = q.createImageData(w, h), colors = F.map(f => rgb(EIGHT[clusters.big[f.all[0]] % 8]));
    for (let j = 0; j < who.length; j++) if (who[j] >= 0) { const c = colors[who[j]]; d.data.set([c[0], c[1], c[2], 60], 4 * j); }
    q.putImageData(d, 0, 0); g.imageSmoothingEnabled = true; g.globalAlpha = 1; g.drawImage(im, -CELL / 2, -CELL / 2, w * CELL, h * CELL);
    const edge = new Float32Array(w * h);
    F.forEach((f, n) => {
      const mx = mid(f.all.map(i => X[i])) / CELL, my = mid(f.all.map(i => Y[i])) / CELL; let best = 1e9, at = -1;      // the name goes on the crowded own ground nearest the middle
      for (let j = 0; j < edge.length; j++) { const o = who[j] === n ? second[j] : first[j]; edge[j] = Math.min(f.v[j] - o, f.v[j] - f.low); if (who[j] === n && f.v[j] > f.top * .4) { const far = (j % w - mx) ** 2 + (Math.floor(j / w) - my) ** 2; if (far < best) { best = far; at = j; } } }
      if (at < 0) return; g.strokeStyle = EIGHT[clusters.big[f.all[0]] % 8]; g.globalAlpha = .75; g.lineWidth = 1.4; strokes(g, crossings(edge, w, h, 0), CELL);
      out.push({ text: clusters.names[k][f.c], x: (at % w) * CELL, y: Math.floor(at / w) * CELL, color: '#191919', px: k === 'big' ? 15 : 13, n: f.all.length });
    });
    g.globalAlpha = 1; return out.sort((a, b) => b.n - a.n);
  };
}
