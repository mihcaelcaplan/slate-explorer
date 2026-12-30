// One show's neighbours change from layer A to layer B, drawn so that it reads without the text. The picture is flat and polar: how far a dot stands from the pinned show
// is its true distance (stretched, order kept), so inside the ring means inside the radius, in both layers and all the way between. Only the direction is a projection:
// how a neighbour differs from the average neighbour. The groups take turns: leavers go out, stayers settle, arrivals come in. Titles find their places at the two
// ends only and ride with their dots in between.
import { measure, stamp } from '../../lib3d/labels.js';
import { KEEP, RANK, rgb } from './spaces.js';
import { ease, pca } from './maths.js';
import { lay } from './two.js';

const FONT = 'system-ui, sans-serif', GREY = '#8b98ad', clamp = x => Math.max(0, Math.min(1, x)), part = (t, from, to) => ease(clamp((t - from) / (to - from))), lerp = (a, b, s) => a + (b - a) * s;
const LEAVE = [.1, .4, .03], STAY = [.42, .62], COME = [.56, .88, .05];      // when each group moves; the third number spreads its members out, one after another
const blend = (a, b, s) => { const p = rgb(a), q = rgb(b); return `rgb(${[0, 1, 2].map(k => Math.round(lerp(p[k], q[k], s))).join()})`; };

