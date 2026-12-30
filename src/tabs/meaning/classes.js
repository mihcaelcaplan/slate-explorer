// Ways to sort shows into classes, for colours and for boundaries: { name, classes: [{ name, color }], of(i) -> class or -1 }
import { EIGHT } from '../../lib3d/themes.js';
import { ENDS, READ } from './feelings.js';

const UK = ['bbc', 'itv', 'channel-4', 'sky'], STREAM = ['apple', 'netflix', 'amazon', 'hulu', 'disney-plus', 'paramount-plus', 'peacock'];
// A show has several genres; the first of these it has decides.
const GENRES = ['science fiction', 'fantasy', 'horror', 'crime', 'medical', 'soap', 'comedy', 'drama'];
export const EXTRA = [['where', 'kind of network'], ['genre', 'genre'], ['cluster', 'group']];
const GROUPS = ['Network', 'Scores', 'Audience size', 'Story', 'Axes', 'Feeling', 'Origin', 'Run', 'Cast', 'Myth', 'My groups'], GREY = '#7a7a7a', VAGUE = /^(other|not stated|elsewhere|another|on no list|ended)/;
// The menu: [[heading, [[value, text], …]], …]. more: public/data/map-layers.json, whose entries are called x:<key>.
export const menu = (feelings, more) => GROUPS.map(g => [g, [...(g === 'Network' ? [['net', 'network'], EXTRA[0]] : g === 'Story' ? EXTRA.slice(1) : g === 'Feeling' ? feelings.filter(c => c[0]) : []),
  ...Object.entries(more || {}).filter(([, x]) => x.group === g).map(([k, x]) => [`x:${k}`, x.name])]]).filter(g => g[1].length);
export const layerOf = (by, more) => (by.startsWith('x:') ? more?.[by.slice(2)] : null);
const colours = (names, given) => { let k = 0; return names.map((name, n) => (given ? { name, color: given[n] } : { name, color: VAGUE.test(name) ? GREY : EIGHT[k++ % 8] })); };

// A scale, coloured by rank: as many shows are lighter as darker, so a few extreme values do not wash out the rest.
const RAMP = [[190, 213, 242], [11, 55, 125]], ranks = new WeakMap();
export function ramp(x) {
  if (!ranks.has(x)) { const s = x.values.filter(v => v != null).sort((a, b) => a - b), at = new Map(); s.forEach((v, i) => { const q = at.get(v) || [i, i]; q[1] = i; at.set(v, q); }); ranks.set(x, { s, t: x.values.map(v => (v == null ? null : (at.get(v)[0] + at.get(v)[1]) / 2 / Math.max(1, s.length - 1))) }); }
  const { s, t } = ranks.get(x); return { t, color: q => `#${RAMP[0].map((a, k) => Math.round(a + (RAMP[1][k] - a) * q).toString(16).padStart(2, '0')).join('')}`, at: q => s[Math.round(q * (s.length - 1))] };
}

export function classesOf(by, { p, map, at, liked, slateOf, more }) {
  const x = layerOf(by, more);
  if (x?.kind === 'scale') { const { t, at: v } = ramp(x); return { name: x.name, classes: [{ name: `${x.ends[1]} (over ${v(.5)})`, color: ramp(x).color(1) }, { name: x.ends[0], color: ramp(x).color(.2) }], of: i => (t[i] == null ? -1 : x.values[i] > v(.5) ? 0 : 1) }; }
  if (x) return { name: x.name, classes: colours(x.families || x.classes, x.colors), of: x.family ? i => (x.values[i] < 0 ? -1 : x.family[x.values[i]]) : i => x.values[i], each: x.family && x.classes, exact: x.family && (i => x.values[i]) };
  if (by === 'where') return { name: 'kind of network', classes: ['UK channels', 'US and Canadian channels', 'streamers'].map((name, k) => ({ name, color: EIGHT[k] })), of: i => { const n = p.shows[i].network; return UK.includes(n) ? 0 : STREAM.includes(n) ? 2 : n && !n.startsWith('_') ? 1 : -1; } };
  if (by === 'genre') { const bit = GENRES.map(g => map.families.indexOf(g)); return { name: 'genre', classes: GENRES.map((name, k) => (name === 'drama' ? { name: 'other drama', color: '#7a7a7a' } : { name, color: EIGHT[k] })), of: i => bit.findIndex(b => (map.family[i] >> b) & 1) }; }
  if (by === 'cluster') return { name: 'cluster', classes: at.clusters.names.big.map((name, k) => ({ name, color: EIGHT[k] })), of: i => at.clusters.big[i] };
  if (READ.includes(by)) return { name: by, classes: [{ name: `more ${by}`, color: ENDS[1] }, { name: `less ${by}`, color: ENDS[0] }], of: i => ({ 1: 0, '-1': 1 }[map.tone[by][i]] ?? -1) };
  if (by === 'liked') { const s = new Set(liked); return { name: 'liked', classes: [{ name: 'liked', color: '#b3204d' }, { name: 'not marked', color: '#7a7a7a' }], of: i => (s.has(i) ? 0 : 1) }; }
  if (!by) return { name: 'Apple and HBO', classes: [{ name: 'Apple', color: EIGHT[0] }, { name: 'HBO', color: EIGHT[1] }], of: i => (map.tier[i] === 2 ? -1 : slateOf(p.shows[i])?.name.startsWith('Apple') ? 0 : 1) };
  return null;
}
