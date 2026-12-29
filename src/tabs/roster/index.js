import { h } from '../../core/dom.js';
export const meta = { id: 'roster', title: 'Roster', question: 'What is actually in this slate?', guess: 'A plain sortable grid already answers most questions; every other tab has to beat it.', status: 'sketch', verdict: null, covers: ['show'] };
export function mount(el, { data, tooltip }) {
  el.append(h('ul', {}, Object.values(data.shows).map(x => h('li', {}, tooltip.bind(h('button', {}, x.title), 'show', x.id)))));
  return () => {};
}
