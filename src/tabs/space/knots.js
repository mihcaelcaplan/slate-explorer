// Who is inside a radius, and which small knots they form. Everything here is taken from the full vectors of one layer, never from the picture. Pure.
import { dot } from './maths.js';

// The shows of a layer within distance r of a point: [{ i, d }], nearest first. order and dist as in spaces.js near().
export function within(order, dist, r, most = 150) { const out = []; for (const i of order) { if (dist[i] > r || out.length >= most) break; out.push({ i, d: dist[i] }); } return out; }

// Ward's method on the straight distances between the shows, cut where the groups stand apart most clearly (silhouette). A show that lies no nearer to its own
// group than to another is left loose. -> { groups: [[i]], loose: [i], clear: mean silhouette 0 to 1 }
// These are slices, not islands: on 25 nearest shows the silhouette is about .12, the same as for a round cloud of the same spread cut the same way.
export function knots(vec, rows) {
  const n = rows.length; if (n < 6) return { groups: n > 1 ? [rows] : [], loose: n > 1 ? [] : [...rows], clear: 0 };
  const V = rows.map(vec), G = V.map(() => new Float64Array(n)); for (let a = 0; a < n; a++) for (let b = a + 1; b < n; b++) G[a][b] = G[b][a] = Math.sqrt(Math.max(0, 2 - 2 * dot(V[a], V[b])));
  const E = G.map(r => r.map(x => x * x)), size = new Float64Array(n).fill(1), live = rows.map((_, k) => k), of = rows.map((_, k) => k), least = Math.min(9, Math.max(2, Math.round(n / 9))), most = Math.max(least, Math.min(12, Math.floor(n / 3))); let best = null;
  while (live.length > least || !best) {
    let p = 0, q = 0, low = Infinity; for (let x = 0; x < live.length; x++) for (let y = x + 1; y < live.length; y++) if (E[live[x]][live[y]] < low) { low = E[live[x]][live[y]]; p = live[x]; q = live[y]; }
    for (const k of live) if (k !== p && k !== q) E[p][k] = E[k][p] = ((size[p] + size[k]) * E[p][k] + (size[q] + size[k]) * E[q][k] - size[k] * low) / (size[p] + size[q] + size[k]);
    size[p] += size[q]; live.splice(live.indexOf(q), 1); for (let k = 0; k < n; k++) if (of[k] === q) of[k] = p;
    if (live.length > most) continue;
    const s = rows.map((_, a) => { if (size[of[a]] < 2) return 0; const m = new Map(live.map(k => [k, 0])); for (let b = 0; b < n; b++) if (b !== a) m.set(of[b], m.get(of[b]) + G[a][b]); const own = m.get(of[a]) / (size[of[a]] - 1); let near = Infinity; for (const k of live) if (k !== of[a]) near = Math.min(near, m.get(k) / size[k]); return (near - own) / Math.max(near, own); }), clear = s.reduce((x, y) => x + y, 0) / n;
    if (!best || clear > best.clear) best = { clear, s, of: [...of], live: [...live] };
  }
  const groups = [], loose = []; for (const k of best.live) { const g = rows.filter((_, a) => best.of[a] === k && best.s[a] > 0); if (g.length > 1) groups.push(g); else loose.push(...g); } rows.forEach((i, a) => { if (best.s[a] <= 0 && !loose.includes(i)) loose.push(i); });
  return { groups: groups.sort((a, b) => b.length - a.length), loose, clear: best.clear };
}

// What a knot shares: up to two words or genres that at least two in five of its shows have, and that are rarer both among the other shows in the radius and overall.
// terms(i) -> list of terms; share(term) -> how common it is overall
export function common(group, rest, terms, share, most = 2) {
  const tally = l => { const c = new Map(); for (const i of l) for (const t of new Set(terms(i))) c.set(t, (c.get(t) || 0) + 1); return c; }, own = tally(group), other = tally(rest), out = [];
  const got = [...own].filter(([, c]) => c >= 2 && c / group.length >= .4).map(([t, c]) => { const a = c / group.length, b = Math.max(.02, share(t), rest.length ? (other.get(t) || 0) / rest.length : 0); return [t, a * Math.log(a / b), a]; }).filter(x => x[1] > .12).sort((a, b) => b[1] - a[1]);
  for (const [t] of got) { if (out.length < most && !out.some(o => o.includes(t.slice(0, 5)) || t.includes(o.slice(0, 5)))) out.push(t); } return out;
}
