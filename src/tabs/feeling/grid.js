// Small multiples: every show as its flower, grouped by the feeling it leads with.
import { h, redraw } from '../../core/dom.js';
import { ELEMENTS } from '../../core/evidence.js';
import { showsIn, slatePicker } from '../../core/slates.js';
import { currentYear } from '../../core/lines.js';
import { glyph, key } from './glyph.js';
import { items, seasonLabel, COLOR } from './model.js';
import { profile } from './profile.js';

export function mount(el, ctx) {
  const { data, store, tooltip } = ctx;
  function draw() {
    const st = store.get(), every = st.filters['feeling.periods'] === 'all';
    const inSlate = new Set(showsIn(data, st.filters.slate));
    const list = items(data, currentYear(data, st)).filter(it => inSlate.has(it.id) && (every || it.main));
    const card = it => {
      const on = st.sel.includes(it.id), t = data.shows[it.id].title, sl = seasonLabel(it.p);
      return tooltip.bind(h('button', { type: 'button', class: `feel-card${on ? ' on' : ''}`, 'data-k': `grid/${it.key}`, 'data-show': it.id, 'aria-pressed': String(on),
        'aria-label': `${t}${sl ? `, ${sl}` : ''}: leads with ${it.p.lead}, countered by ${it.p.counter}` },
        glyph(it.v, { size: 76, lead: it.p.lead, counter: it.p.counter }), h('span', {}, t, sl && data.feelings[it.id].periods.length > 1 ? h('small', {}, ` ${sl}`) : null),
        h('small', {}, `against ${it.p.counter}`)), 'show', it.id);
    };
    const groups = ELEMENTS.map(e => [e, list.filter(it => it.p.lead === e).sort((a, b) => a.p.counter.localeCompare(b.p.counter) || data.shows[a.id].title.localeCompare(data.shows[b.id].title))]);
    const none = groups.filter(g => !g[1].length).map(g => g[0]);
    redraw(el,
      h('div', { class: 'controls' }, slatePicker(ctx),
        h('label', {}, h('input', { type: 'checkbox', checked: every, onchange: e => store.set({ filters: { 'feeling.periods': e.target.checked ? 'all' : null } }) }), ' every period')),
      key(h),
      groups.filter(g => g[1].length).map(([e, l]) => h('section', { class: 'feel-group' },
        h('h3', {}, h('i', { class: 'swatch', style: `background:${COLOR[e]}` }), `Leads with ${e} `, h('span', { class: 'muted' }, `${l.length}`)),
        h('div', { class: 'feel-grid' }, l.map(card)))),
      h('p', {}, none.length ? `No show here leads with: ${none.join(', ')}.` : 'Every feeling leads at least one show here.'),
      h('p', { class: 'muted' }, 'Ten petals in a fixed place, length is the score (0 to 3). Heavy outline and black dot: lead. Dashed outline and ring: counter. All scores are judged. Tap a show to pin it.'),
      st.sel.filter(id => data.feelings[id]).reverse().map(id => profile(ctx, id)));
  }
  draw();
  return store.subscribe((_, changed) => { if (changed.some(k => ['sel', 'filters', 'year'].includes(k))) draw(); });
}
