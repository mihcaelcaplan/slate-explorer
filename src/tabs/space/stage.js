// The picture and the hand: what is drawn is a scene, a function of one number t from 0 to 1 (the playhead).
// scene: { load: see gl.js, order, at(t) -> { M: Float32Array 3 x 24, c: [3], S }   (numbers of a show -> place, before the hand turns it; the pinned show is at 0)
//          names: [{ i, text, color, strong }] most important first, or a function of t;  rings: [{ i, r, color }];  ties: [{ i, color }] lines from the centre;  axes(t) -> [{ d: [3], low, high, color }]
//          marks(kit, t): anything else in front;  trueS: scale when the true distances are shown (null: they cannot be);  flow: dots drift from state 0 to state 1;  streaks: 0 to 1 }
// Draws only while something moves.
import { h } from '../../core/dom.js';
import { free, measure, stamp } from '../../lib3d/labels.js';
import { createGL } from './gl.js';
import { ease } from './maths.js';

const FONT = 'system-ui, sans-serif', INK = '#191919', still = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const spin = (O, x, y) => { const c = Math.cos(x), s = Math.sin(x), d = Math.cos(y), e = Math.sin(y), Y = [[c, 0, s], [0, 1, 0], [-s, 0, c]], X = [[1, 0, 0], [0, d, -e], [0, e, d]], mul = (A, B) => A.map(r => [0, 1, 2].map(j => r[0] * B[0][j] + r[1] * B[1][j] + r[2] * B[2][j])); return mul(X, mul(Y, O)); };
const START = spin([[1, 0, 0], [0, 1, 0], [0, 0, 1]], .45, .3);

