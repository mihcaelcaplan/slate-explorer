// One picture for both the 3D cloud and its flat twin: the same marks on a 2D canvas, with a small camera for 3D.
// No WebGL, so it opens on any phone. Drag to turn, pinch or wheel to zoom, tap a dot to pin it.
//
// const cloud = createCloud(el, { tooltip, store, label })
// cloud.draw({ flat, dots, links, trails, groups, gap })
//   dots    [{ id, name, pos, r, color, alpha, unsure, sel, quiet }]   pos in the unit ball; unsure = hollow and dashed
//   links   [{ from, to, strong }]            lines between dots, by id
//   trails  [{ color, points: [{ pos, text, unsure }] }]
//   groups  [{ ids, stable }]                 outline round the dots; dashed when not stable
//   gap     { pos }                           drawn as a question mark
// Dots glide in size and fade between draws; they move only when the layout itself changes.
import { h } from '../core/dom.js';

const css = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const lerp = (a, b, t) => a + (b - a) * t;

function hull(pts) {
  const p = [...pts].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  if (p.length < 3) return p;
  const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const half = list => {
    const out = [];
    for (const q of list) {
      while (out.length > 1 && cross(out.at(-2), out.at(-1), q) <= 0) out.pop();
      out.push(q);
    }
    return out.slice(0, -1);
  };
  return [...half(p), ...half(p.reverse())];
}

