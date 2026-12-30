// The layers as spaces: every show's full vector, the main directions, and who is truly near whom. Nearness here is the angle between
// full vectors of one layer and nothing else (the Meaning lists add shared genres for the whole; a direction in space cannot).
import { json } from '../../core/data.js';
import { unpack } from '../../core/taste-maths.js';
import { dot, unit } from './maths.js';

export const AXIS = ['#c2410c', '#1d4ed8', '#0d9488'], RANK = { pin: '#191919', near: '#b3204d', close: '#e07a3f', wide: '#d9a866', rest: '#8b98ad' }, KEEP = { stay: '#0d9488', leave: '#c2410c', come: '#7a48bd' };
export const rgb = (c, a = 1) => [1, 3, 5].map(k => parseInt(c.slice(k, k + 2), 16)).concat(Math.round(a * 255));

const TABLE = Uint32Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n; });
const crc = b => { let c = -1; for (let i = 0; i < b.length; i++) c = TABLE[(c ^ b[i]) & 255] ^ (c >>> 8); return (c ^ -1) >>> 0; };

const opened = new WeakMap();
export function openSpaces(pool) { if (!opened.has(pool)) opened.set(pool, open(pool).catch(e => { opened.delete(pool); throw e; })); return opened.get(pool); }
async function open(pool) {
  const base = `${import.meta.env.BASE_URL}data/`, bytes = f => fetch(base + f).then(r => { if (!r.ok) throw new Error(`${f} is missing`); return r.arrayBuffer(); });
  const [p, about, dirs, map] = await Promise.all([pool.load(), json('space.json'), bytes('space-directions.bin'), json('map.json')]);
  if (!about || !map) throw new Error('The directions are not built yet (scripts/space/directions.py).');
  // Everything here goes by a show's place in the pool, so files made from another pool would put the wrong names on the dots.
  const words = await json('space-words.json'), stale = 'The Space data was made from another set of shows than the map. Run: sh scripts/space/build.sh', order = crc(new TextEncoder().encode(p.shows.map(x => x.id).join('\n')));
  if (!words || about.made_from?.order !== order || words.order !== order) throw new Error(stale);
  const n = p.shows.length, common = new Map(), made = {}, all = new Int16Array(dirs), first = {}; let at = 0; for (const [l, x] of Object.entries(about.layers)) { first[l] = at; at += x.dims * about.k; }
  const tidy = g => String(g).toLowerCase().replace(/ (?:(?:television|tv) )?series$/, '').trim(), genres = p.shows.map(x => [...new Set((x.genres || []).map(tidy))]);

  for (const g of genres) for (const x of g) common.set(x, (common.get(x) || 0) + 1 / n);

  // A show's title, with its year where another show has the same one.
  const twice = new Map(); p.shows.forEach(x => twice.set(x.title, (twice.get(x.title) || 0) + 1)); const title = i => p.shows[i].title + (twice.get(p.shows[i].title) > 1 && p.shows[i].year ? ` (${p.shows[i].year})` : '');

  async function layer(l) {
    return made[l] ??= (async () => {
      const { dims, axes } = about.layers[l], [m, said, V] = await Promise.all([json(`map-${l}.json`), bytes(`space-words-${l}.bin`).then(b => new Uint16Array(b)), l === 'whole' ? p.vectors : bytes(`map-${l}.bin`).then(b => { if (crc(new Uint8Array(b)) !== about.made_from.files[`map-${l}.bin`]) throw new Error(stale); return unpack(b, dims); })]);
      const has = new Float32Array(n).fill(1); for (const i of m.without) has[i] = 0;
      const main = Array.from({ length: about.k }, (_, k) => unit(Float64Array.from({ length: dims }, (_, j) => all[first[l] + k * dims + j]))), vec = i => V.subarray(i * dims, (i + 1) * dims), sims = new Map();
      const S = { id: l, title, dims, has, axes, main, vec, clusters: m.clusters, rows: Array.from(has.keys()).filter(i => has[i]) };
      // the words and genres of a show in this layer, and how common a word is among all shows
      const W = words.layers[l], often = new Map(W.words.map((w, k) => [w, W.share[k]])); S.terms = i => { const o = [...genres[i]]; for (let k = i * W.per; k < (i + 1) * W.per && said[k] < 65535; k++) o.push(W.words[said[k]]); return o; }; S.often = t => Math.max(often.get(t) || 0, common.get(t) || 0);
      // cosine of every show with a vector given
      S.along = q => { const s = new Float32Array(n); for (let i = 0; i < n; i++) { let t = 0; for (let k = 0, o = i * dims; k < dims; k++) t += V[o + k] * q[k]; s[i] = t; } return s; };
      // a show's neighbours in the full vectors: order (nearest first, itself left out), rank per show, true distance per show
      S.near = i => { if (!sims.has(i)) { const sim = S.along(vec(i)), order = S.rows.filter(j => j !== i).sort((a, b) => sim[b] - sim[a]), rank = new Int32Array(n).fill(1e6), dist = Float32Array.from(sim, x => Math.sqrt(Math.max(0, 2 - 2 * x))); dist[i] = 0; order.forEach((j, r) => { rank[j] = r + 1; }); rank[i] = 0; sims.set(i, { sim, order, rank, dist, far: dist[order[Math.floor(order.length * .9)]] }); if (sims.size > 30) sims.delete(sims.keys().next().value); } return sims.get(i); };
      // the numbers of every show along up to 12 directions, 12 a show
      S.coords = D => { const P = new Float32Array(12 * n); D.forEach((d, k) => { const s = S.along(d); for (let i = 0; i < n; i++) P[12 * i + k] = s[i]; }); return P; };
      return S;
    })().catch(e => { delete made[l]; throw e; });
  }
  // Each show's move from layer A to layer B: B is turned as a whole onto A, then the difference of the two unit vectors, less the average move, at length 1.
  const moved = {};
  const moves = (A, B) => moved[`${A.id}/${B.id}`] ??= (async () => {
    const flip = Object.keys(about.layers).indexOf(A.id) > Object.keys(about.layers).indexOf(B.id), [a, b] = flip ? [B, A] : [A, B], T = new Int16Array(await bytes(`space-turn-${a.id}-${b.id}.bin`)), D = a.dims, E = b.dims, rows = a.rows.filter(i => b.has[i]), M = new Float32Array(n * D);
    const mid = S => { const m = new Float64Array(S.dims); for (const i of S.rows) { const v = S.vec(i); for (let k = 0; k < m.length; k++) m[k] += v[k] / S.rows.length; } return m; }, ma = mid(a), mb = mid(b), x = new Float64Array(D), y = new Float64Array(D), avg = new Float64Array(D);
    for (const i of rows) { const va = a.vec(i), vb = b.vec(i); let lx = 0, ly = 0; for (let r = 0; r < D; r++) { x[r] = va[r] - ma[r]; let s = 0; for (let c = 0, o = r * E; c < E; c++) s += T[o + c] * (vb[c] - mb[c]); y[r] = s; lx += x[r] ** 2; ly += s * s; } lx = Math.sqrt(lx) || 1; ly = Math.sqrt(ly) || 1; for (let r = 0; r < D; r++) { M[i * D + r] = (y[r] / ly - x[r] / lx) * (flip ? -1 : 1); avg[r] += M[i * D + r] / rows.length; } }
    for (const i of rows) { let l = 0; for (let r = 0; r < D; r++) { M[i * D + r] -= avg[r]; l += M[i * D + r] ** 2; } l = Math.sqrt(l) || 1; for (let r = 0; r < D; r++) M[i * D + r] /= l; }
    // the shows whose move points most nearly the same way as show i's: [{ i, sim }]
    return i => rows.filter(j => j !== i).map(j => { let s = 0; for (let r = 0; r < D; r++) s += M[i * D + r] * M[j * D + r]; return { i: j, sim: s }; }).sort((p, q) => q.sim - p.sim);
  })();
  // What sets one set of shows apart from another: the genre whose share differs most. null when nothing does.
  const apart = (rows, others) => { const c = new Map(); for (const [R, w] of [[rows, 1 / rows.length], [others, -1 / others.length]]) for (const i of R) for (const g of genres[i]) c.set(g, (c.get(g) || 0) + w); const [g, d] = [...c].sort((a, b) => b[1] - a[1])[0] || []; return d > .14 ? g : null; };
  return { p, n, title, map, names: about.names, layer, moves, layers: ['whole', ...map.layers], apart, genres, rank: map.rank };
}

// How far out the usual show lies in a frame, seen from point c: the scale that fits them.
export function reach(S, F, c, rows, q = .9) { const m = F.map(f => dot(f, c)), s = F.map(f => S.along(f)), d = rows.map(i => Math.hypot(...s.map((x, k) => x[i] - m[k]))).sort((a, b) => a - b); return 1 / (d[Math.floor(q * (d.length - 1))] || 1); }
