// Feeling: one set of judged scores, several ways to look at it.
import { h } from '../../core/dom.js';
import { mount as map } from './map.js';
import { mount as grid } from './grid.js';
import { mount as slate } from './slate.js';
import { mount as table } from './table.js';
import './style.css';

export const meta = {
  id: 'feeling', title: 'Feeling', question: 'What does this slate make people feel, and what is missing?',
  guess: 'Two rosters with similar genres will differ in which feeling they lead with and which they never offer.',
  status: 'sketch', verdict: null, covers: ['show'],
};

const VIEWS = { map: ['Map', map], grid: ['By lead', grid], slate: ['Slates', slate], table: ['Table', table] };

export function mount(el, ctx) {
  const { store } = ctx, bar = h('div', { class: 'controls switch', role: 'group', 'aria-label': 'View' }), body = h('div');
  el.append(bar, body);
  let shown = null, clean = null;
  function draw() {
    const v = VIEWS[store.get().filters['feeling.view']] ? store.get().filters['feeling.view'] : 'map';
    if (v === shown) return;
    clean?.(); shown = v; body.replaceChildren();
    bar.replaceChildren(...Object.entries(VIEWS).map(([id, [name]]) => h('button', { type: 'button', 'aria-pressed': String(id === v),
      onclick: () => store.set({ filters: { 'feeling.view': id === 'map' ? null : id } }) }, name)));
    clean = VIEWS[v][1](body, ctx);
  }
  draw();
  const stop = store.subscribe((_, changed) => { if (changed.includes('filters')) draw(); });
  return () => { stop(); clean?.(); };
}