export function createCloud(el, { tooltip, store, label }) {
  const canvas = h('canvas', { role: 'img', 'aria-label': label, style: 'display:block;width:100%;height:100%' });
  const box = h('div', { style: 'position:relative;height:clamp(280px,50vh,640px);border:1px solid var(--line);border-radius:4px;overflow:hidden' }, canvas);
  el.append(box);
  const g = canvas.getContext('2d');
  const ink = css('--ink') || '#191919', ink2 = css('--ink2') || '#666', line = css('--axis') || '#c2c2c2';
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

  let scene = { flat: false, dots: [] };
  let now = new Map();          // what is on screen at this moment, id -> { pos, r, alpha }
  let from = new Map(), t0 = 0, frame = 0, W = 0, H = 0;
  let mid = [0, 0], span = [1, 1];   // middle and half-size of the flat layout
  let yaw = 0.5, pitch = 0.35, zoom = 1;
  let screen = [];              // projected dots, for picking

  function project([x, y, z = 0]) {
    const R = Math.min(W, H) / 2 * 0.78;
    if (scene.flat) {           // the flat twin fills the box; one scale for both directions, so distances stay comparable
      const f = Math.min((W / 2 - 34) / span[0], (H / 2 - 26) / span[1]);
      return { x: W / 2 + (x - mid[0]) * f, y: H / 2 - (y - mid[1]) * f, k: 1, z: 0 };
    }
    const cx = Math.cos(yaw), sx = Math.sin(yaw), cy = Math.cos(pitch), sy = Math.sin(pitch);
    const X = x * cx + z * sx, Z0 = -x * sx + z * cx;
    const Y = y * cy - Z0 * sy, Z = y * sy + Z0 * cy;
    const k = 3.2 / (3.2 - Z);  // nearer dots are larger
    return { x: W / 2 + X * R * zoom * k, y: H / 2 - Y * R * zoom * k, k, z: Z };
  }

  function path(pts, close) {
    g.beginPath();
    pts.forEach((p, i) => (i ? g.lineTo(p.x ?? p[0], p.y ?? p[1]) : g.moveTo(p.x ?? p[0], p.y ?? p[1])));
    if (close) g.closePath();
  }

  function floor() {            // a faint floor with stems: without it depth cannot be read from a still picture
    g.strokeStyle = line; g.lineWidth = 1; g.globalAlpha = 0.45;
    for (const r of [0.5, 1]) {
      path(Array.from({ length: 49 }, (_, i) => project([r * Math.cos(i / 48 * 2 * Math.PI), -1, r * Math.sin(i / 48 * 2 * Math.PI)])));
      g.stroke();
    }
    for (const d of screen) {
      if (d.alpha < 0.05) continue;
      g.globalAlpha = (d.sel ? 0.9 : 0.35) * d.alpha;
      path([d, project([d.pos[0], -1, d.pos[2]])]); g.stroke();
    }
    g.globalAlpha = 1;
  }

  function outline(group) {
    const pts = group.ids.map(id => screen.find(d => d.id === id)).filter(d => d && d.alpha > 0.05);
    if (pts.length < 2) return;
    const pad = 9, ring = [];
    for (const p of pts) for (let a = 0; a < 12; a++) ring.push([p.x + (p.R + pad) * Math.cos(a * Math.PI / 6), p.y + (p.R + pad) * Math.sin(a * Math.PI / 6)]);
    path(hull(ring), true);
    g.setLineDash(group.stable ? [] : [3, 5]);
    g.strokeStyle = group.stable ? ink : ink2; g.lineWidth = group.stable ? 1.5 : 1;
    g.globalAlpha = group.stable ? 0.05 : 0; g.fillStyle = ink; g.fill();
    g.globalAlpha = group.stable ? 0.8 : 0.55; g.stroke();
    g.setLineDash([]); g.globalAlpha = 1;
  }

  function dot(d) {
    g.beginPath(); g.arc(d.x, d.y, d.R, 0, 2 * Math.PI);
    g.globalAlpha = d.alpha;
    if (d.unsure) {
      g.fillStyle = '#fff'; g.fill();
      g.setLineDash([3, 3]); g.strokeStyle = d.color; g.lineWidth = 2; g.stroke(); g.setLineDash([]);
    } else {
      g.fillStyle = d.color; g.fill();
      g.strokeStyle = '#fff'; g.lineWidth = 1; g.stroke();
    }
    if (d.sel || d.id === store.get().hover) {
      g.globalAlpha = 1; g.beginPath(); g.arc(d.x, d.y, d.R + 4, 0, 2 * Math.PI);
      g.strokeStyle = ink; g.lineWidth = d.sel ? 2.5 : 1.5; g.stroke();
    }
    g.globalAlpha = 1;
  }

  function text(s, x, y, { bold = false, alpha = 1, color = ink } = {}) {
    g.font = `${bold ? 600 : 400} 12px system-ui, sans-serif`;
    g.globalAlpha = alpha; g.lineWidth = 3; g.strokeStyle = '#fff'; g.strokeText(s, x, y);
    g.fillStyle = color; g.fillText(s, x, y); g.globalAlpha = 1;
  }

  function labels() {           // names go where there is room; picked and hovered shows first, then the nearest
    const names = [];
    const taken = screen.filter(d => d.alpha > 0.05).map(d => [d.x - d.R, d.y - d.R, d.x + d.R, d.y + d.R, d.id]);
    g.textBaseline = 'middle';
    for (const t of scene.trails || []) {      // slate names first: they are few and must be readable
      const p = t.points.at(-1);
      if (!p?.text) continue;
      const { x, y } = project(p.pos);
      g.font = '600 12px system-ui, sans-serif';
      const w = g.measureText(p.text).width, a = Math.min(x + 11, W - w - 4);
      const b = [y - 14, y + 16, y - 30, y + 32].find(b => !names.some(n => Math.abs(n - b) < 15)) ?? y - 14;
      names.push(b); taken.push([a - 2, b - 8, a + w + 2, b + 8, null], [x - 7, y - 7, x + 7, y + 7, null]);
      text(p.text, a, b, { bold: true, color: t.color });
    }
    const hits = (b, id) => taken.some(t => t[4] !== id && b[0] < t[2] && b[2] > t[0] && b[1] < t[3] && b[3] > t[1]);
    const hover = store.get().hover;
    const rank = d => (d.sel ? 4 : 0) + (d.id === hover ? 3 : 0) + (d.quiet ? 0 : 1) + d.z / 4;
    for (const d of [...screen].filter(d => d.alpha > 0.12).sort((a, b) => rank(b) - rank(a))) {
      const must = d.sel || d.id === hover;
      g.font = `${must ? 600 : 400} 12px system-ui, sans-serif`;
      const w = g.measureText(d.name).width;
      const spots = [[d.x + d.R + 5, d.y], [d.x - d.R - 5 - w, d.y], [d.x - w / 2, d.y + d.R + 9], [d.x - w / 2, d.y - d.R - 9]];
      const fits = ([x, y]) => x > 2 && x + w < W - 2 && y > 8 && y < H - 8;
      const box = ([x, y]) => [x - 1, y - 7, x + w + 1, y + 7];
      const at = spots.find(p => fits(p) && !hits(box(p), d.id)) || (must && (spots.find(fits) || spots[0]));
      if (!at) continue;
      taken.push([...box(at), null]);
      text(d.name, at[0], at[1], { bold: must, alpha: Math.max(must ? 1 : 0.35, Math.min(1, d.alpha)) });
    }
  }

  function trail(t) {
    const pts = t.points.map(p => ({ ...project(p.pos), ...p }));
    g.strokeStyle = t.color; g.lineWidth = 2;
    for (let i = 1; i < pts.length; i++) {
      g.globalAlpha = lerp(0.25, 1, i / pts.length);
      g.setLineDash(pts[i].unsure || pts[i - 1].unsure ? [2, 4] : []);
      path([pts[i - 1], pts[i]]); g.stroke();
    }
    g.setLineDash([]); g.globalAlpha = 1;
    pts.forEach((p, i) => {     // squares, so a centre is never mistaken for a show
      const s = i === pts.length - 1 ? 7 : 3;
      g.fillStyle = p.unsure ? '#fff' : t.color; g.fillRect(p.x - s, p.y - s, 2 * s, 2 * s);
      g.strokeStyle = t.color; g.lineWidth = 1.5; g.strokeRect(p.x - s, p.y - s, 2 * s, 2 * s);
    });
  }

  function paint(time) {
    frame = 0;
    if (!W || !H) return;
    const t = calm ? 1 : Math.min(1, (time - t0) / 450), e = 1 - (1 - t) ** 3;
    now = new Map(scene.dots.map(d => {
      const a = from.get(d.id) || { pos: d.pos, r: 0, alpha: 0 };
      return [d.id, { pos: d.pos.map((v, i) => lerp(a.pos[i] ?? 0, v, e)), r: lerp(a.r, d.r, e), alpha: lerp(a.alpha, d.alpha ?? 1, e) }];
    }));
    screen = scene.dots.map(d => {
      const n = now.get(d.id), p = project(n.pos);
      return { ...d, ...n, ...p, R: Math.max(1, n.r * p.k) };
    }).sort((a, b) => a.z - b.z);
    g.setTransform(devicePixelRatio, 0, 0, devicePixelRatio, 0, 0);
    g.clearRect(0, 0, W, H);
    if (!scene.flat) floor();
    for (const group of [...(scene.groups || [])].sort((a, b) => a.stable - b.stable)) outline(group);
    for (const l of scene.links || []) {
      const a = screen.find(d => d.id === l.from), b = screen.find(d => d.id === l.to);
      if (!a || !b) continue;
      g.strokeStyle = ink; g.lineWidth = l.strong ? 2 : 1; g.globalAlpha = l.strong ? 0.8 : 0.45;
      g.setLineDash(l.strong ? [] : [4, 4]); path([a, b]); g.stroke(); g.setLineDash([]); g.globalAlpha = 1;
    }
    for (const d of screen) if (d.alpha > 0.01) dot(d);
    for (const tr of scene.trails || []) if (tr.points.length) trail(tr);
    if (scene.gap) {
      const p = project(scene.gap.pos);
      g.font = '600 26px system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
      g.fillStyle = ink2; g.fillText('?', p.x, p.y); g.textAlign = 'left';
    }
    labels();
    if (t < 1) queue();
  }
  const queue = () => { frame ||= requestAnimationFrame(paint); };

  // ---- touch, mouse ----
  const fingers = new Map();
  let moved = 0, spread = 0;
  const at = e => { const r = canvas.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
  function pick(e, reach) {
    const p = at(e);
    let best = null, near = Infinity;
    for (const d of screen) {
      if (d.alpha < 0.05) continue;
      const far = Math.hypot(d.x - p.x, d.y - p.y) - d.R;
      if (far < reach && far <= near) { best = d; near = far; }
    }
    return best;
  }
  function hover(d, e) {
    canvas.style.cursor = d ? 'pointer' : scene.flat ? '' : 'grab';
    if ((d?.id ?? null) !== store.get().hover) store.set({ hover: d?.id ?? null });
    if (d) tooltip.show('show', d.id, { x: e.clientX, y: e.clientY }); else tooltip.hide();
  }
  canvas.addEventListener('pointerdown', e => {
    fingers.set(e.pointerId, at(e)); canvas.setPointerCapture(e.pointerId);
    if (fingers.size === 1) moved = 0; else { moved = 99; spread = 0; }
  });
  canvas.addEventListener('pointermove', e => {
    const p = at(e), last = fingers.get(e.pointerId);
    if (!last) { if (e.pointerType === 'mouse') hover(pick(e, 8), e); return; }
    fingers.set(e.pointerId, p);
    moved += Math.hypot(p.x - last.x, p.y - last.y);
    if (scene.flat) return;
    if (fingers.size === 2) {
      const [a, b] = [...fingers.values()], s = Math.hypot(a.x - b.x, a.y - b.y);
      if (spread) zoom = Math.min(4, Math.max(0.6, zoom * s / spread));
      spread = s;
    } else if (moved > 5) {
      if (e.pointerType === 'mouse') tooltip.hide();
      yaw += (p.x - last.x) * 0.008; pitch = Math.min(1.5, Math.max(-1.5, pitch + (p.y - last.y) * 0.008));
    }
    queue();
  });
  const lift = e => {
    if (!fingers.delete(e.pointerId)) return;
    spread = 0;
    if (e.type === 'pointerup' && moved < 6) { const d = pick(e, e.pointerType === 'mouse' ? 8 : 22); if (d) tooltip.pin('show', d.id); }
  };
  canvas.addEventListener('pointerup', lift);
  canvas.addEventListener('pointercancel', lift);
  canvas.addEventListener('pointerleave', e => { if (e.pointerType === 'mouse' && !fingers.size) hover(null, e); });
  canvas.addEventListener('wheel', e => {
    if (scene.flat) return;
    e.preventDefault(); zoom = Math.min(4, Math.max(0.6, zoom * Math.exp(-e.deltaY * 0.0012))); queue();
  }, { passive: false });

  const watch = new ResizeObserver(() => {
    W = box.clientWidth; H = box.clientHeight;
    canvas.width = W * devicePixelRatio; canvas.height = H * devicePixelRatio;
    queue();
  });
  watch.observe(box);
  const stop = store.subscribe((_, changed) => { if (changed.includes('hover')) queue(); });

  return {
    draw(next) {
      // Going between flat and 3D is a different drawing, not a movement: start it fresh.
      from = next.flat === scene.flat ? now : new Map([...now].map(([id, n]) => [id, { ...n, pos: next.dots.find(d => d.id === id)?.pos || n.pos }]));
      scene = next; t0 = performance.now();
      if (next.flat && next.dots.length) for (const i of [0, 1]) {
        const v = next.dots.map(d => d.pos[i]), lo = Math.min(...v), hi = Math.max(...v);
        mid[i] = (lo + hi) / 2; span[i] = Math.max(0.05, (hi - lo) / 2);
      }
      canvas.style.touchAction = next.flat ? 'pan-y' : 'none';
      queue();
    },
    // Where each dot is now, in page pixels. For tests.
    where: id => { const d = screen.find(x => x.id === id), r = canvas.getBoundingClientRect(); return d && { x: r.left + d.x, y: r.top + d.y, r: d.R, alpha: d.alpha }; },
    destroy() { cancelAnimationFrame(frame); watch.disconnect(); stop(); tooltip.hide(); box.remove(); },
  };
}
