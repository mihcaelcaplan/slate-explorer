// What sits near a set of liked shows. Uses the text vectors, never positions on a map. Pure: also runs in node (scripts/taste/check.mjs).
// pool = { shows, index: Map id -> row, vectors: Float32Array of unit rows, dims }

const dot = (p, i, j) => { let s = 0; for (let k = 0, a = i * p.dims, b = j * p.dims; k < p.dims; k++) s += p.vectors[a + k] * p.vectors[b + k]; return s; };
const rowsOf = (p, ids) => [...new Set(ids.map(id => p.index.get(id)).filter(i => i != null))];
const mean = l => l.reduce((a, b) => a + b, 0) / l.length;

// int8 rows, no header -> unit rows
export function unpack(buffer, dims) {
  const raw = new Int8Array(buffer), out = new Float32Array(raw.length);
  for (let i = 0; i < raw.length; i += dims) {
    let n = 0;
    for (let k = 0; k < dims; k++) n += raw[i + k] ** 2;
    n = Math.sqrt(n) || 1;
    for (let k = 0; k < dims; k++) out[i + k] = raw[i + k] / n;
  }
  return out;
}

// Genres as unit rows too: a genre few shows carry counts for more. Made once per pool.
const plainGenre = g => String(g).toLowerCase().replace(/ (?:(?:television|tv) )?(?:series|drama)$/, '').trim();
export const genresOf = x => [...new Set([...(x.genres || []), ...[x.kind || []].flat()].map(plainGenre))];
const made = new WeakMap();
function genreRows(p) {
  if (made.has(p)) return made.get(p);
  const lists = p.shows.map(genresOf), count = new Map();
  for (const l of lists) for (const g of l) count.set(g, (count.get(g) || 0) + 1);
  const rows = lists.map(l => {
    const w = l.map(g => [g, Math.log(p.shows.length / count.get(g))]), n = Math.hypot(...w.map(x => x[1])) || 1;
    return new Map(w.map(([g, x]) => [g, x / n]));
  });
  made.set(p, rows);
  return rows;
}
const shared = (a, b) => { let s = 0; for (const [g, x] of a) s += x * (b.get(g) || 0); return s; };

// How much shared genres count beside the text. On pairs that belong together (data/taste/scores.json) text plus genres beats text alone:
// clearly for sequels, a little for shows by one maker. In the held-out check (check.json) it helps in the nearest 50 for one maker's
// shows and not in the nearest 20. Neither is a person's taste.
export const GENRE = 0.6;

// Nearest shows that are not liked, nearest first: [{ id, score, closest_to }]
// Two shows are as close as the cosine of their text vectors plus GENRE times the overlap of their genres, over 1 + GENRE.
// score is that closeness to the closest liked show (by: 'closest') or to their middle (by: 'middle').
// skip: ids to leave out. keep: a test on the show record. Several liked shows stay several places: the default does not average them.
export function near(pool, liked, { limit = 50, skip = [], keep = null, by = 'closest', genre = GENRE } = {}) {
  const rows = rowsOf(pool, liked), out = [];
  if (!rows.length) return out;
  const G = genre ? genreRows(pool) : null;
  const no = new Set([...rows, ...rowsOf(pool, skip)]);
  for (let i = 0; i < pool.shows.length; i++) {
    if (no.has(i) || (keep && !keep(pool.shows[i]))) continue;
    let best = -2, at = -1, sum = 0;
    for (const j of rows) { const d = (dot(pool, i, j) + (G ? genre * shared(G[j], G[i]) : 0)) / (1 + genre); sum += d; if (d > best) { best = d; at = j; } }
    out.push({ id: pool.shows[i].id, score: by === 'middle' ? sum / rows.length : best, closest_to: pool.shows[at].id });
  }
  return out.sort((a, b) => b.score - a.score).slice(0, limit);
}

// Same answer every time for the same set.
function seeded(n) { let x = n >>> 0 || 1; return () => { x = (Math.imul(x, 1664525) + 1013904223) >>> 0; return x / 4294967296; }; }

// How tight the liked set is, by the text vectors alone (what a map of them shows). together: average cosine between liked pairs. random: the same for random sets of that size
// (average and the middle 90%). tighter_than: share of the random sets that are looser. reach: how far a show may sit from its
// closest liked show and still be inside the region (the typical gap between a liked show and its closest liked show).
export function spread(pool, liked, { sets = 200 } = {}) {
  const rows = rowsOf(pool, liked), n = rows.length;
  if (n < 2) return { n, enough: false };
  const pairs = l => { let s = 0, c = 0; for (let a = 0; a < l.length; a++) for (let b = a + 1; b < l.length; b++) { s += dot(pool, l[a], l[b]); c++; } return s / c; };
  const together = pairs(rows), rnd = seeded(n * 7919);
  const m = Math.min(n, 40); // a random set larger than this gives the same average
  const random = Array.from({ length: sets }, () => {
    const l = new Set(); while (l.size < Math.min(m, pool.shows.length)) l.add(Math.floor(rnd() * pool.shows.length));
    return pairs([...l]);
  }).sort((a, b) => a - b);
  const gaps = rows.map(i => Math.max(...rows.filter(j => j !== i).map(j => dot(pool, i, j)))).sort((a, b) => a - b);
  return {
    n, enough: n >= 3, together,
    random: { mean: mean(random), low: random[Math.floor(sets * 0.05)], high: random[Math.floor(sets * 0.95)] },
    tighter_than: random.filter(x => x < together).length / sets,
    reach: gaps[Math.floor(gaps.length / 2)],
  };
}
