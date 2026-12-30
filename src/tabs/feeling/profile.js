// What one show feels like, in full: a labelled flower per period, the four lines, the ten reasons.
import { h, tag } from '../../core/dom.js';
import { ELEMENTS } from '../../core/evidence.js';
import { periodEvidence } from '../../core/lines.js';
import { glyph } from './glyph.js';
import { COLOR, CODE, vec } from './model.js';

export const LINES = [['Movement', 'movement'], ['What stays', 'what_stays'], ['Tone', 'tone'], ['What the characters feel', 'characters_feel']];
export const periodName = p => (p.seasons === 'all' ? 'all seasons' : `season${/\D/.test(p.seasons) ? 's' : ''} ${p.seasons}`);
export const elementEvidence = (file, p, e) => (p.elements[e]?.tag ? p.elements[e] : periodEvidence(file, p, `elements.${e}`));

export function reasons(file, p) {
  return h('ul', { class: 'feel-reasons' }, ELEMENTS.map(e => {
    const x = p.elements[e]; if (!x || x.score == null) return h('li', {}, h('i', { style: `background:${COLOR[e]}` }), h('b', {}, `${e} `), h('span', { class: 'muted' }, 'not scored'));
    return h('li', {}, h('i', { style: `background:${COLOR[e]}` }), h('b', {}, `${e} ${x.score}`),
      e === p.lead ? ' (lead)' : e === p.counter ? ' (counter)' : '', `: ${x.reason} `, tag(elementEvidence(file, p, e)));
  }));
}

export function profile(ctx, id, { open = false } = {}) {
  const { data } = ctx, file = data.feelings[id];
  if (!file) return h('p', { class: 'muted' }, `${data.shows[id]?.title || id} has no feeling scores.`);
  return h('section', { class: 'feel-profile' },
    h('h3', {}, data.shows[id].title, ' ', h('span', { class: 'muted' }, data.shows[id].platform)),
    file.periods.map(p => h('div', { class: 'feel-period' },
      h('div', { class: 'feel-fig' }, glyph(vec(p), { size: 132, lead: p.lead, counter: p.counter, labels: true, title: `${data.shows[id].title}, ${periodName(p)}` })),
      h('div', {},
        h('p', {}, h('strong', {}, periodName(p)), ': leads with ', h('strong', {}, p.lead), ' ', tag(periodEvidence(file, p, 'lead')), ', countered by ', h('strong', {}, p.counter), ' ', tag(periodEvidence(file, p, 'counter'))),
        LINES.map(([label, f]) => p[f] && h('p', {}, h('span', { class: 'label' }, label), p[f], ' ', tag(periodEvidence(file, p, f)))),
        h('details', { open }, h('summary', {}, 'The ten scores and why'), reasons(file, p))))));
}
