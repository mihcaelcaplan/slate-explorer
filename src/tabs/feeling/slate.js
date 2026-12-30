// The spread across a slate, in counts.
import { h, tag, redraw } from '../../core/dom.js';
import { ELEMENTS } from '../../core/evidence.js';
import { showsIn, slatePicker } from '../../core/slates.js';
import { spread } from './spread.js';

export function mount(el, ctx) {
  const { data, store } = ctx;

  function slates(st) {
    const cols = data.meta.rosters.map(r => ({ name: r.name, ...spread(data, r.shows) }));
    const v = st.filters.slate;
    if (v && !v.startsWith('roster:')) cols.push({ name: v.slice(v.indexOf(':') + 1), ...spread(data, showsIn(data, v)) });
    const title = id => data.shows[id].title;
    const calc = method => tag({ tag: 'calculated', method });
    const block = (head, method, body) => [h('h3', {}, head, ' ', calc(method)), h('div', { class: 'cols' }, cols.map((c, i) => h('div', {}, h('h4', {}, h('i', { class: `swatch c${i}` }), `${c.name} `, h('span', { class: 'muted' }, `${c.n} shows`)), body(c))))];
    const counts = l => (l.length ? h('ul', {}, l.map(([k, ids]) => h('li', {}, `${k}: ${ids.length} `, h('span', { class: 'muted' }, `(${ids.map(title).join(', ')})`)))) : h('p', { class: 'muted' }, 'None.'));
    return [
      h('h2', {}, 'The spread across a slate'),
      h('h3', {}, 'Which feelings it keeps offering ', calc('Share of the slate’s scored shows where the element reaches 2 or 3 in any season. The scores are judged.')),
      h('div', { class: 'legend' }, cols.map((c, i) => h('span', {}, h('i', { class: `swatch c${i}` }), `${c.name} (${c.n})`))),
      h('div', { class: 'bars' }, ELEMENTS.map(e => [h('span', {}, e), h('div', {}, cols.map((c, i) => {
        const k = c.offered[e].length, pct = c.n ? k / c.n : 0;
        return h('div', { class: 'bar', title: c.offered[e].map(title).join(', ') || 'none' }, h('i', { class: `c${i}`, style: `width:${pct * 78}%` }), h('span', {}, `${k} of ${c.n}`));
      }))])),
      block('Which feelings lead', 'Count of shows by lead feeling. A show counts once per feeling it leads with in any season.', c => counts(c.leads)),
      block('Which pairings repeat', 'Lead and counter pairs, in that order, used by two or more shows.', c => [counts(c.pairs.filter(([, ids]) => ids.length > 1)),
        h('p', { class: 'muted' }, `Used once: ${c.pairs.filter(([, ids]) => ids.length === 1).map(([k]) => k).join('; ') || 'none'}.`)]),
      block('What it never touches', 'No show reaches 2, or 3, on the element; no show leads with it; no show has the two elements together at 2 or more.', c => [
        h('p', {}, `Never above 1: ${c.never.join(', ') || 'nothing'}.`), h('p', {}, `Never at full strength, 3: ${c.neverFull.join(', ') || 'nothing'}.`), h('p', {}, `Never the lead: ${c.neverLead.join(', ') || 'nothing'}.`),
        h('p', {}, `Never strong together (${c.neverTogether.length} of 45 pairs): ${c.neverTogether.join('; ') || 'nothing'}.`)]),
    ];
  }

  const draw = () => redraw(el, h('div', { class: 'controls' }, slatePicker(ctx)), slates(store.get()));
  draw();
  return store.subscribe((_, changed) => { if (changed.includes('filters')) draw(); });
}
