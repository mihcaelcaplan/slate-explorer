// Ways to sort shows into classes, for colours and for boundaries: { name, classes: [{ name, color }], of(i) -> class or -1 }
import { EIGHT } from '../../lib3d/themes.js';
import { COLOR } from '../feeling/model.js';
import { READ, LOW } from './feelings.js';

const UK = ['bbc', 'itv', 'channel-4', 'sky'], STREAM = ['apple', 'netflix', 'amazon', 'hulu', 'disney-plus', 'paramount-plus', 'peacock'];
// A show has several genres; the first of these it has decides.
const GENRES = ['science fiction', 'fantasy', 'horror', 'crime', 'medical', 'soap', 'comedy', 'drama'];
export const EXTRA = [['where', 'kind of network'], ['genre', 'genre'], ['cluster', 'cluster']];

export function classesOf(by, { p, map, at, liked, slateOf }) {
  if (by === 'where') return { name: 'kind of network', classes: ['UK channels', 'US and Canadian channels', 'streamers'].map((name, k) => ({ name, color: EIGHT[k] })), of: i => { const n = p.shows[i].network; return UK.includes(n) ? 0 : STREAM.includes(n) ? 2 : n && !n.startsWith('_') ? 1 : -1; } };
  if (by === 'genre') { const bit = GENRES.map(g => map.families.indexOf(g)); return { name: 'genre', classes: GENRES.map((name, k) => (name === 'drama' ? { name: 'other drama', color: '#7a7a7a' } : { name, color: EIGHT[k] })), of: i => bit.findIndex(b => (map.family[i] >> b) & 1) }; }
  if (by === 'cluster') return { name: 'cluster', classes: at.clusters.names.big.map((name, k) => ({ name, color: EIGHT[k] })), of: i => at.clusters.big[i] };
  if (READ.includes(by)) return { name: by, classes: [{ name: `more ${by}`, color: COLOR[by] }, { name: 'less', color: LOW }], of: i => ({ 1: 0, '-1': 1 }[map.tone[by][i]] ?? -1) };
  if (by === 'liked') { const s = new Set(liked); return { name: 'liked', classes: [{ name: 'liked', color: '#b3204d' }, { name: 'not marked', color: '#7a7a7a' }], of: i => (s.has(i) ? 0 : 1) }; }
  if (!by) return { name: 'Apple and HBO', classes: [{ name: 'Apple', color: EIGHT[0] }, { name: 'HBO', color: EIGHT[1] }], of: i => (map.tier[i] === 2 ? -1 : slateOf(p.shows[i])?.name.startsWith('Apple') ? 0 : 1) };
  return null;
}
