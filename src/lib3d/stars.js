// Thousands of points on one canvas. Drag turns (3D) or moves (flat), pinch or wheel zooms, tap picks. Nothing per point in the page.
//   const sky = createStars(el, { label, onpick(i), onhover(i | null, event) })
//   sky.draw({ flat, pos: Int16 values, radius, shown: Uint8 per point, groups: [{ color, size, alpha, points: [i] }],
//              marks: [{ i, ring, color }], lines: [{ from, to, color, dash, width }], paths: [{ color, pts: [xyz] }],
//              shapes: [{ xyz, color, on, r, text }] (diamonds), labels: see labels.js, onview(zoom, at),
//              theme: { bg, ink, halo, glow, tone(color) }, under: [(g, view) => names of areas, see themes.js] })
//   sky.fit(rows) shows them all; sky.goto(i) glides to one; sky.reveal(i) moves the map only if the card or the edge hides it.
import { h } from '../core/dom.js';
import { free, measure, names, write } from './labels.js';

export function createStars(el, { label, onpick, onhover }) {
  const canvas = h('canvas', { role: 'img', 'aria-label': label, style: 'display:block;width:100%;height:100%;touch-action:none' });
  const box = h('div', { style: 'position:relative;height:var(--map-height,58vh);min-height:320px;border:1px solid var(--line);border-radius:4px;overflow:hidden' }, canvas);
  el.append(box);
  const g = canvas.getContext('2d'), css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim(), INK = css('--ink') || '#191919';
  let sc = null, W = 0, H = 0, frame = 0, yaw = 0.5, pitch = 0.3, zoom = 1, px = 0, py = 0, X = new Float32Array(0), Y = X, K = X, size = new Float32Array(0), tags = [], glide = 0;

  const put = (x, y, z) => {
    const R = Math.min(W, H) / 2 * 0.92 * zoom;
    if (sc.flat) return [W / 2 + px + x * R * Math.min(1.5, Math.max(1, W / H)), H / 2 + py - y * R, 1];
    const cx = Math.cos(yaw), sx = Math.sin(yaw), cy = Math.cos(pitch), sy = Math.sin(pitch), a = x * cx + z * sx, b = -x * sx + z * cx, k = 3.2 / Math.max(0.6, 3.2 - (y * sy + b * cy));
    return [W / 2 + px + a * R * k, H / 2 + py - (y * cy - b * sy) * R * k, k];
  };
  function place() {
    const d = sc.flat ? 2 : 3, n = sc.pos.length / d, s = 1 / (1000 * sc.radius);
    if (X.length !== n) { X = new Float32Array(n); Y = new Float32Array(n); K = new Float32Array(n); }
    for (let i = 0, j = 0; i < n; i++, j += d) { const p = put(sc.pos[j] * s, sc.pos[j + 1] * s, d === 3 ? sc.pos[j + 2] * s : 0); X[i] = p[0]; Y[i] = p[1]; K[i] = p[2]; }
  }
  const growth = () => Math.min(2.6, Math.max(.8, zoom ** .45));
  const visible = i => sc.shown[i] && X[i] > -9 && Y[i] > -9 && X[i] < W + 9 && Y[i] < H + 9;
  function paint() {
    frame = 0;
    if (!W || !sc) return;
    place(); g.setTransform(devicePixelRatio, 0, 0, devicePixelRatio, 0, 0); const th = sc.theme || {}, tone = th.tone || (c => c), ink = th.ink || INK, halo = th.halo || '#fff';
    g.globalAlpha = 1; g.clearRect(0, 0, W, H); if (th.bg) { g.fillStyle = th.bg; g.fillRect(0, 0, W, H); }
    const areas = (sc.under || []).flatMap(f => f(g, { W, H, zoom, X, Y, K, visible, put }) || []); g.setLineDash([]);
    const grow = growth();
    if (size.length !== X.length) size = new Float32Array(X.length); size.fill(0);
    for (const q of sc.groups) {
      for (const i of q.points) if (q.size > size[i]) size[i] = q.size;
      g.fillStyle = tone(q.color); g.globalAlpha = q.alpha;
      if (th.glow) {
        const im = glow(tone(q.color)); g.globalCompositeOperation = 'lighter';
        for (const i of q.points) if (visible(i)) { const r = (q.size * 2.2 + 1.5) * K[i] * grow; g.drawImage(im, X[i] - r, Y[i] - r, 2 * r, 2 * r); }
        g.globalCompositeOperation = 'source-over'; g.globalAlpha = Math.min(1, q.alpha * 1.3);
      }
      if (q.size < 3) for (const i of q.points) { if (!visible(i)) continue; const r = q.size * K[i] * grow; g.fillRect(X[i] - r, Y[i] - r, 2 * r, 2 * r); }
      else for (const i of q.points) if (visible(i)) { g.beginPath(); g.arc(X[i], Y[i], q.size * K[i] * grow, 0, 7); g.fill(); }
    }
    for (const l of sc.lines || []) { g.globalAlpha = l.alpha ?? 1; g.strokeStyle = tone(l.color); g.lineWidth = l.width || 1; g.setLineDash(l.dash || []); g.beginPath(); g.moveTo(X[l.from], Y[l.from]); g.lineTo(X[l.to], Y[l.to]); g.stroke(); }
    g.setLineDash([]); g.globalAlpha = 1;
    for (const q of sc.paths || []) {      // a line that thickens towards now, with a square at its end
      const P = q.pts.map(v => put(v[0], v[1], v[2] || 0)); g.strokeStyle = g.fillStyle = tone(q.color);
      for (let k = 1; k < P.length; k++) { g.lineWidth = 1 + 2 * k / P.length; g.beginPath(); g.moveTo(P[k - 1][0], P[k - 1][1]); g.lineTo(P[k][0], P[k][1]); g.stroke(); }
      if (P.length) { const [x, y] = P.at(-1); g.fillRect(x - 6, y - 6, 12, 12); g.strokeStyle = '#fff'; g.lineWidth = 1.5; g.strokeRect(x - 6, y - 6, 12, 12); }
    }
    sc.at = (sc.shapes || []).map(q => { const p = put(q.xyz[0], q.xyz[1], q.xyz[2] || 0), r = (q.r || 5) * p[2] * grow; g.beginPath(); g.moveTo(p[0], p[1] - r); g.lineTo(p[0] + r, p[1]); g.lineTo(p[0], p[1] + r); g.lineTo(p[0] - r, p[1]); g.closePath(); g.fillStyle = q.fill ? tone(q.fill) : halo; g.fill(); g.strokeStyle = tone(q.color); g.lineWidth = q.on ? 2.5 : 1.5; g.stroke(); return p; });
    for (const m of sc.marks || []) { g.strokeStyle = m.color ? tone(m.color) : ink; g.lineWidth = m.width || 2; g.beginPath(); g.arc(X[m.i], Y[m.i], m.ring * grow, 0, 7); g.stroke(); }
    const taken = []; g.textBaseline = 'middle';
    for (const a of areas) {      // names of areas, largest first; those that do not fit wait for a closer look
      const font = `700 ${a.px || 14}px system-ui, sans-serif`, w = measure(g, font, a.text), b = [a.x - w / 2 - 4, a.y - 10, a.x + w / 2 + 4, a.y + 10];
      if (free(taken, b, W, H)) { taken.push(b); g.font = font; g.globalAlpha = .95; write(g, a.text, a.x - w / 2, a.y, tone(a.color), halo, 5); g.globalAlpha = 1; }
    }
    sc.shapes?.forEach((q, j) => {      // their names come first, kept inside the frame
      if (!q.text) return;
      const font = '600 13px system-ui, sans-serif', w = measure(g, font, q.text), [px0, py0] = sc.at[j], x = Math.max(4, Math.min(W - w - 4, px0 - w / 2)); g.font = font;
      for (const y of [py0 - 16, py0 + 17, py0 - 32, py0 + 33]) { const b = [x - 2, y - 8, x + w + 2, y + 8]; if (free(taken, b, W, H)) { taken.push(b); write(g, q.text, x, y, tone(q.color), halo, 4); break; } }
    });
    tags = sc.labels ? names(g, sc.labels, { X, Y, K, visible, dot: i => size[i] * K[i] * grow }, { W, H, zoom, flat: sc.flat, taken, before: new Set(tags.map(t => t.i)), ink, halo }) : [];
    sc.onview?.(zoom, i => (visible(i) ? [X[i], Y[i]] : [-99, -99]));
  }
  const glows = new Map();
  function glow(c) {
    if (!glows.has(c)) { const im = document.createElement('canvas'), n = 32; im.width = im.height = n; const q = im.getContext('2d'), r = q.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2); r.addColorStop(0, c); r.addColorStop(.35, `${c}66`); r.addColorStop(1, `${c}00`); q.globalAlpha = .3; q.fillStyle = r; q.fillRect(0, 0, n, n); glows.set(c, im); }
    return glows.get(c);
  }
  const queue = () => { frame ||= requestAnimationFrame(paint); };

  function pick(e, reach) {
    const r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top; let best = null, far = reach; const named = tags.find(t => x >= t.box[0] && x <= t.box[2] && y >= t.box[1] && y <= t.box[3]);
    (sc.at || []).forEach((p, j) => { const d = Math.hypot(p[0] - x, p[1] - y); if (d < far) { far = d; best = { shape: j }; } });
    for (const q of [...sc.groups].reverse()) { const near = q.size >= 3 ? 4 : 0; for (const i of q.points) { if (!visible(i)) continue; const d = Math.hypot(X[i] - x, Y[i] - y) - near; if (d < far) { far = d; best = { i }; } } }      // the larger dots are easier to hit
    return named && far > 5 ? { i: named.i } : best;
  }
  const fingers = new Map(); let moved = 0, spread = 0, mid = null, slide = false;      // slide: shift or the right button moves the map in 3D
  function zoomAt(f, x, y) { const z = Math.min(30, Math.max(0.5, zoom * f)), k = z / zoom; px = (x - W / 2) - ((x - W / 2) - px) * k; py = (y - H / 2) - ((y - H / 2) - py) * k; zoom = z; }
  canvas.addEventListener('contextmenu', e => e.preventDefault());
  canvas.addEventListener('pointerdown', e => { cancelAnimationFrame(glide); slide = e.shiftKey || e.button === 2; fingers.set(e.pointerId, [e.clientX, e.clientY]); canvas.setPointerCapture(e.pointerId); if (fingers.size === 1) moved = 0; else { moved = 99; spread = 0; } });
  canvas.addEventListener('pointermove', e => {
    const last = fingers.get(e.pointerId);
    if (!last) { if (e.pointerType === 'mouse') { const p = pick(e, 9); canvas.style.cursor = p ? 'pointer' : 'grab'; onhover?.(p, e); } return; }
    const dx = e.clientX - last[0], dy = e.clientY - last[1]; fingers.set(e.pointerId, [e.clientX, e.clientY]); moved += Math.hypot(dx, dy);
    if (fingers.size === 2) {
      const [a, b] = [...fingers.values()], s = Math.hypot(a[0] - b[0], a[1] - b[1]), r = canvas.getBoundingClientRect(), m = [(a[0] + b[0]) / 2 - r.left, (a[1] + b[1]) / 2 - r.top];
      if (spread) { zoomAt(s / spread, ...m); px += m[0] - mid[0]; py += m[1] - mid[1]; } spread = s; mid = m;
    } else if (moved > 5) { onhover?.(null); if (sc.flat || slide) { px += dx; py += dy; } else { yaw += dx * 0.008; pitch = Math.min(1.5, Math.max(-1.5, pitch + dy * 0.008)); } }
    queue();
  });
  const lift = e => { if (!fingers.delete(e.pointerId)) return; spread = 0; if (e.type === 'pointerup' && moved < 6) { const p = pick(e, e.pointerType === 'mouse' ? 9 : 20); if (p) onpick(p); } };
  canvas.addEventListener('pointerup', lift); canvas.addEventListener('pointercancel', lift);
  canvas.addEventListener('pointerleave', () => { if (!fingers.size) onhover?.(null); });
  canvas.addEventListener('wheel', e => { e.preventDefault(); cancelAnimationFrame(glide); const r = canvas.getBoundingClientRect(); zoomAt(Math.exp(-e.deltaY * 0.0014), e.clientX - r.left, e.clientY - r.top); queue(); }, { passive: false });
  const watch = new ResizeObserver(() => { W = box.clientWidth; H = box.clientHeight; canvas.width = W * devicePixelRatio; canvas.height = H * devicePixelRatio; queue(); }); watch.observe(box);

  // The part of the map one can see: not what is scrolled away or under the card.
  function room() {
    const r = canvas.getBoundingClientRect(), t = (canvas.closest('#tab') || document.documentElement).getBoundingClientRect(), a = [Math.max(0, t.left - r.left), Math.max(0, t.top - r.top), Math.min(W, t.right - r.left), Math.min(H, t.bottom - r.top)];
    return a[2] - a[0] > 80 && a[3] - a[1] > 80 ? a : [0, 0, W, H];
  }
  function glideTo(z, x, y, turn) {
    cancelAnimationFrame(glide); const from = [zoom, px, py, yaw, pitch], to = [z, x, y, ...(turn || [yaw, pitch])], t0 = performance.now(), still = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const step = t => { const k = still ? 1 : Math.min(1, Math.max(0, (t - t0) / 380)), e = k * k * (3 - 2 * k), f = from.map((v, n) => v + (to[n] - v) * e); zoom = from[0] * (to[0] / from[0]) ** e; [, px, py, yaw, pitch] = f; queue(); if (k < 1) glide = requestAnimationFrame(step); };
    glide = requestAnimationFrame(step);
  }
  // Where things would be with no zoom and no shift, after turning to the given angle.
  function flatOut(rows, turn, use) { const keep = [zoom, px, py, yaw, pitch]; zoom = 1; px = py = 0; if (turn) [yaw, pitch] = turn; place(); const out = use(rows.filter(i => sc.shown[i])); [zoom, px, py, yaw, pitch] = keep; place(); return out; }
  const TURN = [0.5, 0.3];

  return {
    box, draw(next) { if (sc && sc.flat !== next.flat) { px = py = 0; zoom = 1; } sc = next; queue(); }, again: queue, zoomed: () => zoom,
    fit(rows) {
      if (!sc || !W) return;
      const q = (l, p) => l[Math.min(l.length - 1, Math.floor(p * l.length))], b = flatOut(rows, TURN, r => { const xs = r.map(i => X[i]).sort((a, c) => a - c), ys = r.map(i => Y[i]).sort((a, c) => a - c); return r.length ? [q(xs, .01), q(ys, .01), q(xs, .99), q(ys, .99)] : null; });
      if (!b) return; const z = Math.min(12, Math.max(.6, Math.min(W * .88 / Math.max(20, b[2] - b[0]), H * .88 / Math.max(20, b[3] - b[1]))));
      glideTo(z, -z * ((b[0] + b[2]) / 2 - W / 2), -z * ((b[1] + b[3]) / 2 - H / 2), TURN);
    },
    goto(i, z = 4) { if (!sc || !W) return; const to = Math.max(zoom, z), [x, y] = flatOut([i], null, () => [X[i], Y[i]]), r = room(); glideTo(to, (r[0] + r[2]) / 2 - W / 2 - to * (x - W / 2), (r[1] + r[3]) / 2 - H / 2 - to * (y - H / 2)); },
    reveal(i) { if (!sc || !W) return; place(); const r = room(), m = 36, x = Math.min(r[2] - m, Math.max(r[0] + m, X[i])), y = Math.min(r[3] - m, Math.max(r[1] + m, Y[i])); if (Math.abs(x - X[i]) + Math.abs(y - Y[i]) > 1) glideTo(zoom, px + x - X[i], py + y - Y[i]); },
    named: () => tags.map(t => t.i),
    where: i => { const r = canvas.getBoundingClientRect(); return { x: r.left + X[i], y: r.top + Y[i] }; }, whereShape: j => { const r = canvas.getBoundingClientRect(), p = sc.at[j]; return { x: r.left + p[0], y: r.top + p[1] }; },
    destroy() { cancelAnimationFrame(frame); cancelAnimationFrame(glide); watch.disconnect(); box.remove(); },
  };
}
