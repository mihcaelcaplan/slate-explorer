// Do the moves from one layer to another fall into groups of their own? k-means (8) on the displacements, after turning one layer to fit the other in 12
// dimensions; the same again with the shows of the second layer shuffled. If the real groups hold no more than the shuffled ones, they are not worth drawing.
//   node scripts/space/flow-check.mjs
import fs from 'node:fs';
import { dot, fitTurn, kmeans } from '../../src/tabs/space/maths.js';
import { unpack } from '../../src/core/taste-maths.js';
const D = new URL('../../public/data/', import.meta.url), read = f => { const b = fs.readFileSync(new URL(f, D)); return b.buffer.slice(b.byteOffset, b.byteOffset + b.length); }, json = f => JSON.parse(fs.readFileSync(new URL(f, D)));
const about = json('space.json'), n = json('map.json').rank.length, dirs = new Int16Array(read('space-directions.bin')), L = {}; let at = 0;
for (const [l, x] of Object.entries(about.layers)) {
  const V = unpack(read(l === 'whole' ? 'pool-vectors.bin' : `map-${l}.bin`), x.dims), gone = new Set(json(`map-${l}.json`).without), from = at, rows = [...Array(n).keys()].filter(i => !gone.has(i)); at += 12 * x.dims;
  const Z = Array.from({ length: n }, (_, i) => Float64Array.from({ length: 12 }, (_, k) => { let s = 0; for (let j = 0; j < x.dims; j++) s += V[i * x.dims + j] * dirs[from + k * x.dims + j] / 32767; return s; }));
  const mid = Array.from({ length: 12 }, (_, k) => rows.reduce((t, i) => t + Z[i][k], 0) / rows.length); let v = 0; for (const i of rows) { for (let k = 0; k < 12; k++) Z[i][k] -= mid[k]; v += dot(Z[i], Z[i]); } const s = Math.sqrt(v / rows.length); for (const i of rows) for (let k = 0; k < 12; k++) Z[i][k] /= s; L[l] = { Z, rows, gone };
}
let seed = 5; const rnd = () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296, shuffled = a => { a = [...a]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
function held(a, b, mixed) {
  const rows = L[a].rows.filter(i => !L[b].gone.has(i)), with_ = mixed ? shuffled(rows) : rows, pairs = rows.map((i, j) => [L[a].Z[i], L[b].Z[with_[j]]]), R = fitTurn(pairs, 12), X = pairs.map(([x, y]) => Float64Array.from(x, (v, r) => dot(R[r], y) - v)), m = Array.from({ length: 12 }, (_, c) => X.reduce((t, x) => t + x[c], 0) / X.length);
  return 1 - kmeans(X, 8, { starts: 3, rounds: 30 }).loss / X.reduce((t, x) => t + x.reduce((s, v, c) => s + (v - m[c]) ** 2, 0), 0);
}
for (const [a, b] of [['genre', 'theme'], ['hook', 'theme'], ['genre', 'engine'], ['engine', 'character_question'], ['hook', 'genre'], ['character_question', 'theme']]) { const z = [1, 2, 3].map(() => held(a, b, true)); console.log(`${a} to ${b}: 8 groups hold ${held(a, b).toFixed(3)}; shuffled ${z.map(x => x.toFixed(3)).join(' ')}`); }
