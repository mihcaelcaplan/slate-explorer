// A number as the size of a dot. The AREA of the dot follows the number, so twice as much looks twice as much.
// x: a scale of public/data/map-layers.json: { values: [number or null, one per show], transform }. transform: 'log' (counts with a long tail), 'rank', or none:
// even steps. The scale runs from the 5th to the 95th percentile; what lies beyond has the smallest or the largest size, so that a few extremes do not flatten the rest.
import { ramp } from './classes.js';

export const LEAST = 1.6, MOST = 7.2, UNKNOWN = 2;      // radii in px; the largest is 4.5 times the smallest
const STEPS = 16, made = new WeakMap();
// -> { t: [0 to 1, or null], radius(i): px, or null where the value is not known; samples: [{ value, radius, end }] three, small to large; have, none: numbers of shows }
export function sizes(x) {
  if (made.has(x)) return made.get(x);
  const s = x.values.filter(v => v != null).sort((a, b) => a - b), at = q => s[Math.round(q * (s.length - 1))], f = x.transform === 'log' ? v => Math.log(Math.max(v, s.find(q => q > 0) ?? 1)) : v => v;
  const lo = f(at(.05)), hi = f(at(.95)), even = v => (hi > lo ? Math.max(0, Math.min(1, (f(v) - lo) / (hi - lo))) : .5), px = t => Math.sqrt(LEAST ** 2 + Math.round(t * STEPS) / STEPS * (MOST ** 2 - LEAST ** 2));
  const t = x.transform === 'rank' ? ramp(x).t : x.values.map(v => (v == null ? null : even(v))), of = v => t[x.values.indexOf(v)];
  const three = !s.length ? [] : [...new Set([at(.05), at(.5), at(.95)])].map((value, n, l) => ({ value, radius: px(of(value)), end: l.length < 3 ? '' : n === 0 ? 'least' : n === 2 ? 'most' : '' }));
  const out = { t, radius: i => (t[i] == null ? null : px(t[i])), samples: three, have: s.length, none: x.values.length - s.length }; made.set(x, out); return out;
}
// 1234567 -> 1.2M; a number as it stands in a key
export const brief = v => (Math.abs(v) >= 1e6 ? `${+(v / 1e6).toPrecision(2)}M` : Math.abs(v) >= 1e4 ? `${Math.round(v / 1e3)}k` : String(+(+v).toFixed(2)));
// Many dots in a small picture are all drawn smaller, by the same factor, so that they do not cover each other. room: the area of the picture in px; n: dots shown
export const crowding = (room, n) => Math.max(.62, Math.min(1, .8 * Math.sqrt(room / (190 * Math.max(1, n)))));
// The scene groups of lib3d/stars.js cut by size: the largest lie undermost, so that they hide none; shows without a value are small and hollow, below all others. k: from crowding()
export function sized(groups, z, k = 1) {
  const cut = groups.flatMap(q => { const by = new Map(); for (const i of q.points) { const r = z.radius(i) ?? 0; if (!by.has(r)) by.set(r, []); by.get(r).push(i); } return [...by].map(([r, points]) => ({ ...q, points, size: r ? r * k : Math.max(1.5, UNKNOWN * k), alpha: r ? Math.max(.55, q.alpha) : .8, hollow: !r, fixed: true })); });
  return cut.sort((a, b) => b.hollow - a.hollow || b.size - a.size);
}
