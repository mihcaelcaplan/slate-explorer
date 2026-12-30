// Feelings on the map. The 24 have ten judged scores and are drawn as the feeling lane's flowers; other shows have at most a reading
// of wonder and dread from their opening, and stay grey for everything else.
import { h } from '../../core/dom.js';
import { ELEMENTS } from '../../core/evidence.js';
import { mainPeriod, currentYear } from '../../core/lines.js';
import { glyph } from '../feeling/glyph.js';
import { COLOR, vec } from '../feeling/model.js';

export const CHOICES = [['', 'network'], ['lead', 'lead feeling'], ...ELEMENTS.map(e => [e, e])];
export const READ = ['wonder', 'dread'], NOT = '#b9b9b9', LOW = '#8fb4d9';

// Dots for everything that is not a flower: [{ color, size, alpha, points }]
export function dots(map, by, flowers) {
  const rest = map.tier.flatMap((t, i) => (flowers.has(i) ? [] : [i])), r = map.tone[by];
  if (!r) return [{ color: NOT, size: 1.7, alpha: .5, points: rest }];
  const says = v => rest.filter(i => r[i] === v);
  return [{ color: NOT, size: 1.7, alpha: .5, points: rest.filter(i => !r[i]) }, { color: LOW, size: 2.4, alpha: .9, points: says(-1) }, { color: COLOR[by], size: 3.2, alpha: 1, points: says(1) }];
}

const dot = c => h('span', { 'aria-hidden': 'true', style: `display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:5px;vertical-align:-1px;background:${c}` });
export function legend(by) {
  if (READ.includes(by)) return ['flowers: the 24, judged on all ten', [dot(COLOR[by]), `more ${by} than most`], [dot(LOW), 'less than most'], [dot(NOT), 'cannot say, or not read']];
  return [by === 'lead' ? 'flowers: the 24; the ring is the lead feeling' : `flowers: the 24; the fuller the ring, the more ${by}`, [dot(NOT), `other shows: nobody has scored ${by === 'lead' ? 'their feelings' : by}`]];
}

// Flowers as pictures laid over the canvas; the canvas underneath takes the taps.
export function createFlowers(box, ctx) {
  const layer = h('div', { style: 'position:absolute;inset:0;pointer-events:none;overflow:hidden' }); box.append(layer);
  let put = [];
  return {
    // list: [[row, show id]]
    draw(list, by) {
      const size = innerWidth < 760 ? 32 : 44;
      put = list.map(([i, id]) => {
        const p = mainPeriod(ctx.data, id, currentYear(ctx.data, ctx.store.get())), scores = vec(p), n = ELEMENTS.indexOf(by), g = glyph(scores, { size, lead: p.lead, counter: p.counter, rings: false });
        if (n >= 0) for (const x of g.querySelectorAll('.petal')) if (x.getAttribute('fill') !== COLOR[by]) x.setAttribute('opacity', .18);
        const ring = n < 0 ? `2px solid ${COLOR[p.lead]}` : `${1 + (scores[n] || 0)}px solid ${scores[n] ? COLOR[by] : '#ccc'}`;
        return [i, h('div', { style: `position:absolute;left:0;top:0;width:${size + 6}px;height:${size + 6}px;margin:${-size / 2 - 3}px;border-radius:50%;background:#fff;border:${ring};display:grid;place-items:center` }, g)];
      });
      layer.replaceChildren(...put.map(x => x[1]));
    },
    // smaller on the whole map, full size once zoomed in
    move(zoom, where) { const k = Math.min(1, .5 + .16 * zoom); for (const [i, el] of put) { const [x, y] = where(i); el.style.transform = `translate(${x}px, ${y}px) scale(${k})`; } },
  };
}
