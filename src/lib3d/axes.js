// The three axes of a picture, with a fixed colour each and a small sign for each end. Lines and text only.
// axes for stars.js: [{ low: word, high: word }] in the order across, up, depth; a word may be null (no clear contrast).
import { h } from '../core/dom.js';
import { free, measure, stamp } from './labels.js';

export const AXIS = ['#c2410c', '#1d4ed8', '#0f766e'];      // checked for colour-blind readers; dark enough for text
// Ring and struck ring, wedge down and wedge up, line and cross; drawn in a box of 12 around the middle.
export const SIGNS = [['M-4 0a4 4 0 1 0 8 0a4 4 0 1 0-8 0', 'M-4 0a4 4 0 1 0 8 0a4 4 0 1 0-8 0M0-6V6'], ['M-4.5-3L0 4L4.5-3', 'M-4.5 3L0-4L4.5 3'], ['M-5 0H5', 'M-5 0H5M0-5V5']];
export const sign = (k, high) => { const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), p = document.createElementNS('http://www.w3.org/2000/svg', 'path'); for (const [a, b] of [['viewBox', '-7 -7 14 14'], ['width', 14], ['height', 14], ['aria-hidden', 'true'], ['style', 'vertical-align:-2px;margin-right:3px']]) s.setAttribute(a, b); for (const [a, b] of [['d', SIGNS[k][+high]], ['fill', 'none'], ['stroke', AXIS[k]], ['stroke-width', 1.8]]) p.setAttribute(a, b); s.append(p); return s; };
const paths = SIGNS.map(q => q.map(d => new Path2D(d)));
function mark(g, k, high, x, y, color, halo) { g.save(); g.translate(x, y); g.lineCap = 'round'; g.strokeStyle = halo; g.lineWidth = 4.5; g.stroke(paths[k][+high]); g.strokeStyle = color; g.lineWidth = 1.8; g.stroke(paths[k][+high]); g.restore(); }

const FONT = '700 13px system-ui, sans-serif', OUT = 1.16, unit = (k, t) => [0, 1, 2].map(n => (n === k ? t : 0));
// Faint lines through the middle of the map, each end with its sign and word, kept inside the frame. Returns where the words stand, for tapping.
export function poles(g, axes, { project, W, H, tone, halo, taken, dim = 1 }) {
  const out = [];
  axes.forEach((a, k) => {
    const c = tone(AXIS[k]), from = project(...unit(k, -OUT)), to = project(...unit(k, OUT)); g.globalAlpha = .4 * dim; g.strokeStyle = c; g.lineWidth = 1; g.beginPath(); g.moveTo(from[0], from[1]); g.lineTo(to[0], to[1]); g.stroke(); g.globalAlpha = dim;
    if (!a.low || !a.high || Math.hypot(to[0] - from[0], to[1] - from[1]) < 90) return;      // seen end on, the words would only cover the middle
    [a.low, a.high].forEach((word, high) => {
      const w = measure(g, FONT, word) + 17;
      for (let t = OUT; t > .3; t -= .04) {
        const [x0, y0] = project(...unit(k, high ? t : -t)); if (x0 < 0 || y0 < 0 || x0 > W || y0 > H) continue;
        const x = Math.max(6, Math.min(W - w - 6, x0 - w / 2)), y = Math.max(12, Math.min(H - 12, y0)), b = [x - 3, y - 10, x + w + 3, y + 10]; if (!free(taken, b, W, H)) continue;
        taken.push(b); out.push({ pole: [k, high], text: word, box: b }); mark(g, k, high, x + 7, y, c, halo); stamp(g, { text: word, font: FONT, w: w - 17 }, x + 17, y, c, halo); break;
      }
    });
  });
  g.globalAlpha = 1; return out;
}
// The same three lines small in the corner, turning with the view.
export function triad(g, axes, { turn, W, H, tone, halo, taken, dim = 1 }) {
  const R = 27, x = W - R - 13, y = H - R - 13; taken.push([x - R - 12, y - R - 12, W, H]);
  axes.map((a, k) => ({ a, k, d: turn(...unit(k, 1)) })).sort((p, q) => Math.abs(q.d[2]) - Math.abs(p.d[2])).forEach(({ a, k, d }) => {
    const c = tone(AXIS[k]); g.strokeStyle = c; g.lineWidth = 1.6; g.globalAlpha = dim * (a.low ? 1 : .35); g.beginPath(); g.moveTo(x - d[0] * R, y - d[1] * R); g.lineTo(x + d[0] * R, y + d[1] * R); g.stroke();
    if (a.low) [-1, 1].forEach((s, n) => mark(g, k, n, x + s * d[0] * R, y + s * d[1] * R, c, halo)); g.globalAlpha = 1;
  });
}

// Where a show sits on each axis, in words: within half a standard deviation of the average show is the middle.
// The words name the far ends, so they say which way a show lies, not what it is.
export const sits = (z, a) => (!a.low ? null : Math.abs(z) < .5 ? `midway ${a.low}–${a.high}` : `${Math.abs(z) < 1.25 ? '' : 'far '}towards ${z < 0 ? a.low : a.high}`);
export const word = (k, high, text) => h('span', { style: `color:${AXIS[k]};font-weight:600;white-space:nowrap` }, sign(k, high), text);
