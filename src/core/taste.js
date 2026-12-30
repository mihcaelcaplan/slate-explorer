// Which shows the reader likes, and which they have only seen. Kept in this browser; the notes export carries both.
// Ids are Wikipedia addresses, so a mark means the same show on every tab. A short id ("succession") is accepted and turned
// into the address once the pool has loaded (settle).
//
//   ctx.taste.has(id)  toggle(id)  list()  subscribe(fn) -> stop      liked shows
//   ctx.taste.seen.has(id)  toggle(id)  list()                        seen, not liked
const KEY = 'slate-explorer.taste';
const KINDS = ['liked', 'seen'];

export function createTaste() {
  let short = new Map(); // short id -> address
  const canon = id => short.get(id) || id;
  const fns = new Set();
  const read = () => {
    let v = null;
    try { v = JSON.parse(localStorage.getItem(KEY)); } catch { /* unreadable: start empty */ }
    return Object.fromEntries(KINDS.map(k => [k, Array.isArray(v?.[k]) ? v[k].filter(x => typeof x?.id === 'string') : []]));
  };
  let marks = read();
  const tell = () => { for (const f of [...fns]) f(); };
  function write(next) {
    marks = next;
    try { localStorage.setItem(KEY, JSON.stringify(marks)); } catch { /* private window: lasts until the page closes */ }
    tell();
  }
  addEventListener('storage', e => { if (e.key === KEY) { marks = read(); tell(); } }); // marked in another window

  const api = kind => ({
    has: id => marks[kind].some(x => x.id === canon(id)),
    // A show is liked, or only seen, or neither.
    toggle(id) {
      id = canon(id);
      const on = !marks[kind].some(x => x.id === id);
      const next = Object.fromEntries(KINDS.map(k => [k, marks[k].filter(x => x.id !== id)]));
      if (on) next[kind].push({ id, at: new Date().toISOString() });
      write(next);
      return on;
    },
    list: () => marks[kind].map(x => x.id),
  });
  return {
    ...api('liked'), seen: api('seen'),
    marks: () => structuredClone(marks),
    // Marks from an exported file, added to those here. A show already marked keeps the mark it has. Returns how many were new.
    merge(file) {
      const next = structuredClone(marks), had = new Set(KINDS.flatMap(k => next[k].map(x => x.id))); let n = 0;
      for (const k of KINDS) for (const x of Array.isArray(file?.[k]) ? file[k] : []) {
        const id = typeof x?.id === 'string' && x.id ? canon(x.id) : null;
        if (!id || had.has(id)) continue;
        had.add(id); next[k].push({ id, at: typeof x.at === 'string' ? x.at : new Date().toISOString() }); n++;
      }
      if (n) write(next);
      return n;
    },
    subscribe(fn) { fns.add(fn); return () => fns.delete(fn); },
    settle(map) {
      short = map;
      const next = Object.fromEntries(KINDS.map(k => [k, marks[k].map(x => ({ ...x, id: canon(x.id) })).filter((x, i, l) => l.findIndex(y => y.id === x.id) === i)]));
      if (JSON.stringify(next) !== JSON.stringify(marks)) write(next);
    },
  };
}
