// What Meaning adds to the pinned show's card: makers, family, feeling, nearest shows, nearest region of myth.
import { h, tag } from '../../core/dom.js';
import { mainPeriod, currentYear, periodEvidence } from '../../core/lines.js';
import { glyph } from '../feeling/glyph.js';
import { LINES, periodName } from '../feeling/profile.js';
import { vec } from '../feeling/model.js';

const line = (label, ...kids) => h('div', { class: 'line' }, h('span', { class: 'label' }, label), ...kids);
const SURE = ['a stray likeness', 'a loose likeness', 'that show with a change', 'as close as a remake or spin-off'];

// Two scores of a show, side by side and never blended. scores: [[name, value or null, layer, [[source, its score], …]]]
export const twoScores = scores => line('Scores', h('span', { class: 'scores' }, scores.map(([t, v, x], n) => [n ? ' · ' : '', `${t} `, v == null ? h('span', { class: 'muted' }, 'no score') : [h('strong', {}, String(v)), ' ', tag(x.evidence)]])),
  h('details', {}, h('summary', {}, 'What these are'), scores.map(([t, , x, parts]) => h('p', {}, h('strong', {}, `${t}: `), parts.length ? `${parts.map(q => q.join(' ')).join(' · ')}. ` : '', h('span', { class: 'muted' }, x.note)))));

export function card(ctx, { i, slug, centre, extra, kin, btn, near, region, motifs, tone, evidence, sits, because }) {
  const { data, store } = ctx, x = extra.shows[i] || {}, file = data.feelings[slug], p = file && mainPeriod(data, slug, currentYear(data, store.get()));
  const known = !!data.shows[slug];      // the card already says who made it
  const family = (side, how) => kin.filter(e => e[side] === i && (how ? e[2] === 0 : e[2] !== 0));
  const kinLine = (label, side) => {
    const sure = family(side, true), guess = family(side, false).sort((a, b) => b[3] - a[3]).slice(0, 4), other = side === 0 ? 1 : 0;
    return sure.length || guess.length ? line(label, sure.map(e => btn(e[other])), sure.length ? tag({ tag: 'fact', reason: 'Stated on Wikipedia.' }) : null,
      guess.map(e => h('span', { style: 'opacity:.75' }, btn(e[other]), h('span', { class: 'muted' }, `a guess${SURE[e[3]] ? `: ${SURE[e[3]]}` : ''} `)))) : null;
  };
  const said = tone && ['wonder', 'dread'].map(f => [f, { 1: 'more than most', '-1': 'less than most' }[tone[f][i]]]).filter(t => t[1]);
  return h('div', { class: 'cards n1' }, [
    !known && x.makers ? line('Makers', x.makers.join(', '), ' ', tag(extra.evidence.makers)) : null,
    kinLine('Comes from', 0), kinLine('Led to', 1),
    sits ? line('On the map', sits) : null,
    p ? line('Feeling', h('div', { style: 'display:flex;gap:10px;align-items:flex-start;flex-wrap:wrap' }, glyph(vec(p), { size: 104, lead: p.lead, counter: p.counter, labels: true, title: `Feelings, ${periodName(p)}` }),
      h('div', { style: 'flex:1 1 180px;min-width:0' }, h('div', {}, `Leads with ${p.lead}, countered by ${p.counter} (${periodName(p)}) `, tag(periodEvidence(file, p, 'lead'))),
        LINES.map(([label, f]) => p[f] && h('div', {}, h('span', { class: 'label' }, label), p[f], ' ', tag(periodEvidence(file, p, f)))))))
      : said?.length ? line('Feeling', said.map(([f, t]) => `${f}: ${t}`).join('; '), ' ', tag({ tag: 'calculated', method: 'Read from the first 35 words of the story. The other eight feelings cannot be read this way.' })) : null,
    centre ? h('div', { class: 'line' }, h('button', { type: 'button', onclick: centre }, 'Centre the map here')) : null,
    line('Nearest', near.length ? near.map(btn) : h('span', { class: 'muted' }, 'none with these filters'), tag(evidence), because),
    region ? line('Nearest myths', region.name, ' ', tag(region.evidence)) : null,
    motifs?.length ? line('Close in words to stories of', motifs.join('; '), ' ', tag(extra.motif_evidence), h('span', { class: 'muted' }, ' a likeness, not where it comes from')) : null,
  ].filter(Boolean));
}
