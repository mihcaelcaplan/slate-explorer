// The map of feeling: shows placed by their ten scores, each drawn as its flower.
import { h, s, tag, redraw } from '../../core/dom.js';
import { showsIn, slatePicker } from '../../core/slates.js';
import { currentYear } from '../../core/lines.js';
import { glyphAt, key } from './glyph.js';
import { COLOR, items, pca, seasonLabel, dist } from './model.js';
import { jump, pinned, toggle } from './compare.js';

const cut = (t, n) => (t.length > n ? `${t.slice(0, n - 1).trimEnd()}…` : t);

// Puts each box { tx, ty, hw, up, down } at the free place nearest its true spot. Which box goes first matters,
// so the order is improved step by step (fixed sequence, same picture every time) to move boxes as little as possible.
function settle(list, W, top, bottom) {
  const clash = (p, x, y, done) => done.some(q => Math.abs(q.x - x) < p.hw + q.hw && y - p.up < q.y + q.down && y + p.down > q.y - q.up);
  const spots = [[0, 0]];
  for (let r = 4; r <= 220; r += 4) for (let i = 0, n = Math.max(8, Math.round(r / 1.5)); i < n; i++) spots.push([r * Math.cos(i / n * 2 * Math.PI), r * Math.sin(i / n * 2 * Math.PI)]);
  let seed = 7;
  const rnd = n => Math.floor((seed = (seed * 16807) % 2147483647) / 2147483647 * n);
  function lay(order, limit) {
    const done = [];
    let cost = 0;
    for (const p of order) {
      const cx = Math.min(W - p.hw, Math.max(p.hw, p.tx)), cy = Math.min(bottom - p.down, Math.max(top + p.up, p.ty));
      const sp = spots.find(([dx, dy]) => cx + dx >= p.hw && cx + dx <= W - p.hw && cy + dy >= top + p.up && cy + dy <= bottom - p.down && !clash(p, cx + dx, cy + dy, done));
      const x = cx + (sp?.[0] ?? 0), y = cy + (sp?.[1] ?? 0);
      done.push({ p, x, y, hw: p.hw, up: p.up, down: p.down });
      cost += (sp ? 0 : 1e6) + (x - p.tx) ** 2 + (y - p.ty) ** 2;
      if (cost >= limit) return null;
    }
    return { order, done, cost };
  }
  let best = lay([...list].sort((a, b) => a.ty - b.ty), Infinity);
  for (let t = 0; t < 700; t++) {                       // move one box to another turn; keep it if that helps
    const order = [...best.order], [p] = order.splice(rnd(order.length), 1);
    order.splice(rnd(order.length + 1), 0, p);
    best = lay(order, best.cost) || best;
  }
  for (const q of best.done) { q.p.x = q.x; q.p.y = q.y; }
}

