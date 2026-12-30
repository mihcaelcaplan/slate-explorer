// The numbers beside a slate's bubble, year by year, in the full vectors of the layer and never on the picture. Pure functions, no page.
// A few shows have a middle that wanders by luck alone. So every move is given with that luck taken off: the middles of two random handfuls
// of n and m shows lie sqrt(v/n + v/m) apart, v being the spread of the slate.
export const LEAST = 4;

// members(year): rows. -> per year { year, n, spread, moved, since }, all as shares of the usual distance between two shows of the pool
export function history(vectors, dims, members, years, usual) {
  const out = []; let first = null, last = null;
  for (const year of years) {
    const rows = members(year), n = rows.length, sum = new Float64Array(dims); for (const i of rows) for (let k = 0; k < dims; k++) sum[k] += vectors[i * dims + k];
    if (n < LEAST) { out.push({ year, n, rows }); continue; }
    let sq = 0; const mid = sum.map(x => x / n); for (const x of mid) sq += x * x; const v = (1 - sq) * n / (n - 1), here = { mid, n, v, set: new Set(rows) };      // the rows have length one
    const from = a => { if (!a) return null; let d = 0, both = 0; for (let k = 0; k < dims; k++) d += (mid[k] - a.mid[k]) ** 2; for (const i of a.set) if (here.set.has(i)) both++; const luck = (v + a.v) / 2 * (1 / n + 1 / a.n - 2 * both / (n * a.n)); return Math.sqrt(Math.max(0, d - luck)) / usual; };
    out.push({ year, n, rows, spread: Math.sqrt(2 * v) / usual, moved: from(last), since: first ? from(first) : 0, first: first?.year ?? year }); here.year = year; first ||= here; last = here;
  }
  return out;
}
// The usual distance between two shows, from a sample.
export function usualDistance(vectors, dims, rows) { const m = new Float64Array(dims); for (const i of rows) for (let k = 0; k < dims; k++) m[k] += vectors[i * dims + k] / rows.length; return Math.sqrt(2 * (1 - m.reduce((t, x) => t + x * x, 0))); }

// Of the five nearest shows of each show of a, among a and b together, the share that belongs to b; and what an even mix would give. Works in slices.
export function* mixing(vectors, dims, a, b) {
  const both = [...a, ...b], B = new Set(b); let hit = 0, all = 0; const K = Math.min(5, both.length - 1);
  for (const i of a) { const best = []; for (const j of both) { if (j === i) continue; let s = 0; for (let k = 0; k < dims; k++) s += vectors[i * dims + k] * vectors[j * dims + k]; if (best.length < K) { best.push([s, j]); best.sort((p, q) => q[0] - p[0]); } else if (s > best[K - 1][0]) { best[K - 1] = [s, j]; best.sort((p, q) => q[0] - p[0]); } } for (const [, j] of best) { all++; if (B.has(j)) hit++; } yield null; }
  return { share: hit / all, even: b.length / (both.length - 1) };
}

// A line over time with a mark at the year shown.
export function spark(values, years, year, color) {
  const W = 118, H = 26, ok = values.map((v, i) => [v, years[i]]).filter(q => q[0] != null), NS = 'http://www.w3.org/2000/svg', s = document.createElementNS(NS, 'svg'), top = Math.max(...ok.map(q => q[0]), 1e-9), low = Math.min(0, ...ok.map(q => q[0])), x = y => 3 + (y - years[0]) / (years.at(-1) - years[0] || 1) * (W - 6), h = v => H - 3 - (v - low) / (top - low) * (H - 6);
  s.setAttribute('viewBox', `0 0 ${W} ${H}`); s.setAttribute('width', W); s.setAttribute('height', H); s.setAttribute('aria-hidden', 'true'); const add = (n, a) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); s.append(e); };
  add('path', { d: ok.map(([v, y], i) => `${i && y - ok[i - 1][1] <= 6 ? 'L' : 'M'}${x(y).toFixed(1)} ${h(v).toFixed(1)}`).join(''), fill: 'none', stroke: color, 'stroke-width': 1.6 });
  const near = ok.reduce((a, q) => (Math.abs(q[1] - year) < Math.abs((a?.[1] ?? 1e9) - year) ? q : a), null); add('line', { x1: x(year), x2: x(year), y1: 0, y2: H, stroke: '#999', 'stroke-width': 1 }); if (near && Math.abs(near[1] - year) <= 5) add('circle', { cx: x(near[1]), cy: h(near[0]), r: 2.6, fill: color }); return s;
}
