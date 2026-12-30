// One state for the whole app, mirrored to the page address (after the #).
//
// sel   up to two pinned SHOW ids (a short id, or the Wikipedia address for shows of the wide pool); the last one is the current show. Shared by all tabs.
// who   up to two pinned people in the People tab: "character:<show>/<id>" or "maker:<id>".
// spoilers  the season the reader has seen up to. 0 hides everything that gives something away.
// filters   free for tabs. Prefix a key with the tab id if only one tab uses it.
const DEFAULTS = { tab: 'meaning', sel: [], hover: null, year: null, layer: 'whole', flat: false, spoilers: 0, who: [], filters: {} };

// Show ids may be Wikipedia addresses, and some of those hold a comma.
const list = v => (v ? v.split(',').filter(Boolean).map(x => x.replaceAll('%2C', ',')).slice(-2) : []);
const joined = l => l.map(x => x.replaceAll(',', '%2C')).join(',');

export function parse(hash) {
  const p = new URLSearchParams(hash.replace(/^#/, ''));
  const st = structuredClone(DEFAULTS);
  if (p.get('tab')) st.tab = p.get('tab');
  st.sel = list(p.get('sel'));
  st.who = list(p.get('who'));
  if (/^\d{4}$/.test(p.get('year') || '')) st.year = +p.get('year');
  if (p.get('layer')) st.layer = p.get('layer');
  st.flat = p.get('flat') === '1';
  st.spoilers = Math.max(0, parseInt(p.get('seen'), 10) || 0);
  for (const [k, v] of p) if (k.startsWith('f.')) st.filters[k.slice(2)] = v;
  return st;
}

export function format(st) {
  const p = new URLSearchParams();
  p.set('tab', st.tab);
  if (st.sel.length) p.set('sel', joined(st.sel));
  if (st.who.length) p.set('who', st.who.join(','));
  if (st.year) p.set('year', st.year);
  if (st.layer !== DEFAULTS.layer) p.set('layer', st.layer);
  if (st.flat) p.set('flat', '1');
  if (st.spoilers) p.set('seen', st.spoilers);
  for (const [k, v] of Object.entries(st.filters)) if (v != null && v !== '') p.set(`f.${k}`, v);
  return '#' + p.toString().replace(/%2C/g, ',').replace(/%2F/g, '/').replace(/%3A/g, ':');
}

export function createStore() {
  let state = parse(location.hash);
  const fns = new Set();
  // Back undoes one step: another tab, layer or pinned show, or one of these filters. Everything else replaces the address.
  // steps(['space.do']) -> stop adds a filter. What a tab sets in answer to a change (tidying up) is part of that change, not a step.
  const stepping = new Set(['wide.vs']);
  const isStep = (a, b, changed) => ['tab', 'layer', 'sel'].some(k => changed.includes(k)) || [...stepping].some(k => (a.filters[k] ?? '') !== (b.filters[k] ?? ''));
  let answering = 0;

  // Subscribers get (state, changedKeys).
  function apply(next, write, quiet = false) {
    const changed = Object.keys(DEFAULTS).filter(k => JSON.stringify(state[k]) !== JSON.stringify(next[k]));
    if (!changed.length) return;
    const step = !quiet && !answering && isStep(state, next, changed);
    state = next;
    if (write && changed.some(k => k !== 'hover')) {
      const url = format(state);
      if (step) history.pushState(null, '', url);
      else history.replaceState(null, '', url);
    }
    answering++;
    try { for (const f of [...fns]) if (fns.has(f)) f(state, changed); } finally { answering--; }
  }

  // Tabs say which values their filters may take: allow({ 'wide.by': ['', 'genre'], 'wide.year': v => /^\d{4}$/.test(v) }) -> stop.
  // Any other value, from an old or mistyped address, reads as not set and leaves the address.
  const rules = new Map();
  const fits = (k, v) => { const r = rules.get(k); return !r || (typeof r === 'function' ? r(v) : r.map(String).includes(String(v))); };
  const cleaned = st => (Object.entries(st.filters).every(([k, v]) => fits(k, v)) ? st : { ...st, filters: Object.fromEntries(Object.entries(st.filters).filter(([k, v]) => fits(k, v))) });
  function allow(more) {
    for (const [k, r] of Object.entries(more)) rules.set(k, r);
    apply(cleaned(state), true, true);
    return () => { for (const [k, r] of Object.entries(more)) if (rules.get(k) === r) rules.delete(k); };
  }

  const fromAddress = () => { const st = { ...parse(location.hash), hover: null }, ok = cleaned(st); apply(ok, false); if (ok !== st) history.replaceState(null, '', format(ok)); };
  addEventListener('popstate', fromAddress);
  addEventListener('hashchange', fromAddress);

  return {
    get: () => state,
    // filters are merged key by key; set a key to null to drop it.
    // quiet: never a step for Back.
    set(patch, { quiet = false } = {}) {
      const next = { ...state, ...patch };
      if (patch.filters) {
        next.filters = { ...state.filters, ...patch.filters };
        for (const k in next.filters) if (next.filters[k] == null) delete next.filters[k];
      }
      if (patch.sel) next.sel = [...new Set(patch.sel)].slice(-2);
      if (patch.who) next.who = [...new Set(patch.who)].slice(-2);
      apply(cleaned(next), true, quiet);
    },
    allow,
    steps(keys) { for (const k of keys) stepping.add(k); return () => { for (const k of keys) stepping.delete(k); }; },
    subscribe(fn) { fns.add(fn); return () => fns.delete(fn); },
  };
}
