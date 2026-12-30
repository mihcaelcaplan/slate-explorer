// Thousands of points on one canvas. Drag turns (3D) or moves (flat), pinch or wheel zooms, tap picks. Nothing per point in the page.
//   const sky = createStars(el, { label, onpick(i), onhover(i | null, event) })
//   sky.draw({ flat, pos: Int16 values, radius, shown: Uint8 per point, groups: [{ color, size, alpha, points: [i] }],
//              marks: [{ i, ring, color }], lines: [{ from, to, color, dash, width }], names: () => [[i, text, strong, further from the dot]], shapes: [{ xyz, color, on, r, text }], paths: [{ color, pts: [xyz] }], onview(zoom, at) })      shapes are diamonds
import { h } from '../core/dom.js';

export function createStars(el, { label, onpick, onhover }) {
  const canvas = h('canvas', { role: 'img', 'aria-label': label, style: 'display:block;width:100%;height:100%;touch-action:none' });
  const box = h('div', { style: 'position:relative;height:clamp(320px,58vh,720px);border:1px solid var(--line);border-radius:4px;overflow:hidden' }, canvas);
  el.append(box);
  const g = canvas.getContext('2d'), css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim(), ink = css('--ink') || '#191919';
  let sc = null, W = 0, H = 0, frame = 0, yaw = 0.5, pitch = 0.3, zoom = 1, px = 0, py = 0, X = new Float32Array(0), Y = X, K = X;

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
  const visible = i => sc.shown[i] && X[i] > -9 && Y[i] > -9 && X[i] < W + 9 && Y[i] < H + 9;
  function paint() {
    frame = 0;
    if (!W || !sc) return;
    place(); g.setTransform(devicePixelRatio, 0, 0, devicePixelRatio, 0, 0); g.clearRect(0, 0, W, H);
    const grow = Math.min(2.2, Math.sqrt(zoom));
    for (const q of sc.groups) {
      g.fillStyle = q.color; g.globalAlpha = q.alpha;
      if (q.size < 3) for (const i of q.points) { if (!visible(i)) continue; const r = q.size * K[i] * grow; g.fillRect(X[i] - r, Y[i] - r, 2 * r, 2 * r); }
      else for (const i of q.points) if (visible(i)) { g.beginPath(); g.arc(X[i], Y[i], q.size * K[i] * grow, 0, 7); g.fill(); }
    }
    for (const l of sc.lines || []) { g.globalAlpha = l.alpha ?? 1; g.strokeStyle = l.color; g.lineWidth = l.width || 1; g.setLineDash(l.dash || []); g.beginPath(); g.moveTo(X[l.from], Y[l.from]); g.lineTo(X[l.to], Y[l.to]); g.stroke(); }
    g.setLineDash([]); g.globalAlpha = 1;
    for (const q of sc.paths || []) {      // a line that thickens towards now, with a square at its end
      const P = q.pts.map(v => put(v[0], v[1], v[2] || 0)); g.strokeStyle = g.fillStyle = q.color;
      for (let k = 1; k < P.length; k++) { g.lineWidth = 1 + 2 * k / P.length; g.beginPath(); g.moveTo(P[k - 1][0], P[k - 1][1]); g.lineTo(P[k][0], P[k][1]); g.stroke(); }
      if (P.length) { const [x, y] = P.at(-1); g.fillRect(x - 6, y - 6, 12, 12); g.strokeStyle = '#fff'; g.lineWidth = 1.5; g.strokeRect(x - 6, y - 6, 12, 12); }
    }
    sc.at = (sc.shapes || []).map(q => { const p = put(q.xyz[0], q.xyz[1], q.xyz[2] || 0), r = (q.r || 5) * p[2] * grow; g.beginPath(); g.moveTo(p[0], p[1] - r); g.lineTo(p[0] + r, p[1]); g.lineTo(p[0], p[1] + r); g.lineTo(p[0] - r, p[1]); g.closePath(); g.fillStyle = q.fill || '#fff'; g.fill(); g.strokeStyle = q.color; g.lineWidth = q.on ? 2.5 : 1.5; g.stroke(); return p; });
    for (const m of sc.marks || []) { g.strokeStyle = m.color || ink; g.lineWidth = m.width || 2; g.beginPath(); g.arc(X[m.i], Y[m.i], m.ring * grow, 0, 7); g.stroke(); }
    const taken = [], gap = 5 + 5.5 * grow; g.textBaseline = 'middle';
    sc.shapes?.forEach((q, j) => {      // their names come first, kept inside the frame
      if (!q.text) return;
      g.font = '600 13px system-ui, sans-serif'; const w = g.measureText(q.text).width, [px0, py0] = sc.at[j], x = Math.max(4, Math.min(W - w - 4, px0 - w / 2));
      for (const y of [py0 - 16, py0 + 17, py0 - 32, py0 + 33]) {
        const b = [x - 2, y - 8, x + w + 2, y + 8]; if (b[1] < 0 || b[3] > H || taken.some(t => b[0] < t[2] && b[2] > t[0] && b[1] < t[3] && b[3] > t[1])) continue;
        taken.push(b); g.lineWidth = 4; g.strokeStyle = '#fff'; g.strokeText(q.text, x, y); g.fillStyle = q.color; g.fillText(q.text, x, y); break;
      }
    });
    for (const [i, text, strong, wide = 0] of sc.names?.() || []) {
      if (!strong && !visible(i)) continue;
      g.font = `${strong ? 600 : 400} 12px system-ui, sans-serif`; const w = g.measureText(text).width;
      for (const x of [X[i] + gap + wide, X[i] - gap - wide - w]) {
        const b = [x - 2, Y[i] - 7, x + w + 2, Y[i] + 7];
        if (b[0] < 0 || b[2] > W || b[1] < 0 || b[3] > H || taken.some(t => b[0] < t[2] && b[2] > t[0] && b[1] < t[3] && b[3] > t[1])) continue;
        taken.push(b); g.lineWidth = 3; g.strokeStyle = '#fff'; g.strokeText(text, x, Y[i]); g.fillStyle = ink; g.fillText(text, x, Y[i]); break;
      }
    }
    sc.onview?.(zoom, i => (visible(i) ? [X[i], Y[i]] : [-99, -99]));
  }
  const queue = () => { frame ||= requestAnimationFrame(paint); };

  function pick(e, reach) {
    const r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top; let best = null, far = reach;
    (sc.at || []).forEach((p, j) => { const d = Math.hypot(p[0] - x, p[1] - y); if (d < far) { far = d; best = { shape: j }; } });
    for (const q of [...sc.groups].reverse()) { const near = q.size >= 3 ? 4 : 0; for (const i of q.points) { if (!visible(i)) continue; const d = Math.hypot(X[i] - x, Y[i] - y) - near; if (d < far) { far = d; best = { i }; } } }      // the larger dots are easier to hit
    return best;
  }
  const fingers = new Map(); let moved = 0, spread = 0, mid = null;
  function zoomAt(f, x, y) { const z = Math.min(30, Math.max(0.5, zoom * f)), k = z / zoom; px = (x - W / 2) - ((x - W / 2) - px) * k; py = (y - H / 2) - ((y - H / 2) - py) * k; zoom = z; }
  canvas.addEventListener('pointerdown', e => { fingers.set(e.pointerId, [e.clientX, e.clientY]); canvas.setPointerCapture(e.pointerId); if (fingers.size === 1) moved = 0; else { moved = 99; spread = 0; } });
  canvas.addEventListener('pointermove', e => {
    const last = fingers.get(e.pointerId);
    if (!last) { if (e.pointerType === 'mouse') { const p = pick(e, 9); canvas.style.cursor = p ? 'pointer' : 'grab'; onhover?.(p, e); } return; }
    const dx = e.clientX - last[0], dy = e.clientY - last[1]; fingers.set(e.pointerId, [e.clientX, e.clientY]); moved += Math.hypot(dx, dy);
    if (fingers.size === 2) {
      const [a, b] = [...fingers.values()], s = Math.hypot(a[0] - b[0], a[1] - b[1]), r = canvas.getBoundingClientRect(), m = [(a[0] + b[0]) / 2 - r.left, (a[1] + b[1]) / 2 - r.top];
      if (spread) { zoomAt(s / spread, ...m); px += m[0] - mid[0]; py += m[1] - mid[1]; } spread = s; mid = m;
    } else if (moved > 5) { onhover?.(null); if (sc.flat) { px += dx; py += dy; } else { yaw += dx * 0.008; pitch = Math.min(1.5, Math.max(-1.5, pitch + dy * 0.008)); } }
    queue();
  });
  const lift = e => { if (!fingers.delete(e.pointerId)) return; spread = 0; if (e.type === 'pointerup' && moved < 6) { const p = pick(e, e.pointerType === 'mouse' ? 9 : 20); if (p) onpick(p); } };
  canvas.addEventListener('pointerup', lift); canvas.addEventListener('pointercancel', lift);
  canvas.addEventListener('pointerleave', () => { if (!fingers.size) onhover?.(null); });
  canvas.addEventListener('wheel', e => { e.preventDefault(); const r = canvas.getBoundingClientRect(); zoomAt(Math.exp(-e.deltaY * 0.0014), e.clientX - r.left, e.clientY - r.top); queue(); }, { passive: false });
  const watch = new ResizeObserver(() => { W = box.clientWidth; H = box.clientHeight; canvas.width = W * devicePixelRatio; canvas.height = H * devicePixelRatio; queue(); }); watch.observe(box);

  return {
    box, draw(next) { if (sc && sc.flat !== next.flat) { px = py = 0; zoom = 1; } sc = next; queue(); }, again: queue,
    reset() { zoom = 1; px = py = 0; yaw = 0.5; pitch = 0.3; queue(); }, zoomed: () => zoom,
    goto(i, z = 4) { if (!sc) return; zoom = Math.max(zoom, z); px = py = 0; place(); px = W / 2 - X[i]; py = H / 2 - Y[i]; queue(); },
    inView() { const out = []; for (const q of sc.groups) for (const i of q.points) if (visible(i)) out.push(i); return out; },
    where: i => { const r = canvas.getBoundingClientRect(); return { x: r.left + X[i], y: r.top + Y[i] }; }, whereShape: j => { const r = canvas.getBoundingClientRect(), p = sc.at[j]; return { x: r.left + p[0], y: r.top + p[1] }; },
    destroy() { cancelAnimationFrame(frame); watch.disconnect(); box.remove(); },
  };
}
