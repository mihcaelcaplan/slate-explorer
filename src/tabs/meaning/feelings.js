// Colour by feeling, one gradient at a time. Wonder and dread: how far the reading of a show's opening lies above or below most shows
// (data/tone). The other eight feelings and the lead feeling are judged for the 24 only; every other show is then small and grey.
import { h } from '../../core/dom.js';
import { ELEMENTS } from '../../core/evidence.js';
import { mainPeriod, currentYear } from '../../core/lines.js';
import { COLOR } from '../feeling/model.js';

export const CHOICES = [['', 'network'], ['lead', 'lead feeling'], ...ELEMENTS.map(e => [e, e])];
export const READ = ['wonder', 'dread'], NOT = '#b4b4b4', ENDS = ['#1757ac', '#c2410c'], END = 1.6;      // blue against orange stays apart for colour-blind readers
const STOPS = [ENDS[0], '#5a9ae6', '#d8d8d8', '#f09a62', ENDS[1]];
const mix = (a, b, t) => `#${[1, 3, 5].map(k => Math.round(parseInt(a.slice(k, k + 2), 16) * (1 - t) + parseInt(b.slice(k, k + 2), 16) * t).toString(16).padStart(2, '0')).join('')}`;
export const shade = x => { const t = Math.min(3.999, Math.max(0, (x / END + 1) * 2)), k = Math.floor(t); return mix(STOPS[k], STOPS[k + 1], t - k); };

export function dots(ctx, p, map, by) {
  const all = p.shows.map((_, i) => i), grey = { color: NOT, size: 1.5, alpha: .4 };
  if (READ.includes(by)) { const says = map.tone[by], x = map.feel[by]; return [{ ...grey, points: all.filter(i => !says[i]) }, { colors: i => shade(x[i] / 100), size: 2.9, alpha: .95, points: all.filter(i => says[i]) }]; }
  const now = i => { const s = p.shows[i].slug; return s && ctx.data.feelings[s] && ctx.data.shows[s] ? mainPeriod(ctx.data, s, currentYear(ctx.data, ctx.store.get())) : null; }, has = all.filter(now);
  return [{ ...grey, points: all.filter(i => !has.includes(i)) }, { colors: i => { const m = now(i); return by === 'lead' ? COLOR[m.lead] : mix('#dcdcdc', COLOR[by], (m.elements[by]?.score || 0) / 3); }, size: 7, alpha: 1, points: has }];
}

const dot = c => h('span', { 'aria-hidden': 'true', style: `display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:5px;vertical-align:-1px;background:${c}` });
const bar = (from, colors, to) => h('span', {}, from, h('span', { 'aria-hidden': 'true', style: `display:inline-block;width:110px;height:9px;border-radius:5px;margin:0 7px;background:linear-gradient(90deg,${colors.join(',')})` }), to);
export function legend(by) {
  if (READ.includes(by)) return [bar(`less ${by} than most`, STOPS, `more ${by}`), [dot(NOT), 'small: cannot say']];
  if (by === 'lead') return ['24 shows have this', ...ELEMENTS.map(e => [dot(COLOR[e]), e])];
  return ['24 shows have this', bar(`no ${by}`, ['#dcdcdc', COLOR[by]], `strong ${by}`)];
}
