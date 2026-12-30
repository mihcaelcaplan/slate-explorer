// Groups of shows the reader keeps: a border region, a group of the map, a neighbourhood, whatever was computed. One kind of thing, however it was made:
//   { id, name, color, shows: [pool ids], made: { from, lines: [text], view, take, at }, guest }
// Members are fixed when a group is kept, so it means the same in every layer and picture. Kept on this device; those in use also travel in the address.
import { crossings } from '../../lib3d/themes.js';

const KEY = 'slate-explorer.groups', COLORS = ['#b45309', '#6d28d9', '#0f766e', '#be185d', '#1d4ed8', '#4d7c0f', '#92400e', '#475569'], MOST = 6000;      // characters of groups an address may carry
const B = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';
const text64 = b => { let s = ''; for (let i = 0; i < b.length; i += 3) { const n = b[i] << 16 | (b[i + 1] || 0) << 8 | (b[i + 2] || 0); s += B[n >> 18] + B[n >> 12 & 63] + (i + 1 < b.length ? B[n >> 6 & 63] : '') + (i + 2 < b.length ? B[n & 63] : ''); } return s; };
const from64 = s => { const out = []; let n = 0, k = 0; for (const c of s) { const v = B.indexOf(c); if (v < 0) throw new Error('not readable'); n = n << 6 | v; k += 6; if (k >= 8) { k -= 8; out.push(n >> k & 255); n &= (1 << k) - 1; } } return out; };

// Rows as text: the gaps between them, or one bit per show, whichever is shorter. order: a number that stands for the pool's order of shows.
export function pack(rows, n) {
  const l = [...rows].sort((a, b) => a - b), gaps = []; let last = -1; for (const i of l) { let d = i - last - 1; last = i; while (d > 127) { gaps.push(d & 127 | 128); d >>= 7; } gaps.push(d); }
  const bits = new Uint8Array(Math.ceil(n / 8)); for (const i of l) bits[i >> 3] |= 1 << (i & 7); return gaps.length <= bits.length ? `d${text64(gaps)}` : `b${text64(bits)}`;
}
export function unpack(s, n) {
  const b = from64(s.slice(1)), out = []; if (s[0] === 'b') { for (let i = 0; i < n; i++) if (b[i >> 3] >> (i & 7) & 1) out.push(i); return out; }
  let i = -1, d = 0, k = 0; for (const x of b) { d |= (x & 127) << k; if (x & 128) k += 7; else { i += d + 1; if (i < n) out.push(i); d = k = 0; } } return out;
}
export const signature = shows => { let a = 0x811c9dc5; for (const x of shows) for (let i = 0; i < x.id.length; i++) a = Math.imul(a ^ x.id.charCodeAt(i), 0x01000193) >>> 0; return a.toString(36); };

// A group from storage, a file or an address is taken only in this shape; anything else in it is dropped.
const say = (x, n) => (typeof x === 'string' ? x.slice(0, n) : ''), plain = o => (o && typeof o === 'object' && !Array.isArray(o) ? o : null);
export function clean(g) {
  if (!plain(g) || !/^[a-z0-9]{3,12}$/.test(g.id) || !say(g.name, 80) || !Array.isArray(g.shows)) return null; const m = plain(g.made) || {}, v = plain(m.view), t = plain(m.take);
  return { id: g.id, name: say(g.name, 80), color: /^#[0-9a-f]{6}$/i.test(g.color) ? g.color : COLORS[0], shows: g.shows.filter(x => typeof x === 'string').slice(0, 20000), made: { from: say(m.from, 60) || 'group', lines: (Array.isArray(m.lines) ? m.lines : []).filter(x => typeof x === 'string').slice(0, 12).map(x => x.slice(0, 400)), at: say(m.at, 30),
    ...(v && t && typeof t.t === 'string' ? { take: t, view: { layer: say(v.layer, 40), flat: !!v.flat, sel: (Array.isArray(v.sel) ? v.sel : []).filter(x => typeof x === 'string').slice(0, 2), filters: Object.fromEntries(Object.entries(plain(v.filters) || {}).filter(([k, x]) => /^[a-z0-9]{1,8}$/.test(k) && typeof x === 'string')) } } : {}) } };
}
const read = () => { try { const l = JSON.parse(localStorage.getItem(KEY)); return Array.isArray(l) ? l.map(clean).filter(Boolean) : []; } catch { return []; } };
// For the notes file, from whichever tab is open: the groups of this device, and groups from a file added to them.
export const carried = { get: read, set(list) { const own = read(), had = new Set(own.map(g => g.id)); try { localStorage.setItem(KEY, JSON.stringify([...own, ...(Array.isArray(list) ? list : []).map(clean).filter(g => g && !had.has(g.id) && had.add(g.id))])); } catch { return; } dispatchEvent(new Event(KEY)); } };

