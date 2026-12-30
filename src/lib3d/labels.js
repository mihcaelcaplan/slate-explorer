// Names on the map, as on map tiles: the most important ones in view that fit, more of them the closer one looks.
// tags: [{ i, text, font, dx, dy, w, strong }]: the names chosen and where each stands beside its dot, so that they can travel with the dots
// while the map moves, without choosing again, and be tapped.
const FONT = 'system-ui, sans-serif', widths = new Map();

export const free = (taken, b, W, H) => b[0] >= 0 && b[2] <= W && b[1] >= 0 && b[3] <= H && !taken.some(t => b[0] < t[2] && b[2] > t[0] && b[1] < t[3] && b[3] > t[1]);
export function write(g, text, x, y, color, halo, wide = 3.5) { g.lineJoin = 'round'; g.lineWidth = wide; g.strokeStyle = halo; g.strokeText(text, x, y); g.fillStyle = color; g.fillText(text, x, y); }
export function measure(g, font, text) { const k = font + text; let w = widths.get(k); if (w == null) { g.font = font; widths.set(k, w = g.measureText(text).width); if (widths.size > 20000) widths.clear(); } return w; }

// How many names a view of this size can carry, and how that grows with the zoom.
export const budget = (W, H, zoom) => Math.round(Math.min(90, Math.max(13, W * H / 17000) * (1 + 0.45 * Math.max(0, Math.log2(zoom)))));

// A name with its halo, drawn once and kept as a picture.
const kept = new Map();
export function stamp(g, t, x, y, ink, halo) {
  const dpr = devicePixelRatio, k = `${t.font}|${ink}|${halo}|${dpr}|${t.text}`; let im = kept.get(k);
  if (!im) {
    if (kept.size > 900) kept.clear(); im = document.createElement('canvas'); im.width = Math.ceil((t.w + 10) * dpr); im.height = Math.ceil(24 * dpr);
    const q = im.getContext('2d'); q.scale(dpr, dpr); q.font = t.font; q.textBaseline = 'middle'; write(q, t.text, 5, 12, ink, halo); kept.set(k, im);
  }
  g.drawImage(im, Math.round((x - 5) * dpr) / dpr, Math.round((y - 12) * dpr) / dpr, im.width / dpr, im.height / dpr);
}

// labels: { order: rows, most important first; name(i); bold: Set of rows always written; off(i): extra room beside the dot;
//   weight(i), if given: 0 to 1, how much this name matters now: heavier names are larger, bolder and come first; null: a quiet name }
// at: { X, Y, K, visible, dot }  before: rows named in the last frame, which keep their name if the choice is close
export function names(g, labels, at, { W, H, zoom, flat, taken, before }) {
  const most = budget(W, H, zoom), pool = [], tags = [];
  for (const i of labels.order) { if (at.visible(i)) pool.push(i); if (pool.length >= Math.max(250, most * 8)) break; }
  // Nearer shows win ties in 3D, and a name does not flicker away while the map turns.
  const rank = pool.map((i, n) => [labels.bold.has(i) ? -1e6 + n : n - (flat ? 0 : (at.K[i] - 1) * 30) - (before.has(i) ? 15 : 0), i]).sort((a, b) => a[0] - b[0]);
  const heavy = i => (labels.weight ? labels.weight(i) ?? -1 : null); if (labels.weight) { const q = new Map(rank.map(([, i]) => [i, heavy(i)])); rank.sort((a, b) => labels.bold.has(b[1]) - labels.bold.has(a[1]) || q.get(b[1]) - q.get(a[1]) || a[0] - b[0]); }
  for (const [, i] of rank) {
    const own = heavy(i);
    const strong = labels.bold.has(i); if (tags.length >= most && !strong) break;
    const top = tags.length < most / 4, font = own == null ? `${strong ? 700 : top ? 600 : 400} ${strong || top ? 13 : 12}px ${FONT}` : `${strong || own > .66 ? 700 : own > .33 ? 600 : 400} ${strong ? 14 : own < 0 ? 11 : 12 + Math.round(2 * own)}px ${FONT}`, text = labels.name(i), w = measure(g, font, text), x0 = at.X[i], y0 = at.Y[i], gap = at.dot(i) + 4 + labels.off(i);
    for (const [x, y] of [[x0 + gap, y0], [x0 - gap - w, y0], [x0 - w / 2, y0 - gap - 6], [x0 - w / 2, y0 + gap + 6]]) {
      const b = [x - 3, y - 8, x + w + 3, y + 8]; if (!free(taken, b, W, H)) continue;
      taken.push(b); tags.push({ i, text, font, w, dx: x - x0, dy: y - y0, strong, alpha: own == null || strong ? 1 : own < 0 ? .62 : .8 + .2 * own }); break;
    }
  }
  return tags;
}
