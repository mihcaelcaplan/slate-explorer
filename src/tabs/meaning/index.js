// One cloud, two ways to look at it.
import { h } from '../../core/dom.js';
import { mount as closeness } from './closeness.js';
import { mount as time } from './time.js';

export const meta = {
  id: 'meaning', title: 'Meaning',
  question: 'Which concepts sit close together, and how does the slate change shape?',
  guess: 'Pairs that are far apart as a whole but close in one layer will teach more than the groups; over time, the gaps between seasons more than any drift.',
  status: 'sketch', verdict: null, covers: ['show', 'season'],
};

const VIEWS = { closeness: ['Closeness', closeness], time: ['Over time', time] };

export function mount(el, ctx) {
  const { store } = ctx, bar = h('div', { class: 'controls switch', role: 'group', 'aria-label': 'View' }), body = h('div');
  el.append(bar, body);
  let shown = null, clean = null;
  function draw() {
    const v = VIEWS[store.get().filters['meaning.view']] ? store.get().filters['meaning.view'] : 'closeness';
    if (v === shown) return;
    clean?.(); shown = v; body.replaceChildren();
    bar.replaceChildren(...Object.entries(VIEWS).map(([id, [name]]) => h('button', { type: 'button', 'aria-pressed': String(id === v),
      onclick: () => store.set({ filters: { 'meaning.view': id === 'closeness' ? null : id } }) }, name)));
    clean = VIEWS[v][1](body, ctx);
  }
  draw();
  const stop = store.subscribe((_, changed) => { if (changed.includes('filters')) draw(); });
  return () => { stop(); clean?.(); };
}
