import { h, tag, picker, redraw } from '../../core/dom.js';
import { evidenceFor, human } from '../../core/evidence.js';
import { yearsOf, mainPeriod, periodEvidence, roleOf, currentYear } from '../../core/lines.js';
import { showsIn, slatePicker } from '../../core/slates.js';
import './style.css';

export const meta = {
  id: 'roster', title: 'Roster', question: 'What is actually in this slate?',
  guess: 'A plain sortable grid already answers most questions; every other tab has to beat it.',
  status: 'sketch', verdict: null, covers: ['show'],
};

// Each column: value to sort and print, and the evidence behind it.
function columns(data, year) {
  const field = (key, label, path = key, print) => ({ key, label, get: x => path.split('.').reduce((o, k) => o?.[k], x), ev: x => evidenceFor(x, path), print });
  const feel = (key, label) => ({ key, label, get: x => mainPeriod(data, x.id, year)?.[key], ev: x => { const p = mainPeriod(data, x.id, year); return p && periodEvidence(data.feelings[x.id], p, key); } });
  return [
    { ...field('years', 'Years', 'first_release'), print: x => yearsOf(data, x.id) },
    field('platform', 'Platform'),
    { ...field('status', 'Status', 'status_kind'), print: x => x.status },
    field('seasons', 'Seasons'), field('episodes', 'Episodes'),
    { key: 'role', label: `Role ${year}`, get: x => { const r = roleOf(data, x.id, year); return r && (human(r.primary) || 'none'); },
      ev: x => { const m = roleOf(data, x.id, year)?.matched?.[0]; return { tag: 'calculated', method: m ? m.rule : 'No rule matched.' }; } },
    feel('lead', 'Lead feeling'), feel('counter', 'Counter feeling'),
    field('size', 'Size', 'scores.size'), field('strange', 'Strange', 'scores.strange'), field('repeatable', 'Repeatable', 'scores.repeatable'),
    { ...field('bets', 'Bets'), get: x => x.bets?.join(', ') },
    field('genre', 'Genre', 'layers.genre'),
    { ...field('studios', 'Studios'), get: x => x.studios?.join(', ') },
  ];
}

export function mount(el, ctx) {
  const { data, store, tooltip } = ctx;
  function draw() {
    const st = store.get(), f = st.filters, cols = [{ key: 'title', label: 'Title', get: x => x.title, ev: x => evidenceFor(x, 'title') }, ...columns(data, currentYear(data, st))];
    const [key, dir] = (f['roster.sort'] || 'title.up').split('.');
    const col = cols.find(c => c.key === key) || cols[0], sign = dir === 'down' ? -1 : 1;
    const shows = showsIn(data, f.slate).map(id => data.shows[id]).filter(x => !f.status || x.status_kind === f.status);
    shows.sort((a, b) => {
      const [x, y] = [col.get(a), col.get(b)];
      if (x == null || y == null) return (x == null) - (y == null) || a.title.localeCompare(b.title); // empty last, both ways
      return sign * (typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y))) || a.title.localeCompare(b.title);
    });
    const withTags = f['roster.tags'] === '1';
    const cell = (c, x) => {
      const v = c.get(x);
      return v == null || v === '' ? h('td', { class: 'empty' }, '–')
        : h('td', { class: typeof v === 'number' ? 'num' : null }, c.print ? c.print(x) : v, withTags ? [' ', tag(c.ev(x))] : null);
    };
    redraw(el,
      h('div', { class: 'controls' }, slatePicker(ctx),
        picker('Status', [['', 'any'], ...['running', 'ended', 'cancelled', 'limited'].map(v => [v, v])], f.status || '', v => store.set({ filters: { status: v || null } })),
        h('label', {}, h('input', { type: 'checkbox', 'data-k': 'tags', checked: withTags, onchange: e => store.set({ filters: { 'roster.tags': e.target.checked ? '1' : null } }) }), ' Tag every value'),
        h('span', { class: 'muted' }, `${shows.length} shows. Tap a title to pick it, a heading to sort.`)),
      h('div', { class: 'scroll' }, h('table', { class: 'roster' },
        h('thead', {}, h('tr', {}, cols.map(c => h('th', { scope: 'col', 'aria-sort': c === col ? (sign > 0 ? 'ascending' : 'descending') : null },
          h('button', { type: 'button', 'data-k': `sort-${c.key}`, onclick: () => store.set({ filters: { 'roster.sort': `${c.key}.${c === col && sign > 0 ? 'down' : 'up'}` } }) },
            c.label, c === col ? (sign > 0 ? ' ↑' : ' ↓') : ''))))),
        h('tbody', {}, shows.map(x => h('tr', { class: st.sel.includes(x.id) ? 'on' : null },
          h('th', { scope: 'row' }, tooltip.bind(h('button', { type: 'button', 'data-k': x.id, 'data-show': x.id, 'aria-pressed': String(st.sel.includes(x.id)) }, x.title), 'show', x.id),
            withTags ? [' ', tag(evidenceFor(x, 'title'))] : null),
          cols.slice(1).map(c => cell(c, x))))))));
  }
  draw();
  el.querySelector('tr.on')?.scrollIntoView({ block: 'nearest' });
  return store.subscribe((st, changed) => { if (changed.some(k => ['sel', 'filters', 'year'].includes(k))) draw(); });
}