export function createGroups({ shows, index, changed }) {
  const order = signature(shows), sets = new WeakMap(); let own = read(), guests = [], stored = true, version = 0;
  const save = () => { version++; try { localStorage.setItem(KEY, JSON.stringify(own)); stored = true; } catch { stored = false; } };      // a sandboxed page keeps them for this visit only
  const heard = e => { if (e.type === KEY || e.key === KEY) { own = read(); guests = guests.filter(g => !own.some(x => x.id === g.id)); version++; changed(); } }; addEventListener('storage', heard); addEventListener(KEY, heard);
  const all = () => [...own, ...guests], find = id => all().find(g => g.id === id), rows = g => { if (!sets.has(g)) sets.set(g, new Set(g.shows.map(id => index.get(id)).filter(i => i != null))); return sets.get(g); };
  const fresh = name => { const used = new Set(all().map(g => g.name)); if (!used.has(name)) return name; let n = 2; while (used.has(`${name} ${n}`)) n++; return `${name} ${n}`; };
  const swap = (id, change) => { const f = l => l.map(g => (g.id === id ? { ...g, ...change } : g)); own = f(own); guests = f(guests); save(); };
  return {
    all, find, rows, version: () => version, stored: () => stored,
    keep(name, members, made) { const used = all().map(g => g.color), g = { id: Array.from(crypto.getRandomValues(new Uint8Array(5)), x => (x % 36).toString(36)).join(''), name: fresh(name), color: COLORS.find(c => !used.includes(c)) || COLORS[all().length % COLORS.length], shows: [...members].map(i => shows[i].id), made: { ...made, at: new Date().toISOString() } }; own.push(g); save(); return g; },
    rename(id, name) { if (name.trim()) swap(id, { name: name.trim().slice(0, 80) }); }, change: (id, members, made) => swap(id, { shows: [...members].map(i => shows[i].id), made }), drop(id) { own = own.filter(g => g.id !== id); guests = guests.filter(g => g.id !== id); save(); },
    adopt(id) { const g = guests.find(x => x.id === id); if (g) { guests = guests.filter(x => x !== g); own.push({ ...g, guest: undefined }); save(); } },
    // ---- the address ----
    // -> { text, left: ids that did not fit }
    write(ids) { let text = '', left = []; for (const id of ids) { const g = find(id); if (!g) continue; const s = [g.id, g.color.slice(1), order, pack(rows(g), shows.length), text64([...new TextEncoder().encode(g.name)]), text64([...new TextEncoder().encode(g.made?.from || '')])].join('.'); if (text.length + s.length > MOST) left.push(id); else text += (text ? '*' : '') + s; } return { text, left }; },
    // Groups of an address that are not on this device come in as guests. -> how many could not be read, being made on another set of shows.
    read(text) { let lost = 0; for (const s of text.split('*').filter(Boolean)) { try { const [id, color, o, members, name, from] = s.split('.'), text_ = x => new TextDecoder().decode(new Uint8Array(from64(x || ''))); if (find(id)) continue; if (o !== order || !/^[0-9a-f]{6}$/.test(color)) { lost++; continue; } const g = clean({ id, name: text_(name) || 'a group', color: `#${color}`, shows: unpack(members, shows.length).map(i => shows[i].id), made: { from: text_(from), lines: ['It came with the address.'] } }); if (g) { guests.push({ ...g, guest: true }); version++; } } catch { lost++; } } return lost; },
    stop() { removeEventListener('storage', heard); removeEventListener(KEY, heard); },
  };
}

// A soft line round each group, wherever its shows crowd: the edge is where the crowd is as thick as at five in six of its shows. items: [{ id, name, color, rows }]
export function outlines(items, tone = c => c) {
  const CELL = 8;
  return (g, { W, H, zoom, X, Y, visible }) => {
    const w = Math.ceil(W / CELL) + 9, h = Math.ceil(H / CELL) + 9, r = Math.max(1, Math.round(Math.min(W, H) * .028 * zoom ** .8 / CELL)), names = [];
    for (const q of items) {
      let v = new Float32Array(w * h), t = v.slice(); const live = [...q.rows].filter(visible), cell = i => (Math.round(Y[i] / CELL) + 4) * w + Math.round(X[i] / CELL) + 4; for (const i of live) v[cell(i)]++; if (live.length < 3) continue;
      for (let p = 0; p < 3; p++) for (const [step, len, lines, jump] of [[1, w, h, w], [w, h, w, 1]]) { for (let l = 0; l < lines; l++) { const o = l * jump; let sum = 0; for (let k = -r; k < len; k++) { if (k + r < len) sum += v[o + (k + r) * step]; if (k - r - 1 >= 0) sum -= v[o + (k - r - 1) * step]; if (k >= 0) t[o + k * step] = sum / (2 * r + 1); } } [v, t] = [t, v]; }
      const at = live.map(i => v[cell(i)]).sort((a, b) => b - a), p = crossings(v, w, h, at[Math.floor(at.length * .83)] * .96); g.strokeStyle = tone(q.color); g.lineWidth = 2.4; g.lineJoin = 'round'; g.beginPath(); for (let k = 0; k < p.length; k += 2) { g.moveTo((p[k][0] - 4) * CELL, (p[k][1] - 4) * CELL); g.lineTo((p[k + 1][0] - 4) * CELL, (p[k + 1][1] - 4) * CELL); } g.stroke();
      let top = 1e9, x = W / 2; for (const c of p) { const y = (c[1] - 4) * CELL; if (y < top && y > 14) { top = y; x = (c[0] - 4) * CELL; } } let y = top < 1e9 ? top - 11 : 20; while (names.some(n => Math.abs(n.x - x) < 170 && Math.abs(n.y - y) < 20)) y += 20; names.push({ text: q.name, x, y, color: q.color, px: 14, node: ['mine', q.id] });
    }
    return names;
  };
}
