import { h, tag, picker, redraw } from '../../core/dom.js';
import { ELEMENTS, evidenceFor } from '../../core/evidence.js';
import { mainPeriod, periodEvidence } from '../../core/lines.js';
import { showsIn, slatePicker } from '../../core/slates.js';

// The precise view: one row per show and period, every score as a number.
const season = p => (p.seasons === 'all' ? '' : `season ${p.seasons}`);

export function mount(el, ctx) {
  const { data, store, tooltip } = ctx;

  function detail(id, file, p, cell) {
    const line = (label, f) => p[f] && h('p', {}, h('span', { class: 'label' }, label), p[f], ' ', tag(periodEvidence(file, p, f)));
    const one = cell && p.elements[cell];
    return h('div', { class: 'feel-detail' },
      one && h('p', {}, h('strong', {}, `${cell} ${one.score}: `), one.reason, ' ',
        tag(one.tag ? one : periodEvidence(file, p, `elements.${cell}`))),
      store.get().sel.includes(id) && [
        line('Movement', 'movement'), line('What stays', 'what_stays'), line('Tone', 'tone'), line('What the characters feel', 'characters_feel')]);
  }

  function strips(st) {
    const f = st.filters, sort = f['feeling.sort'] || 'title';
    const score = id => Math.max(...data.feelings[id].periods.map(p => p.elements[sort]?.score ?? 0));
    const ids = showsIn(data, f.slate).filter(id => data.feelings[id]).sort((a, b) =>
      (ELEMENTS.includes(sort) ? score(b) - score(a) : sort === 'lead' ? mainPeriod(data, a).lead.localeCompare(mainPeriod(data, b).lead) : 0)
      || data.shows[a].title.localeCompare(data.shows[b].title));
    const none = showsIn(data, f.slate).filter(id => !data.feelings[id]);
    const setCell = v => store.set({ filters: { 'feeling.cell': f['feeling.cell'] === v ? null : v } });
    return [
      h('div', { class: 'controls' }, slatePicker(ctx),
        picker('Sort', [['title', 'title'], ['lead', 'lead feeling'], ...ELEMENTS.map(e => [e, `most ${e}`])], sort, v => store.set({ filters: { 'feeling.sort': v === 'title' ? null : v } }))),
      h('p', { class: 'muted' }, 'What each show wants the viewer to feel, 0 to 3. ', h('b', { class: 'key lead' }, 'L'), ' lead, ', h('b', { class: 'key counter' }, 'C'),
        ' counter. Judged, not measured. Tap a cell for the reason, a title to pick the show.'),
      h('div', { class: 'strips' },
        h('div', { class: 'strip head' }, h('span'), ELEMENTS.map(e => h('span', {}, h('i', {}, e)))),
        ids.map(id => data.feelings[id].periods.map((p, i) => {
          const file = data.feelings[id], open = f['feeling.cell']?.startsWith(`${id}/${i}/`) ? f['feeling.cell'].split('/')[2] : null;
          return [h('div', { class: `strip${st.sel.includes(id) ? ' on' : ''}`, 'data-row': id },
            i ? h('span', { class: 'more' }, season(p))
              : tooltip.bind(h('button', { type: 'button', class: 'name', 'data-k': id, 'data-show': id, 'aria-pressed': String(st.sel.includes(id)) }, data.shows[id].title, season(p) && h('small', {}, season(p))), 'show', id),
            ELEMENTS.map(e => {
              const n = p.elements[e]?.score, mark = e === p.lead ? 'L' : e === p.counter ? 'C' : '';
              return h('button', { type: 'button', 'data-k': `${id}/${i}/${e}`, class: `cell s${n ?? 0}${mark === 'L' ? ' lead' : mark ? ' counter' : ''}`,
                'aria-expanded': String(open === e), 'aria-label': `${data.shows[id].title}, ${e}: ${n}${mark ? (mark === 'L' ? ', lead feeling' : ', counter feeling') : ''}`,
                onclick: () => setCell(`${id}/${i}/${e}`) }, String(n ?? '–'), mark && h('b', {}, mark));
            })), (open || st.sel.includes(id)) && detail(id, file, p, open)];
        }))),
      none.length ? h('p', { class: 'muted' }, `Not scored: ${none.map(id => data.shows[id].title).join(', ')}.`) : null,
    ];
  }

  function draw() {
    const st = store.get();
    redraw(el, strips(st));
  }
  draw();
  const cur = store.get().sel.at(-1);
  if (cur) el.querySelector(`[data-row="${cur}"]`)?.scrollIntoView({ block: 'center' });
  return store.subscribe((st, changed) => { if (changed.some(k => ['sel', 'filters'].includes(k))) draw(); });
}
