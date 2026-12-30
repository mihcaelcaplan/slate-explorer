// Slate against slate: the average flower, the spread behind it, who leads with what, and what is missing.
import { h, tag, redraw } from '../../core/dom.js';
import { ELEMENTS } from '../../core/evidence.js';
import { currentYear } from '../../core/lines.js';
import { showsIn, slatePicker } from '../../core/slates.js';
import { rosters, showButton } from '../../lib3d/map.js';
import { glyph, key } from './glyph.js';
import { average, COLOR, items } from './model.js';
import { spread } from './spread.js';

const calc = method => tag({ tag: 'calculated', method });
const words = l => l.join(', ') || 'nothing';

export function mount(el, ctx) {
  const { data, store } = ctx;
  function draw() {
    const st = store.get(), pick = st.filters.slate, open = st.filters['feeling.row'];
    const all = items(data, currentYear(data, st)).filter(it => it.main);
    const defs = rosters(data);
    if (pick && !pick.startsWith('roster:')) defs.push({ name: pick.slice(pick.indexOf(':') + 1), shows: showsIn(data, pick), color: '#555' });
    const cols = defs.map(d => { const its = all.filter(it => d.shows.includes(it.id)).map(it => ({ ...it, w: 1 })); return { ...d, its, avg: average(its), ...spread(data, d.shows) }; }).filter(c => c.its.length);
    const [A, B] = cols, sw = c => h('i', { class: 'sq', style: `background:${c.color}` });
    const rows = ELEMENTS.map((e, i) => ({ e, i, gap: cols.length > 1 ? B.avg[i] - A.avg[i] : 0 })).sort((x, y) => Math.abs(y.gap) - Math.abs(x.gap));
    const both = cols.length ? ELEMENTS.filter(e => cols.every(c => c.neverLead.includes(e))) : [];
    const strip = r => {
      const on = open === r.e;
      return [h('button', { type: 'button', class: 'feel-strip', 'data-k': `row/${r.e}`, 'aria-expanded': String(on), onclick: () => store.set({ filters: { 'feeling.row': on ? null : r.e } }),
        'aria-label': `${r.e}: ${cols.map(c => `${c.name} averages ${c.avg[r.i].toFixed(1)}`).join(', ')}. Show the shows` },
        h('span', { class: 'nm' }, h('i', { class: 'sq', style: `background:${COLOR[r.e]}` }), r.e),
        h('span', { class: 'lanes' }, cols.map(c => h('span', { class: 'lane' }, [0, 1, 2, 3].map(n => h('span', {}, c.its.filter(it => it.v[r.i] === n).map(() => h('i', { style: `background:${c.color}` })))),
          h('b', {}, c.avg[r.i].toFixed(1)))))),
      on && h('div', { class: 'feel-detail' }, cols.map(c => h('p', {}, sw(c), h('strong', {}, `${c.name}: `), [3, 2, 1, 0].map(n => { const l = c.its.filter(it => it.v[r.i] === n); return l.length ? h('span', { class: 'block' }, `${n}: `, l.map(it => showButton(ctx, it.id))) : null; }))))];
    };
    redraw(el,
      h('div', { class: 'controls' }, slatePicker(ctx)),
      h('p', { class: 'muted' }, `${cols.map(c => `${c.n} ${c.name} shows`).join(' and ')}, chosen by hand for a mix, not the full slates. Read a gap as a question to ask, not a finding.`),
      h('div', { class: 'two feel-avgs' }, cols.map(c => h('div', { class: 'side' }, h('h3', {}, sw(c), c.name), glyph(c.avg, { size: 170, labels: true, title: `${c.name}, average of ${c.its.length} shows` })))),
      key(h),
      h('p', {}, h('strong', {}, 'Average flowers. '), cols.length > 1 ? ['Widest gaps: ', rows.slice(0, 3).filter(r => Math.abs(r.gap) >= 0.05).map(r => `${r.e} (${r.gap > 0 ? B.name : A.name} by ${Math.abs(r.gap).toFixed(1)})`).join(', '), '. '] : '',
        calc(`Mean of the judged scores, one period per show: the one on air in ${currentYear(data, st)}.`)),
      h('h2', {}, 'What is missing'),
      both.length ? h('p', {}, `No show on ${cols.length === 2 ? 'either slate' : 'any of these'}, in any season, leads with `, h('strong', {}, words(both)), '. ', calc('Lead feeling of every period of every show. A lead is one per period, so with few shows some feelings go without by chance.')) : null,
      cols.map(c => h('p', {}, sw(c), h('strong', {}, `${c.name}: `), [['never leads with', c.neverLead], ['never reaches 3 on', c.neverFull], ['never goes above 1 on', c.never]].filter(x => x[1].length).map(([t, l]) => `${t} ${words(l)}`).join('; ') || 'every feeling leads somewhere and reaches 3', '.')),
      h('h2', {}, 'The spread behind the average'),
      h('p', { class: 'muted' }, 'One dot is one show, in the column of its score. The number is the average. Widest gap between slates first. Tap a row for the names.'),
      h('div', { class: 'feel-strips' },
        h('div', { class: 'feel-strip head', 'aria-hidden': 'true' }, h('span'), h('span', { class: 'lane' }, [0, 1, 2, 3].map(n => h('span', {}, String(n))), h('b', {}, 'avg'))),
        rows.map(strip)),
      h('p', { class: 'legend' }, cols.map(c => h('span', {}, sw(c), `${c.name} (${c.its.length})`))),
      h('h2', {}, 'Who leads with what ', calc('Lead feeling in any season. A show whose lead changes appears under each.')),
      h('div', { class: 'feel-leads', style: `--n:${cols.length}` }, h('span'), cols.map(c => h('strong', {}, sw(c), c.name)),
        ELEMENTS.map(e => [h('span', {}, h('i', { class: 'sq', style: `background:${COLOR[e]}` }), e), cols.map(c => { const l = c.leads.find(x => x[0] === e)?.[1]; return h('span', { class: l ? '' : 'none' }, l ? l.map(id => showButton(ctx, id)) : 'none'); })])),
      h('details', {}, h('summary', {}, 'Pairings that repeat, and pairs never strong together'),
        cols.map(c => [h('h3', {}, sw(c), c.name),
          h('p', {}, 'Lead against counter, used by two or more shows: ', c.pairs.filter(x => x[1].length > 1).map(([k, ids]) => `${k} (${ids.map(id => data.shows[id].title).join(', ')})`).join('; ') || 'none', '.'),
          h('p', {}, `Never both at 2 or more in one period (${c.neverTogether.length} of 45): ${c.neverTogether.join('; ') || 'none'}.`)])));
  }
  draw();
  return store.subscribe((_, changed) => { if (changed.some(k => ['filters', 'year', 'sel'].includes(k))) draw(); });
}
