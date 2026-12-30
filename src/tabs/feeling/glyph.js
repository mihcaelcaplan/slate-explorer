// The feeling flower: ten petals in a fixed order, clockwise from the top. Petal length is the score, 0 to 3.
// Light feelings sit on the right, heavy ones on the left, so the outline alone says what kind of show it is.
// The lead petal has a heavy outline and a filled dot at its tip; the counter a dashed outline and a ring.
import { s } from '../../core/dom.js';
import { ELEMENTS } from '../../core/evidence.js';
import { COLOR, CODE } from './model.js';

const STEP = (Math.PI * 2) / ELEMENTS.length;
export const angle = i => -Math.PI / 2 + i * STEP;
const pt = (r, a) => `${(r * Math.cos(a)).toFixed(2)},${(r * Math.sin(a)).toFixed(2)}`;

function petal(i, r0, r1, pad = 0.03) {
  const a = angle(i) - STEP / 2 + pad, b = angle(i) + STEP / 2 - pad;
  return `M${pt(r0, a)} L${pt(r1, a)} A${r1},${r1} 0 0 1 ${pt(r1, b)} L${pt(r0, b)} A${r0},${r0} 0 0 0 ${pt(r0, a)}Z`;
}

// scores: ten numbers (may be fractions for an average, null for "not scored"). size in px.
export function glyph(scores, { size = 44, lead, counter, labels = false, rings = size >= 60, title } = {}) {
  const R = 50, r0 = 7, len = v => r0 + (R - r0) * (v / 3), box = labels ? 66 : 54;
  const g = s('g', {});
  if (rings) for (const k of [1, 2, 3]) g.append(s('circle', { r: len(k), fill: 'none', stroke: '#e3e3e3', 'stroke-width': 0.8 }));
  g.append(s('circle', { r: r0 - 1.5, fill: '#fff', stroke: '#c2c2c2', 'stroke-width': 1 }));
  ELEMENTS.forEach((e, i) => {
    const v = scores[i];
    if (v == null) { g.append(s('path', { d: `M${pt(r0, angle(i))} L${pt(r0 + 8, angle(i))}`, stroke: '#aaa', 'stroke-width': 1.5, 'stroke-dasharray': '2 2' })); return; }
    if (v <= 0) { g.append(s('circle', { cx: (r0 + 3) * Math.cos(angle(i)), cy: (r0 + 3) * Math.sin(angle(i)), r: 1.6, fill: '#b5b5b5' })); return; }
    const is = e === lead ? 'lead' : e === counter ? 'counter' : '';
    g.append(s('path', { d: petal(i, r0, len(v)), fill: COLOR[e], stroke: is ? '#191919' : '#fff', 'stroke-width': is === 'lead' ? 3 : is ? 2.2 : 1,
      'stroke-dasharray': is === 'counter' ? '4 2.5' : null, 'stroke-linejoin': 'round', class: `petal ${is}` }));
  });
  // Marks last, so nothing covers them.
  ELEMENTS.forEach((e, i) => {
    const v = scores[i]; if (v == null || (e !== lead && e !== counter)) return;
    const r = Math.max(len(v) - 7, r0 + 4), a = angle(i);
    g.append(s('circle', { cx: r * Math.cos(a), cy: r * Math.sin(a), r: 3.6, fill: e === lead ? '#191919' : '#fff', stroke: '#191919', 'stroke-width': 1.6 }));
  });
  if (labels) ELEMENTS.forEach((e, i) => {
    const a = angle(i);
    g.append(s('text', { x: 58 * Math.cos(a), y: 58 * Math.sin(a) + 3, 'text-anchor': 'middle', 'font-size': 8.5, fill: '#191919' }, CODE[e]));
  });
  return s('svg', { viewBox: `${-box} ${-box} ${box * 2} ${box * 2}`, width: size, height: size, class: 'glyph', role: 'img', 'aria-label': title || 'feeling profile' }, title ? s('title', {}, title) : null, g);
}

// The same petals as a nested <g>, for use inside a larger SVG (the map).
export function glyphAt(scores, x, y, size, opts) {
  const svg = glyph(scores, { ...opts, size });
  svg.setAttribute('x', x - size / 2); svg.setAttribute('y', y - size / 2);
  return svg;
}

// The key: what each petal is, in the order they are drawn.
export function key(h) {
  return h('div', { class: 'feel-key' }, ELEMENTS.map(e => h('span', {}, h('i', { style: `background:${COLOR[e]}` }), h('b', {}, CODE[e]), ` ${e}`)));
}