export function createStage(el, { label, onpick, onmenu, titles, onradius, dim, onhover, onplay, onrest }) {
  const sheet = 'position:absolute;inset:0;width:100%;height:100%', mid = h('canvas', { 'aria-hidden': 'true', style: sheet }), canvas = h('canvas', { tabindex: '0', role: 'img', 'aria-label': label, style: `${sheet};touch-action:none;cursor:grab` }), box = h('div', { class: 'space-box' }, mid, canvas); el.append(box);
  const g = canvas.getContext('2d'), gl = createGL(mid); if (!gl) { box.remove(); throw new Error('This view needs WebGL, which this browser does not offer.'); }
  let sc = null, W = 0, H = 0, frame = 0, last = 0, t = 0, O = START, zoom = 1, ox = 0, oy = 0, near = 0, wantNear = 0, idle = !still(), trails = true, run = null, spinX = 0, spinY = 0, quiet = 0, past = [], tags = new Map(), time = 0, now_ = null, held = null, resting = 0, back = null;
  let frames = [];      // time between frames, for the reader who wants to know how it runs

  const baked = u => {      // the scene at u, turned by the hand and scaled
    const p = sc.at(u), S = p.S ** (1 - near) * (sc.trueS || p.S) ** near, M = new Float32Array(72), c = [0, 0, 0];
    for (let r = 0; r < 3; r++) { const o = O[r]; c[r] = S * (o[0] * p.c[0] + o[1] * p.c[1] + o[2] * p.c[2]); for (let k = 0; k < 24; k++) M[24 * r + k] = S * (o[0] * p.M[k] + o[1] * p.M[24 + k] + o[2] * p.M[48 + k]); }
    return { M, c, t: p.mix ?? u, S };
  };
  const R = () => Math.min(W, H) / 2 * .9 * zoom, L = () => sc.load;
  function place(i, p) {      // the same sums as in the shader, for the few shows that are named and for tapping
    const { P, Q, dist } = L(), v = [0, 1, 2].map(r => { let s = -p.c[r]; for (let k = 0; k < 12; k++) { s += p.M[24 * r + k] * P[12 * i + k]; if (Q) s += p.M[24 * r + 12 + k] * Q[12 * i + k]; } return s; });
    if (sc.flat) v[2] = 0;
    if (near && dist[0]) { const l = Math.max(1e-4, Math.hypot(...v)), f = 1 + near * (p.S * (dist[0][i] + ((dist[1] || dist[0])[i] - dist[0][i]) * p.t) / l - 1); for (let r = 0; r < 3; r++) v[r] *= f; } return v;
  }
  const shot = v => { const z = Math.min(v[2], 2.6), k = 3.2 / (3.2 - z); return [W / 2 + ox + v[0] * k * R(), H / 2 + oy - v[1] * k * R(), k]; };
  const turned = d => O.map(o => o[0] * d[0] + o[1] * d[1] + o[2] * d[2]);
  const there = i => { const a = L().has; return a[0] ? a[0][i] + (a[1][i] - a[0][i]) * t : 1; };

  function paint(at) {
    frame = 0; if (!W || !sc) return; if (stale) fill(); const dt = Math.min(.05, last ? (at - last) / 1000 : .016); if (last && at - last < 400) { frames.push(at - last); if (frames.length > 90) frames.shift(); } last = at; let busy = false;
    if (run) { run.k = Math.min(1, run.k + dt * 1000 / run.ms); t = run.from + (run.to - run.from) * ease(run.k); busy = true; if (run.k >= 1) { const done = run; run = null; onplay?.(t, false); done.then?.(); } else onplay?.(t, true); }
    if (near !== wantNear) { near += Math.sign(wantNear - near) * Math.min(Math.abs(wantNear - near), dt * 1.4); busy = true; }
    if (back) { const k = Math.min(1, dt * 7); zoom += (back.zoom - zoom) * k; ox += (back.ox - ox) * k; oy += (back.oy - oy) * k; if (Math.abs(zoom - back.zoom) + Math.abs(ox - back.ox) / 200 + Math.abs(oy - back.oy) / 200 < .002) { ({ zoom, ox, oy } = back); back = null; } busy = true; }
    if (!fingers.size && Math.hypot(spinX, spinY) > .02) { O = spin(O, spinX * dt, spinY * dt); const f = Math.exp(-dt * 2.6); spinX *= f; spinY *= f; busy = true; } else if (!fingers.size) spinX = spinY = 0;
    if (turns()) { if (unheld(at)) { pace = Math.min(1, pace + dt / 1.2); O = spin(O, dt * .13 * ease(pace), 0); busy = true; } else { pace = 0; watchful(); } } else pace = 0;
    if (sc.flow && flowing) { time += dt / 3.4; busy = true; }
    if (fingers.size) busy = true;
    if (!sc) return; const p = now_ = baked(t); past.push({ at, p }); while (past.length > 2 && at - past[1].at > 110) past.shift(); const old = past[0].p, grow = Math.min(2.4, Math.max(.8, zoom ** .45)) * (W < 500 ? .85 : 1);
    const same = { W, H, R: R(), ox, oy, near, grow, dpr: devicePixelRatio, fog: sc.flat ? 0 : 1, flat: !!sc.flat, time };
    if (sc.flow) gl.render({ ...same, a: baked(0), b: baked(1), w: 1, flow: true, streaks: true }); else gl.render({ ...same, a: old, b: p, w: 1, flow: false, streaks: trails && past.length > 1 });
    front(p, at, busy || !!titles?.moving()); if (titles?.moving()) busy = true; if (busy) { clearTimeout(resting); resting = 0; ask(); } else { past = [{ at, p }]; last = 0; if (!resting) resting = setTimeout(() => { resting = 0; onrest?.(); }, 150); }
  }

  // scene.focus: for each state, [rank per show, how many count as inside]; how strongly each dot shows follows from it (focus.js).
  let stale = false; const fill = () => { stale = false; if (sc.focus && dim) { const [a, b] = sc.focus.map(f => dim(f[0], f[1]())); sc.load.dim = [a, b || a]; } gl.load(sc.order, sc.load); };
  let said = [];
  function front(p, at_ = 0, busy_ = false) {
    said = [];
    const dpr = devicePixelRatio, taken = []; g.setTransform(dpr, 0, 0, dpr, 0, 0); g.globalAlpha = 1; g.clearRect(0, 0, W, H); const zero = shot(sc.centre ? turned(sc.centre(t)).map(x => x * p.S) : [0, 0, 0]);
    const kit = { g, W, H, shot, turned, S: p.S, taken, place: i => shot(place(i, p)), free: b => free(taken, b, W, H), text(text, x, y, { color = INK, bold = 600, size = 13 } = {}) { const font = `${bold} ${size}px ${FONT}`, w = measure(g, font, text); x = Math.max(4, Math.min(W - w - 4, x - w / 2)); y = Math.max(10, Math.min(H - 10, y)); const b = [x - 3, y - 8, x + w + 3, y + 8]; if (!free(taken, b, W, H)) return false; taken.push(b); said.push(text); stamp(g, { text, font, w }, x, y, color, '#fff'); return true; } };
    for (const a of sc.axes?.(t) || []) {      // an axis shows as long as it is in the picture's plane; one that turns away shrinks to the centre
      const d = turned(a.d), l = Math.hypot(d[0], d[1]); if (Math.hypot(...a.d) < .04) continue; const ends = [-1, 1].map(s => shot(d.map(x => x * s * 1.02 / zoom))); g.globalAlpha = .15 + .4 * Math.hypot(...a.d); g.strokeStyle = a.color; g.lineWidth = 1.3; g.beginPath(); g.moveTo(...ends[0].slice(0, 2)); g.lineTo(...ends[1].slice(0, 2)); g.stroke(); g.globalAlpha = 1;
      if (l > .22) [a.low, a.high].forEach((w, e) => { if (w) { g.globalAlpha = Math.min(1, (Math.hypot(...a.d) - .04) * 2); for (const f of [1.06, .94, .82, .7]) { const s = shot(d.map(x => x * (e ? 1 : -1) * f / zoom)); if (kit.text(w, s[0], s[1], { color: a.color, bold: 700 })) break; } g.globalAlpha = 1; } });
    }
    const inside = titles?.on(sc);      // titles.js: names and knots of the shows within the radius
    if (!inside) for (const q of sc.ties || []) { const a = there(q.i) * (q.fade ? q.fade(t) : 1); if (a < .05) continue; const s = kit.place(q.i); g.globalAlpha = .5 * a; g.strokeStyle = q.color; g.lineWidth = 1.2; g.beginPath(); g.moveTo(zero[0], zero[1]); g.lineTo(s[0], s[1]); g.stroke(); } g.globalAlpha = 1;
    sc.marks?.({ ...kit, R: R() }, t, at_);
    if (inside) titles.under({ ...kit, zero, near, t, P: p.S, R: R() });
    for (const m of (typeof sc.rings === 'function' ? sc.rings(t) : sc.rings) || []) { const s = kit.place(m.i); g.strokeStyle = m.color || INK; g.lineWidth = m.width || 2; g.beginPath(); g.arc(s[0], s[1], m.r * s[2], 0, 7); g.stroke(); }
    // Names keep the side they had, so that they do not flicker while the space turns.
    const seen = new Map(), most = W < 500 ? 11 : 22; let n = 0;
    for (const q of (typeof sc.names === 'function' ? sc.names(t) : sc.names) || []) {
      if (inside && !q.strong) continue;
      if (n >= most && !q.strong) break; const a = there(q.i) * (q.fade ? q.fade(t) : 1); if (a < .3) continue; const s = kit.place(q.i), font = `${q.strong ? 700 : 500} ${q.strong ? 14 : 12.5}px ${FONT}`, w = measure(g, font, q.text), r = L().size[q.i] * s[2] + 4, side = [[r, 0], [-r - w, 0], [-w / 2, -r - 7], [-w / 2, r + 7]], had = tags.get(q.i);
      for (const j of had == null ? [0, 1, 2, 3] : [had, ...[0, 1, 2, 3].filter(x => x !== had)]) { const x = s[0] + side[j][0], y = s[1] + side[j][1], b = [x - 2, y - 8, x + w + 2, y + 8]; if (!free(taken, b, W, H)) continue; taken.push(b); g.globalAlpha = Math.min(1, a); stamp(g, { text: q.text, font, w }, x, y, q.color || INK, '#fff'); g.globalAlpha = 1; seen.set(q.i, j); if (q.strong) said.push(q.text); boxes.set(q.i, b); n++; break; }
    }
    if (inside) titles.over({ ...kit, t, moving: busy_ }, at_);
    tags = seen; for (const i of [...boxes.keys()]) if (!seen.has(i)) boxes.delete(i);
  }
  // The idle turn: wanted or not is the reader's choice; a hand on it, a menu or the card in use, or a hidden page only hold it. It goes on by itself, easing in from
  // the angle it was left at, once nothing has moved for QUIET milliseconds.
  const QUIET = 1500, turns = () => idle && !!sc && !sc.flat && !sc.calm; let pace = 0, handled = -1e9, down = false, chosen = null, waiting = 0, flipped = -1e9;
  const inUse = () => { const f = document.activeElement; return document.hidden || !!document.querySelector('dialog[open], details.older[open], .ctx-menu') || !!f && f !== chosen && (f.matches('select, input[type=search], input[type=text]') || !!f.closest('#dock')); };
  const unheld = at => !down && !fingers.size && at - handled > QUIET && !inUse();
  const watchful = () => { waiting ||= setTimeout(() => { waiting = 0; if (!turns()) return; if (unheld(performance.now())) ask(); else watchful(); }, 200); };      // held: looks again now and then, without drawing
  const touched = () => { handled = performance.now(); pace = 0; if (turns()) watchful(); };
  const boxes = new Map(); let flowing = true;
  const ask = () => { frame ||= requestAnimationFrame(paint); };

  // ---- the hand ----
  const fingers = new Map(); let moved = 0, spread = 0, middle = null, slide = false, over = 0, press = 0, pressed = false;
  function pick(e, reach) {
    if (!sc || !now_) return null; const r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top; let best = null, far = reach;
    for (const i of sc.order) { if (there(i) < .25) continue; const s = shot(place(i, now_)), d = Math.hypot(s[0] - x, s[1] - y) - Math.min(6, L().size[i]); if (d < far) { far = d; best = i; } }
    if (best == null || far > 4) for (const [i, b] of boxes) if (x >= b[0] && x <= b[2] && y >= b[1] && y <= b[3]) return i; return best;
  }
  const caught = e => { const r = canvas.getBoundingClientRect(); if (sc?.hit) return sc.hit(e.clientX - r.left, e.clientY - r.top); return titles?.on(sc) ? titles.hit(e.clientX - r.left, e.clientY - r.top) : null; };
  const zoomBy = f => { back = null; zoom = Math.min(14, Math.max(.35, zoom * f)); };
  // Right click, long press and the menu key ask for the menu of a show; the browser's own stays away. The key means the pinned show (null).
  canvas.addEventListener('contextmenu', e => e.preventDefault());
  const menu = (e, reach) => { const c = caught(e), i = c ? c.i : pick(e, reach); if (i != null) onmenu?.(i, e.clientX, e.clientY); return i != null; };
  canvas.addEventListener('keydown', e => { if (e.key !== 'ContextMenu' && !(e.key === 'F10' && e.shiftKey)) return; e.preventDefault(); const r = canvas.getBoundingClientRect(); onmenu?.(null, r.left + W / 2, r.top + H / 2); });
  canvas.addEventListener('pointerdown', e => { touched(); back = null; spinX = spinY = 0; slide = e.shiftKey || e.button === 2; fingers.set(e.pointerId, [e.clientX, e.clientY]); canvas.setPointerCapture(e.pointerId); clearTimeout(press); pressed = false; if (fingers.size === 1 && e.pointerType !== 'mouse') press = setTimeout(() => { if (fingers.size === 1 && moved < 10) pressed = menu(e, 20); }, 500); moved = fingers.size === 1 ? 0 : 99; spread = 0; onhover?.(null); ask(); });
  canvas.addEventListener('pointermove', e => {
    const was = fingers.get(e.pointerId); if (!was) { if (e.pointerType === 'mouse' && !run && !pace) { cancelAnimationFrame(over); over = requestAnimationFrame(() => { const c = caught(e), i = c ? c.i ?? null : pick(e, 9); canvas.style.cursor = i == null && !c ? 'grab' : 'pointer'; onhover?.(i, e); }); } return; }
    const dx = e.clientX - was[0], dy = e.clientY - was[1]; fingers.set(e.pointerId, [e.clientX, e.clientY]); moved += Math.hypot(dx, dy); if (pressed) return; if (moved > 10) clearTimeout(press);
    if (fingers.size === 2) { const [a, b] = [...fingers.values()], s = Math.hypot(a[0] - b[0], a[1] - b[1]), m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; if (spread) { zoomBy(s / spread); ox += m[0] - middle[0]; oy += m[1] - middle[1]; } spread = s; middle = m; }
    else if (moved > 5) { if (slide) { ox += dx; oy += dy; } else { const f = .0075; O = spin(O, dx * f, dy * f); const w = Math.max(8, e.timeStamp - quiet) / 1000; spinX = .6 * spinX + .4 * Math.max(-7, Math.min(7, dx * f / w)); spinY = .6 * spinY + .4 * Math.max(-7, Math.min(7, dy * f / w)); } }
    quiet = e.timeStamp; touched(); ask();
  });
  const lift = e => { if (!fingers.delete(e.pointerId)) return; touched(); clearTimeout(press); spread = 0; if (e.timeStamp - quiet > 60 || still()) spinX = spinY = 0; ask(); if (e.type !== 'pointerup' || moved >= 6 || pressed) return; spinX = spinY = 0; if (e.button === 2) return menu(e, 9); const c = caught(e); if (c) { if (c.i != null) onpick(c.i); else { titles.press(c.knot); ask(); } return; } const i = pick(e, e.pointerType === 'mouse' ? 9 : 20); if (i != null) onpick(i); };
  canvas.addEventListener('pointerup', lift); canvas.addEventListener('pointercancel', lift); canvas.addEventListener('pointerleave', () => { cancelAnimationFrame(over); onhover?.(null); });
  canvas.addEventListener('wheel', e => { e.preventDefault(); touched(); if (e.shiftKey && onradius) return onradius(e.deltaY || e.deltaX); zoomBy(Math.exp(-e.deltaY * .0014)); ask(); }, { passive: false });
  const watch = new ResizeObserver(() => { W = box.clientWidth; H = box.clientHeight; canvas.width = W * devicePixelRatio; canvas.height = H * devicePixelRatio; gl.size(W * devicePixelRatio, H * devicePixelRatio); ask(); }); watch.observe(box);

  return {
    box,
    // A flat scene is seen face on and always at true distance; the turn and the choice made elsewhere come back after it.
    show(scene, at = 0) { if (!!scene.flat !== !!sc?.flat) { if (scene.flat) { held = [O, wantNear]; O = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]; near = wantNear = 1; } else if (held) { O = held[0]; near = wantNear = held[1]; } spinX = spinY = 0; } sc = scene; titles?.scene(scene); run = null; t = at; past = []; fill(); if (scene.trueS == null) near = wantNear = 0; onplay?.(t, false); ask(); },
    scene: () => sc,
    // The focus or the radius changed: the dots' strengths are worked out again, once per frame at most.
    refocus() { if (sc?.focus && !stale) { stale = true; ask(); } },
    // Runs the playhead to a place; then is called when it gets there and nothing else was started meanwhile.
    play(to, ms = 1600, then) { if (still()) ms = 1; run = { from: t, to, ms: Math.max(1, ms * Math.abs(to - t)), k: 0, then }; ask(); },
    stop() { run = null; onplay?.(t, false); }, seek(x) { run = null; t = x; onplay?.(t, false); ask(); }, playing: () => !!run, t: () => t, ask,
    idle(on) { if (on != null) { idle = on; pace = 0; handled = -1e9; flipped = performance.now(); ask(); } return idle; }, turning: () => pace > 0, free: () => unheld(performance.now()),
    // The rest of the tab says when a hand is on it (held: until let go), and when a menu has been answered.
    touched, scrolled() { if (performance.now() - flipped > 400) touched(); },      // the page settling after the toggle was pressed is not a hand
    held(on) { down = on; touched(); }, answered(f) { chosen = f; if (f) touched(); }, trails(on) { trails = on; ask(); }, near(on) { if (on != null) { wantNear = on ? 1 : 0; if (still()) near = wantNear; ask(); } return !!wantNear; }, flowing(on) { flowing = on; ask(); },
    home() { back = { zoom: 1, ox: 0, oy: 0 }; O = sc?.flat ? [[1, 0, 0], [0, 1, 0], [0, 0, 1]] : START; ask(); }, centre() { back = { zoom, ox: 0, oy: 0 }; ask(); }, zoomTo(z) { back = { zoom: z, ox: 0, oy: 0 }; ask(); },
    // The shows drawn nearest to row i, in the plane of the picture as seen now.
    around(i, n) { if (!sc || !now_) return []; const s = shot(place(i, now_)); return sc.order.filter(j => j !== i && there(j) > .25).map(j => { const q = shot(place(j, now_)); return [Math.hypot(q[0] - s[0], q[1] - s[1]), j]; }).sort((a, b) => a[0] - b[0]).slice(0, n).map(x => x[1]); },
    where: i => { const r = canvas.getBoundingClientRect(), s = shot(place(i, now_)); return { x: r.left + s[0], y: r.top + s[1] }; },
    words: () => said.slice(),      // the axis words and strong names drawn in the last frame, for checks
    speed: () => { const f = [...frames].sort((a, b) => a - b); return f.length ? 1000 / f[f.length >> 1] : 0; },
    destroy() { cancelAnimationFrame(frame); cancelAnimationFrame(over); clearTimeout(resting); clearTimeout(waiting); clearTimeout(press); sc = null; watch.disconnect(); gl.end(); box.remove(); },
  };
}