export function morphScene(lab, A, B, i, a, b) {      // a, b: titles.state of each layer: members nearest first, knots, radius
  const inA = a.members.map(m => m.i), inB = b.members.map(m => m.i), stay = inA.filter(j => b.at.has(j)), leave = inA.filter(j => !b.at.has(j)), come = inB.filter(j => !a.at.has(j)), here = [...new Set([...inA, ...inB])], fit = here.filter(j => A.has[j] && B.has[j]);
  const mean = (S, rows) => { const m = new Float64Array(S.dims); for (const j of rows) { const v = S.vec(j); for (let k = 0; k < m.length; k++) m[k] += v[k] / rows.length; } return m; }, dirs = (S, rows) => { const d = pca(rows.map(S.vec), Math.min(12, rows.length - 1), 30).dirs; for (const x of S.main) { if (d.length >= 12) break; d.push(x); } return d; };
  const L = lay(A, B, dirs(A, fit), dirs(B, fit), mean(A, inA), mean(B, inB), fit), na = A.near(i), nb = B.near(i), far = na.order.length - 1;
  const stretch = (n, R) => { const d1 = n.dist[n.order[0]], d9 = n.dist[n.order[Math.floor(far * .97)]] || 1.4; return d => (d <= R ? .36 + .58 * (d - d1) / Math.max(1e-6, R - d1) : 1.13 + .72 * (d - R) / Math.max(1e-6, d9 - R)); }, ga = stretch(na, a.R), gb = stretch(nb, b.R);
  const rA = na.dist.map(ga), rB = nb.dist.map(gb), member = new Set(here), narrow = lab.stage.box.clientWidth < 500, ring = narrow ? .74 : .66, size = new Float32Array(lab.n).fill(1.6), cloud = t => part(t, LEAVE[0], COME[1] + COME[2]);
  const group = new Map([...stay.map((j, n) => [j, ['stay', n]]), ...leave.map((j, n) => [j, ['leave', n]]), ...come.map((j, n) => [j, ['come', n]])]);
  const own = (j, t) => { const [g, n] = group.get(j); if (g === 'stay') return part(t, ...STAY); const [f, e, w] = g === 'leave' ? LEAVE : COME, o = w * n / Math.max(1, (g === 'leave' ? leave : come).length - 1); return part(t, f + o, e + o); };

  // ---- the two ends: where dots and titles stand ----
  let ends0 = new Map(), ends = [null, null], key = '', when = 0, placed = [];
  const angle = (kit, j, w) => { if (!(w ? B : A).has[j]) return null; const v = kit.turned(L.spot(j, w)); return Math.atan2(v[1], v[0]); };
  // Members stand by knot: each knot has a stretch of the circle, in the order in which the knots lie in the projection, and its members are spread evenly over it.
  // Then the whole circle is turned to where the shows lie on average (first end) or to where the stayers already are (second end).
  function spots(kit, w) {
    const S = w ? b : a, raw = new Map((w ? inB : inA).map(j => [j, angle(kit, j, w)])), round = l => Math.atan2(l.reduce((s, x) => s + Math.sin(x), 0), l.reduce((s, x) => s + Math.cos(x), 0)), off = (x, y) => Math.atan2(Math.sin(x - y), Math.cos(x - y));
    const sets = [...S.groups.map(G => G.rows), ...S.loose.map(j => [j])].map(l => ({ l, mid: round(l.map(j => raw.get(j))) })).sort((p, q) => p.mid - q.mid), gap = .9, step = 2 * Math.PI / (raw.size + gap * sets.length), at = new Map(); let x = 0;
    for (const { l, mid } of sets) { [...l].sort((p, q) => off(raw.get(p), mid) - off(raw.get(q), mid)).forEach(j => { at.set(j, x); x += step; }); x += gap * step; }
    const held = w ? stay.filter(j => ends0.has(j)) : [], turn = held.length ? round(held.map(j => ends0.get(j) - at.get(j))) : round([...at].map(([j, t]) => raw.get(j) - t)); for (const [j, t] of at) at.set(j, t + turn); if (!w) ends0 = at; return at;
  }
  function layout(kit, w) {
    const { g, W, H } = kit, at = spots(kit, w), RP = kit.R * ring, c = kit.shot([0, 0, 0]), r = w ? rB : rA, S = w ? b : a, rows = w ? inB : inA, xy = j => [c[0] + Math.cos(at.get(j)) * r[j] * RP, c[1] - Math.sin(at.get(j)) * r[j] * RP], dots = rows.map(j => [j, xy(j)]), titles = new Map(), pills = [];
    const nameW = measure(g, `700 15px ${FONT}`, lab.name(i)), taken = [[c[0] - nameW / 2 - 6, c[1] + 10, c[0] + nameW / 2 + 6, c[1] + 32], [c[0] - 13, c[1] - 13, c[0] + 13, c[1] + 13], narrow ? [0, 0, W, 24] : [0, 0, 150, 72]];
    const hit = (p, q) => p[0] < q[2] && p[2] > q[0] && p[1] < q[3] && p[3] > q[1], cost = (box, own) => { if (box[0] < 2 || box[1] < 2 || box[2] > W - 2 || box[3] > H - 2 || taken.some(q => hit(box, q))) return Infinity; let n = 0; for (const [j, p] of dots) if (j !== own && p[0] > box[0] - 5 && p[0] < box[2] + 5 && p[1] > box[1] - 4 && p[1] < box[3] + 4) n += 30; return n; };
    const choose = (list, own) => { let best = null, low = 200; for (const [box, d, x] of list) { const v = cost(box, own) + d; if (v < low) { low = v; best = [box, x]; } } if (best) taken.push(best[0]); return best?.[1]; };
    const most = narrow ? 13 : 34, order = [...rows].sort((p, q) => (group.get(q)[0] === 'stay') - (group.get(p)[0] === 'stay') || S.at.get(p) - S.at.get(q)).slice(0, most);
    for (const j of order) {
      const kind = group.get(j)[0], font = `${kind === 'stay' ? 700 : 500} ${narrow ? 12 : 13}px ${FONT}`, text = lab.titles.name(j), tw = measure(g, font, text), [x, y] = xy(j), th = at.get(j), list = [];
      const add = (dx, dy, d) => list.push([[x + dx - 2, y + dy - 8, x + dx + tw + 2, y + dy + 8], d, [dx, dy]]), right = Math.cos(th) >= 0;
      add(9, 0, right ? 0 : 6); add(-9 - tw, 0, right ? 6 : 0); add(-tw / 2, -15, 7); add(-tw / 2, 15, 7);
      for (const d of [20, 34, 48, 64, 82, 104]) for (const o of [0, .35, -.35, .7, -.7, 1.1, -1.1]) { const ux = Math.cos(th + o) * d * 1.2, uy = -Math.sin(th + o) * d; add(ux > 4 ? ux : ux < -4 ? ux - tw : -tw / 2, uy, 8 + d * .8 + 14 * Math.abs(o)); }
      const got = choose(list, j); if (got) titles.set(j, { text, font, w: tw, dx: got[0], dy: got[1] });
    }
    for (const G of S.groups) {      // the knots' names, small and grey, where there is room outside the ring
      if (!G.said.length || G.rows.length < 3 || pills.some(p => p.text === G.text) || narrow && pills.length > 2) continue; let sx = 0, sy = 0; for (const j of G.rows) { sx += Math.cos(at.get(j)); sy += Math.sin(at.get(j)); } const th = Math.atan2(sy, sx), font = `600 ${narrow ? 11 : 12}px ${FONT}`, tw = measure(g, font, G.text) + 14, list = [];
      for (const f of [1.12, 1.3, 1.5, 1.7]) for (const o of [0, .15, -.15, .3, -.3, .5, -.5]) { const x = c[0] + Math.cos(th + o) * f * RP, y = c[1] - Math.sin(th + o) * f * RP, l = Math.cos(th + o) < -.3 ? x - tw : Math.cos(th + o) > .3 ? x : x - tw / 2; list.push([[l, y - 11, l + tw, y + 11], f * 20 + 30 * Math.abs(o), [l - c[0], y - c[1]]]); }
      const got = choose(list, null); if (got) pills.push({ G, text: G.text, font, w: tw, dx: got[0], dy: got[1] });
    }
    return { at, titles, pills, knots: S.groups.filter(G => G.rows.length > 2), S };
  }

  function draw(kit, t, now) {
    const { g, W, H } = kit, RP = kit.R * ring, c = kit.shot([0, 0, 0]), k = [W, H, RP.toFixed(1), c[0].toFixed(1), c[1].toFixed(1), ...kit.turned([1, 0, 0]).map(x => x.toFixed(3)), ...kit.turned([0, 1, 0]).map(x => x.toFixed(3))].join(); if (k !== key && now - when > 90) { ends = [layout(kit, 0), layout(kit, 1)]; key = k; when = now; } else if (k !== key) lab.stage.ask();
    placed = []; const early = 1 - clamp(t / .09), late = clamp((t - .93) / .07), phase = t < LEAVE[0] ? 0 : t < STAY[0] + .04 ? 1 : t < COME[0] ? 2 : t < .94 ? 3 : 4;
    g.globalAlpha = 1; g.fillStyle = 'rgba(25,25,25,.035)'; g.strokeStyle = 'rgba(25,25,25,.5)'; g.lineWidth = 1.5; g.beginPath(); g.arc(c[0], c[1], RP, 0, 7); g.fill(); g.stroke();
    const where = new Map();
    for (const j of here) {      // out along its own spoke first, in along its new spoke last
      const s = own(j, t), [kind] = group.get(j); let p = ends[0].at.get(j), q = ends[1].at.get(j); if (p == null) p = A.has[j] ? angle(kit, j, 0) : q; if (q == null) q = B.has[j] ? angle(kit, j, 1) : p;
      let d = q - p; d -= 2 * Math.PI * Math.round(d / (2 * Math.PI)); const r = lerp(A.has[j] ? rA[j] : 1.9, B.has[j] ? rB[j] : 1.9, s), e = kind === 'leave' ? s * s * s : kind === 'come' ? 1 - (1 - s) ** 3 : s, th = p + d * e; where.set(j, { x: c[0] + Math.cos(th) * r * RP, y: c[1] - Math.sin(th) * r * RP, s, kind });
    }
    for (const [E, alpha] of [[ends[0], early], [ends[1], late]]) if (alpha > .02) for (const G of E.knots) {      // a knot is a stretch of the ring, shown only while everything stands still
      const th = G.rows.map(j => E.at.get(j)), lo = Math.min(...th), hi = Math.max(...th); g.strokeStyle = '#4b5563'; g.lineCap = 'round'; g.lineWidth = 5; g.globalAlpha = .55 * alpha; g.beginPath(); g.arc(c[0], c[1], RP + 5, -hi - .04, -lo + .04); g.stroke();
    }
    g.globalAlpha = 1; const names = [];
    for (const j of [...leave, ...come, ...stay]) {
      const o = where.get(j), { s, kind } = o, shown = kind === 'stay' ? 1 : kind === 'leave' ? 1 - s : s, color = kind === 'stay' ? KEEP.stay : blend(KEEP[kind], GREY, 1 - shown), r = kind === 'stay' ? 6.5 : lerp(1.8, 5, shown);
      if (kind === 'stay') { g.globalAlpha = .55; g.strokeStyle = color; g.lineWidth = 2; g.beginPath(); g.moveTo(c[0], c[1]); g.lineTo(o.x, o.y); g.stroke(); }
      g.globalAlpha = lerp(.4, 1, shown); g.fillStyle = color; g.beginPath(); g.arc(o.x, o.y, r, 0, 7); g.fill();
      if (kind === 'leave' && shown > .05) { g.globalAlpha = shown; g.fillStyle = '#fff'; g.beginPath(); g.arc(o.x, o.y, r * .5, 0, 7); g.fill(); }      // leavers are hollow, so that colour is not the only sign
      const from = ends[0].titles.get(j), to = ends[1].titles.get(j), T = kind === 'leave' ? from : kind === 'come' ? to : from || to; if (!T) continue;
      const seen = kind === 'stay' ? (from && to ? 1 : from ? 1 - s : s) : kind === 'leave' ? 1 - clamp((s - .2) / .45) : clamp((s - .6) / .35); if (seen < .03) continue; const dx = kind === 'stay' && from && to ? lerp(from.dx, to.dx, s) : T.dx, dy = kind === 'stay' && from && to ? lerp(from.dy, to.dy, s) : T.dy; names.push({ j, T, o, dx, dy, seen, color, grow: kind === 'come' ? lerp(.7, 1, seen) : kind === 'leave' ? lerp(.85, 1, seen) : 1 });
    }
    for (const n of names) {
      const x = n.o.x + n.dx * n.grow, y = n.o.y + n.dy * n.grow, w = n.T.w * n.grow; if (Math.hypot(n.dx > 0 ? n.dx : n.dx + n.T.w < 0 ? n.dx + n.T.w : 0, n.dy) > 17) { g.globalAlpha = .5 * n.seen; g.strokeStyle = n.color; g.lineWidth = 1; g.beginPath(); g.moveTo(n.o.x, n.o.y); g.lineTo(x > n.o.x ? x - 1 : x + w < n.o.x ? x + w + 1 : n.o.x, y); g.stroke(); }
      g.globalAlpha = n.seen; g.save(); g.translate(x, y); g.scale(n.grow, n.grow); stamp(g, { text: n.T.text, font: n.T.font, w: n.T.w }, 0, 0, KEEP[n.o.kind], '#fff'); g.restore(); if (n.seen > .5) placed.push({ i: n.j, box: [x - 2, y - 8, x + w + 2, y + 8] });
    }
    for (const [E, alpha] of [[ends[0], early], [ends[1], late]]) if (alpha > .02) for (const p of E.pills) { const x = c[0] + p.dx, y = c[1] + p.dy; g.globalAlpha = alpha; g.fillStyle = 'rgba(255,255,255,.92)'; g.strokeStyle = GREY; g.lineWidth = 1; g.beginPath(); g.roundRect(x, y - 10, p.w, 20, 10); g.fill(); g.stroke(); g.font = p.font; g.textBaseline = 'middle'; g.textAlign = 'left'; g.fillStyle = '#4b5563'; g.fillText(p.text, x + 7, y + .5); if (alpha > .6) placed.push({ knot: p.G, box: [x, y - 11, x + p.w, y + 11] }); }
    g.globalAlpha = 1; g.fillStyle = RANK.pin; g.beginPath(); g.arc(c[0], c[1], 8, 0, 7); g.fill(); g.strokeStyle = RANK.pin; g.lineWidth = 2; g.beginPath(); g.arc(c[0], c[1], 12, 0, 7); g.stroke(); const pf = `700 15px ${FONT}`; stamp(g, { text: lab.name(i), font: pf, w: measure(g, pf, lab.name(i)) }, c[0] - measure(g, pf, lab.name(i)) / 2, c[1] + 22, RANK.pin, '#fff');
    // The key, in the picture: the group whose turn it is stands out.
    let x = 10, y = narrow ? 13 : 16; for (const [kind, n, word, on] of [['stay', stay.length, stay.length === 1 ? 'stays' : 'stay', phase === 2], ['leave', leave.length, leave.length === 1 ? 'leaves' : 'leave', phase === 1], ['come', come.length, come.length === 1 ? 'arrives' : 'arrive', phase === 3]]) {
      const all = phase === 0 ? kind !== 'come' : phase === 4 ? kind !== 'leave' : on, font = `${on ? 800 : 600} ${narrow ? 12.5 : 14}px ${FONT}`, text = `${n} ${word}`, w = measure(g, font, text); g.globalAlpha = all ? 1 : .35; g.fillStyle = KEEP[kind]; g.beginPath(); g.arc(x + 5, y, 5, 0, 7); g.fill(); if (kind === 'leave') { g.fillStyle = '#fff'; g.beginPath(); g.arc(x + 5, y, 2.4, 0, 7); g.fill(); } stamp(g, { text, font, w }, x + 15, y, KEEP[kind], '#fff'); if (narrow) x += w + 32; else y += 20;
    }
    g.globalAlpha = 1;
  }

  return {
    sets: { stay, leave, come }, scene: {
      flat: true, focus: [[na.rank, () => inA.length], [nb.rank, () => inB.length]], order: A.rows.filter(j => B.has[j] && j !== i && !member.has(j)), trueS: ring, load: { P: L.P, Q: L.Q, size, streak: new Float32Array(lab.n).fill(.12), color: () => rgb(RANK.rest, .9), dist: [rA, rB], has: [A.has, B.has] },
      at: t => { const s = cloud(t); return { ...L.at(s), S: ring, mix: s }; }, marks: draw,
      hit: (x, y) => { for (const p of [...placed].reverse()) if (x >= p.box[0] - 2 && x <= p.box[2] + 2 && y >= p.box[1] - 3 && y <= p.box[3] + 3) return p; return null; },
    },
  };
}