export function mount(el, ctx) {
  const { data, store, tooltip } = ctx;
  const stage = h('div', { class: 'feel-map' }), below = h('div');
  const head = h('div');
  el.append(head, stage, below);
  let width = 0, laid = {};

  function draw() {
    const st = store.get(), all = items(data, currentYear(data, st)), m = pca(all);
    const inSlate = new Set(showsIn(data, st.filters.slate));
    const W = Math.max(300, stage.clientWidth || 360), phone = W < 560;
    const size = phone ? 36 : 56, font = phone ? 10.5 : 12, pad = size / 2 + 14;
    const H = phone ? Math.round(W * 1.6) : Math.round(Math.min(W * 0.68, 680));
    const pts = all.map(it => ({ ...it, q: m.place(it.v) }));
    // On a narrow screen the long axis runs down the page.
    const turn = phone, ax = turn ? 1 : 0, ay = turn ? 0 : 1;
    const ext = k => { const v = pts.map(p => p.q[k]); return [Math.min(...v), Math.max(...v)]; };
    const [x0, x1] = ext(ax), [y0, y1] = ext(ay);
    // Nearly one scale for both axes: the roomier one may stretch by up to 1.35, to give the flowers air.
    const fx = (W - pad * 2) / (x1 - x0), fy = (H - pad * 2 - 14) / (y1 - y0), kx = Math.min(fx, fy * 1.35), ky = Math.min(fy, fx * 1.35);
    const ox = (W - kx * (x1 - x0)) / 2, oy = (H - 14 - ky * (y1 - y0)) / 2;
    for (const p of pts) { p.tx = ox + (p.q[ax] - x0) * kx; p.ty = oy + (y1 - p.q[ay]) * ky; p.x = p.tx; p.y = p.ty; }
    // A flower and its name are one box. Each takes the free place nearest its true spot;
    // a hairline leads back to the true spot, so the drawing never hides that it moved something.
    const mains = pts.filter(p => p.main), top = 20, bottom = H - 42;
    for (const p of mains) {
      const n = data.feelings[p.id].periods.length > 1 ? ` ${seasonLabel(p.p)}` : '';
      p.label = cut(data.shows[p.id].title.replace(/^(The|A) /, ''), phone ? 12 : 20) + n;
      p.hw = Math.max(size, p.label.length * font * 0.54) / 2 + 2; p.up = size / 2 + 1; p.down = size / 2 + font + 4;
    }
    const memo = `${W}/${currentYear(data, st)}`;          // a tap must not wait for the layout again
    if (laid.key !== memo) { const t0 = performance.now(); settle(mains, W, top, bottom); laid = { ms: performance.now() - t0, key: memo, at: Object.fromEntries(mains.map(p => [p.id, [p.x, p.y]])) }; }
    else for (const p of mains) [p.x, p.y] = laid.at[p.id];
    const sel = st.sel, cur = sel.at(-1);
    const svg = s('svg', { viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: 'group', 'aria-label': 'Map of shows by feeling. The grid view lists the same shows.' });
    const [px, py] = [m.pulls[ax], m.pulls[ay]];
    const lab = (x, y, anchor, text) => s('text', { x, y, 'text-anchor': anchor, 'font-size': 12, fill: '#666' }, text);
    svg.append(
      s('line', { x1: 4, y1: H - 20, x2: W - 4, y2: H - 20, stroke: '#e7e7e7' }),
      lab(4, H - 6, 'start', `← ${px.minus.join(', ') || 'less'}`), lab(W - 4, H - 6, 'end', `${px.plus.join(', ') || 'more'} →`),
      lab(4, 13, 'start', `↑ ${py.plus.join(', ') || 'more'}`), lab(4, H - 26, 'start', `↓ ${py.minus.join(', ') || 'less'}`));
    // Paths between the periods of one show, oldest first.
    const byShow = Map.groupBy(pts, p => p.id), late = [];      // late: drawn on top of the flowers
    for (const [id, list] of byShow) {
      if (list.length < 2) continue;
      const on = sel.includes(id), at = p => (p.main ? [p.x, p.y] : [p.tx, p.ty]);
      svg.append(s('polyline', { points: list.map(p => at(p).map(v => v.toFixed(1)).join(',')).join(' '), fill: 'none', stroke: on ? '#191919' : '#9a9a9a', 'stroke-width': on ? 2 : 1.2, 'stroke-dasharray': on ? null : '3 3' }));
      for (const p of list) if (!p.main) {
        svg.append(s('circle', { cx: p.tx, cy: p.ty, r: on ? 5 : 3.5, fill: '#fff', stroke: on ? '#191919' : '#9a9a9a', 'stroke-width': 1.5 }));
        if (on) late.push(s('circle', { cx: p.tx, cy: p.ty, r: 5, fill: '#fff', stroke: '#191919', 'stroke-width': 2 }),
          s('text', { x: p.tx, y: p.ty - 9, 'text-anchor': 'middle', 'font-size': 11, 'font-weight': 700, fill: '#191919', stroke: '#fff', 'stroke-width': 3, 'paint-order': 'stroke' }, seasonLabel(p.p)));
      }
    }
    for (const p of mains) if (Math.hypot(p.x - p.tx, p.y - p.ty) > size / 2) svg.append(
      s('line', { x1: p.tx, y1: p.ty, x2: p.x, y2: p.y, stroke: '#c2c2c2' }), s('circle', { cx: p.tx, cy: p.ty, r: 1.8, fill: '#8a8a8a' }));
    const order = [...mains].sort((a, b) => sel.includes(a.id) - sel.includes(b.id));
    for (const p of order) {
      const on = sel.includes(p.id), dim = st.filters.slate && !inSlate.has(p.id);
      const t = data.shows[p.id].title, sl = seasonLabel(p.p);
      const g = s('g', { class: `feel-dot${on ? ' on' : ''}`, opacity: dim ? 0.25 : 1, 'data-show': p.id, 'data-k': `map/${p.id}`, 'aria-label': `${t}${sl ? `, ${sl}` : ''}: leads with ${p.p.lead}, countered by ${p.p.counter}`, 'aria-pressed': String(on) },
        s('rect', { x: p.x - p.hw, y: p.y - p.up, width: p.hw * 2, height: p.up + p.down, fill: 'transparent' }),   // the name is part of the target
        s('circle', { cx: p.x, cy: p.y, r: size / 2 + 1, fill: '#fff', stroke: on ? '#191919' : COLOR[p.p.lead], 'stroke-width': on ? 3 : 1.6 }),
        glyphAt(p.v, p.x, p.y, size, { lead: p.p.lead, counter: p.p.counter }),
        s('text', { x: p.x, y: p.y + size / 2 + 11, 'text-anchor': 'middle', 'font-size': font, 'font-weight': on ? 700 : 400, fill: '#191919', stroke: '#fff', 'stroke-width': 3, 'paint-order': 'stroke' }, p.label));
      svg.append(tooltip.bind(g, 'show', p.id, () => toggle(ctx, p.id)));
    }
    svg.append(...late.map(n => { n.setAttribute('pointer-events', 'none'); return n; }));
    const share = Math.round((m.axes[0].share + m.axes[1].share) * 100);
    redraw(head, h('div', { class: 'controls' }, slatePicker(ctx), jump(ctx)));
    redraw(stage, svg);
    if (import.meta.env?.DEV) window.__feelMs = laid.ms; window.__feel = mains.map(p => ({ id: p.id, moved: Math.round(Math.hypot(p.x - p.tx, p.y - p.ty)) }));
    const others = id => { const me = pts.find(p => p.id === id && p.main); if (!me) return [];
      return mains.filter(p => p.id !== id).map(p => [p.id, dist(p.v, me.v)]).sort((a, b) => a[1] - b[1]); };
    const btn = id => tooltip.bind(h('button', { type: 'button', class: 'chip', 'data-k': `near/${id}` }, data.shows[id].title), 'show', id, () => toggle(ctx, id));
    redraw(below,
      h('p', { class: 'muted' }, 'Each flower is a show. Petal length is the score, 0 to 3; ring colour and black dot are the lead feeling. Shows drawn close feel alike.'),
      key(h),
      h('details', { class: 'muted' }, h('summary', {}, 'How to read the map'), h('p', {}, 'The ten petals always sit in the same place. Dashed outline and small ring: the counter. A dashed line joins the seasons of one show where the mix changed; the flower is the period on air in the chosen year, the small circle an earlier or later one. Crowded flowers are moved apart, and a thin line leads back to the true spot.'),
      h('p', {}, `Left to right and top to bottom are the two directions in which these ${m.n} profiles differ most; together they hold ${share}% of the differences, so the full flower says more than the place. `,
        tag({ tag: 'calculated', method: `Principal components of the ten scores, each show counting once. First axis ${Math.round(m.axes[0].share * 100)}%, second ${Math.round(m.axes[1].share * 100)}% of the variance. One direction may be drawn up to 1.35 times wider than the other to fit the screen. The scores themselves are judged.` }))),
      cur && data.feelings[cur] ? (() => { const o = others(cur); return h('p', {}, 'Closest in feeling to ', h('strong', {}, data.shows[cur].title), ' on all ten scores: ', o.slice(0, 3).map(x => btn(x[0])), ' Furthest: ', o.slice(-2).reverse().map(x => btn(x[0])), ' ',
        tag({ tag: 'calculated', method: 'Straight-line distance between the ten scores of the periods shown, not the distance on the picture.' })); })() : null,
      pinned(ctx));
  }

  draw();
  const ro = new ResizeObserver(() => { if (Math.abs(stage.clientWidth - width) > 8) { width = stage.clientWidth; draw(); } });
  width = stage.clientWidth; ro.observe(stage);
  const stop = store.subscribe((_, changed) => { if (changed.some(k => ['sel', 'filters', 'year'].includes(k))) draw(); });
  return () => { stop(); ro.disconnect(); };
}
