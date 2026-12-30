// What is pinned: one show in full, or two shows laid over each other.
import { h, tag, picker } from '../../core/dom.js';
import { ELEMENTS } from '../../core/evidence.js';
import { currentYear, mainPeriod, periodEvidence } from '../../core/lines.js';
import { glyph } from './glyph.js';
import { COLOR, vec, dist } from './model.js';
import { LINES, elementEvidence, periodName, profile } from './profile.js';

const and = l => (l.length < 2 ? l.join('') : `${l.slice(0, -1).join(', ')} and ${l.at(-1)}`);

// Which period of a show is compared: the one on air in the chosen year unless the reader picks another.
function chosen(ctx, id) {
  const st = ctx.store.get(), ps = ctx.data.feelings[id].periods, i = st.filters[`feeling.p.${id}`];
  return ps[i] || mainPeriod(ctx.data, id, currentYear(ctx.data, st));
}

export function pair(ctx, [a, b]) {
  const { data, store } = ctx, ids = [a, b], files = ids.map(id => data.feelings[id]), ps = ids.map(id => chosen(ctx, id));
  const v = ps.map(vec), names = ids.map(id => data.shows[id].title);
  const rows = ELEMENTS.map((e, i) => ({ e, a: v[0][i], b: v[1][i] })).filter(r => r.a != null && r.b != null).map(r => ({ ...r, d: r.b - r.a }))
    .sort((x, y) => Math.abs(y.d) - Math.abs(x.d));
  const most = rows.length ? Math.abs(rows[0].d) : 0, more = s => rows.filter(r => r.d * s === most).map(r => r.e), same = rows.filter(r => !r.d).map(r => r.e);
  const at = x => `${8 + x / 3 * 84}%`;
  const dot = (r, k, n) => h('b', { class: `dot ${k}`, style: `left:${at(n)};${r.a === r.b ? `margin-top:${k === 'a' ? -13 : -1}px;` : ''}` });
  return h('section', { class: 'feel-pair', id: 'feel-pinned' },
    h('h2', {}, `${names[0]} and ${names[1]}`),
    h('div', { class: 'two' }, ids.map((id, k) => h('div', { class: 'side' },
      h('h3', {}, h('i', { class: `mark ${'ab'[k]}` }), names[k]),
      files[k].periods.length > 1
        ? picker('', files[k].periods.map((p, i) => [i, periodName(p)]), files[k].periods.indexOf(ps[k]), i => store.set({ filters: { [`feeling.p.${id}`]: i } }))
        : h('span', { class: 'muted' }, 'all seasons'),
      glyph(v[k], { size: 150, labels: true, lead: ps[k].lead, counter: ps[k].counter, title: `${names[k]}, ${periodName(ps[k])}` }),
      h('p', {}, 'Leads with ', h('strong', {}, ps[k].lead), ' ', tag(periodEvidence(files[k], ps[k], 'lead')), ' against ', h('strong', {}, ps[k].counter), ' ', tag(periodEvidence(files[k], ps[k], 'counter')))))),
    h('p', {}, h('strong', {}, 'Where they differ most: '), most ? [
      more(1).length ? `${names[1]} has more ${and(more(1))}` : '', more(1).length && more(-1).length ? '; ' : '', more(-1).length ? `${names[0]} has more ${and(more(-1))}` : '',
      ` (by ${most} of 3).`] : 'nowhere, all ten scores are equal.', same.length && most ? ` Level on ${and(same)}.` : '', ' ',
      tag({ tag: 'calculated', method: `Difference between the two judged scores, feeling by feeling. Distance over all ten: ${dist(v[0], v[1]).toFixed(1)}.` })),
    h('div', { class: 'feel-diff' },
      h('div', { class: 'row head', 'aria-hidden': 'true' }, h('span'), h('span', { class: 'track' }, [0, 1, 2, 3].map(n => h('em', { style: `left:${at(n)}` }, String(n)))), h('span')),
      rows.map(r => {
        const why = h('div', { class: 'why', hidden: true }, ids.map((id, k) => h('p', {}, h('i', { class: `mark ${'ab'[k]}` }), h('strong', {}, `${names[k]} ${r['ab'[k]]}: `), ps[k].elements[r.e].reason, ' ', tag(elementEvidence(files[k], ps[k], r.e)))));
        const btn = h('button', { type: 'button', class: 'row', 'aria-expanded': 'false', 'aria-label': `${r.e}: ${names[0]} ${r.a}, ${names[1]} ${r.b}. Show the reasons`,
          onclick: () => { why.hidden = !why.hidden; btn.setAttribute('aria-expanded', String(!why.hidden)); } },
          h('span', {}, h('i', { class: 'sq', style: `background:${COLOR[r.e]}` }), r.e),
          h('span', { class: 'track' }, h('u', { style: `left:${at(Math.min(r.a, r.b))};width:${Math.abs(r.d) / 3 * 84}%` }), dot(r, 'a', r.a), dot(r, 'b', r.b)),
          h('span', { class: 'n' }, r.d ? String(Math.abs(r.d)) : '='));
        return [btn, why];
      })),
    h('p', { class: 'muted' }, h('i', { class: 'mark a' }), `${names[0]}, `, h('i', { class: 'mark b' }), `${names[1]}. Biggest difference first. Tap a row for both reasons.`),
    h('div', { class: 'feel-lines' }, LINES.map(([label, f]) => [h('h4', {}, label),
      h('div', { class: 'two' }, ids.map((id, k) => h('p', {}, h('i', { class: `mark ${'ab'[k]}` }), ps[k][f] || 'not written', ' ', ps[k][f] && tag(periodEvidence(files[k], ps[k], f)))))])));
}

// Pin or unpin without unfolding the shared drawer: on a phone it would cover half the map, and the tab shows the details itself.
export function toggle(ctx, id) {
  const { sel } = ctx.store.get();
  ctx.store.set({ sel: sel.includes(id) ? sel.filter(x => x !== id) : [...sel, id] });
}

// Under the map and the grid: whatever is pinned.
export function pinned(ctx) {
  const { data, store } = ctx, sel = store.get().sel, ok = sel.filter(id => data.feelings[id]);
  if (ok.length === 2) return pair(ctx, ok);
  return h('div', { id: 'feel-pinned' }, sel.length ? sel.map(id => profile(ctx, id)) : h('p', {}, 'Nothing pinned yet. Tap a show for its reasons and its four lines; tap a second one to compare.'));
}

// A way down to it from the top, since on a phone it is below the fold.
export function jump(ctx) {
  const { data, store } = ctx, ok = store.get().sel.filter(id => data.feelings[id]);
  if (!ok.length) return h('span', { class: 'feel-jump muted' }, 'Tap a show to pin it, a second to compare');   // same height, so pinning does not move the page
  return h('button', { type: 'button', 'data-k': 'jump', class: 'feel-jump', onclick: () => document.getElementById('feel-pinned')?.scrollIntoView({ block: 'start' }) },
    ok.length === 2 ? `Compare ${ok.map(id => data.shows[id].title).join(' and ')} ↓` : `Read ${data.shows[ok[0]].title} ↓`);
}
