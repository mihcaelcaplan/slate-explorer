// What the tooltip says. Pure: takes data, returns lines, draws nothing.
// line = { label, parts: [ { text, ev, link? } ] }
import { ELEMENTS, evidenceFor, human } from './evidence.js';
import { near } from './taste-maths.js';

const join = (...a) => a.filter(Boolean).join(' · ');
const none = text => ({ text, ev: null, empty: true });

export function yearsOf(data, id) {
  const show = data.shows[id];
  const from = (show?.first_release || '').slice(0, 4);
  const dated = (data.seasons[id]?.seasons || []).map(x => (x.end || x.start || '').slice(0, 4)).filter(Boolean).sort();
  const to = dated.at(-1) || from;
  if (!from) return '';
  return show.status_kind === 'running' ? `${from}–` : from === to ? from : `${from}–${to}`;
}

// The feeling period in force in a year: the one covering the latest season started by then.
export function mainPeriod(data, id, year = data.meta.default_year) {
  const periods = data.feelings[id]?.periods || [];
  const n = (data.seasons[id]?.seasons || []).filter(x => x.start && +x.start.slice(0, 4) <= year).at(-1)?.n;
  if (n == null) return periods.at(-1) || null;
  return periods.find(p => { const [a, b = a] = p.seasons.split('-').map(Number); return p.seasons === 'all' || (n >= a && n <= b); }) || periods.at(-1) || null;
}

export function periodEvidence(file, period, field) {
  // On the file, evidence may be per season range ("periods.2-3") or for all periods.
  return evidenceFor(period, field) || evidenceFor(file, field) || evidenceFor(file, `periods.${period.seasons}.${field}`);
}

export const currentYear = (data, st) => st.year ?? data.meta.default_year;

export function platformSlate(data, id) {
  const slates = data.shows[id]?.slates || [];
  return data.meta.slates.find(sl => sl.kind === 'platform' && sl.shows.includes(id))?.id || slates[0]?.owner || null;
}

export function roleOf(data, id, year, slate = platformSlate(data, id)) {
  return data.roles[id]?.[slate]?.[year] || null;
}

export function nearest(data, layouts, id) {
  const n = layouts?.spaces?.whole?.neighbours?.[id]?.[0];
  if (n && data.shows[n.id]) {
    return { id: n.id, layer: n.shared_layer, sim: n.sim,
      ev: { tag: 'calculated', method: `Cosine similarity ${(+n.sim).toFixed(2)} between text vectors (${layouts.model}), taken before the layout.` } };
  }
  const r = data.relations.find(r => r.type === 'resembles' && (r.from === id || r.to === id));
  return r ? { id: r.from === id ? r.to : r.from, layer: r.layer, note: r.note, ev: { tag: r.tag, reason: r.reason, source: r.source } } : null;
}

// For a show that is over by this year: the last role it had.
function lastRoleOf(data, id, year) {
  const byYear = data.roles[id]?.[platformSlate(data, id)] || {};
  const y = Object.keys(byYear).filter(y => +y < year && byYear[y].primary).sort().at(-1);
  return y ? { text: `Last role, ${y}: ${human(byYear[y].primary)}. ${byYear[y].matched[0].rule}`, ev: roleEvidence(byYear[y]) } : null;
}

const roleEvidence = role => ({ tag: 'calculated',
  method: `Rule applied to ${role.matched[0].inputs.map(i => `${i.name} = ${i.value} (${i.tag})`).join('; ')}.`
    + (role.matched.length > 1 ? ` Also matched: ${role.matched.slice(1).map(m => human(m.role)).join(', ')}.` : '') });

const castLine = (data, id) => (data.cast?.shows[id] ? [{ label: 'Cast', parts: [{ text: data.cast.shows[id], ev: data.cast.evidence }] }] : []);
const LEADS = /creat|showrun|writ|develop/i; // the makers to name first
function makerLine(show, ev) {
  const all = show.people || [], first = [...all.filter(p => LEADS.test(p.role || '')), ...all.filter(p => !LEADS.test(p.role || ''))].slice(0, 4);
  return { label: 'Made by', parts: all.length ? [{ text: first.map(p => `${p.name} (${p.role}${p.seasons ? `, season ${p.seasons}` : ''})`).join('; ') + (all.length > 4 ? `; and ${all.length - 4} more` : ''), ev }] : [none('no makers recorded')] };
}
function seasonLine(file) {
  const l = file?.seasons || [];
  return { label: 'Seasons', parts: l.length ? [{ text: l.map(x => `${x.n}: ${(x.start || '').slice(0, 4) || 'not dated'}${x.episodes ? `, ${x.episodes} episodes` : ''}`).join(' · '), ev: evidenceFor(l[0], 'start') }] : [none('no seasons recorded')] };
}
const wideNear = (pool, x) => {
  const [n] = near(pool.loaded(), [x.id], { limit: 1 });
  return n ? { text: pool.find(n.id).title, ev: { tag: 'calculated', method: `Closest of ${pool.loaded().shows.length} shows by text and shared genres, ${n.score.toFixed(2)} of 1.` } } : none('none');
};

// Shows on the full rosters but not among the 24 detailed ones. The Patterns tab puts them in data.more when it loads.
function rosterLines({ data, pool }, id) {
  const x = data.more?.[id], wide = pool?.find(id);
  if (wide) return poolLines(data, pool, wide);
  if (!x) return [{ label: 'Show', parts: [none(/^https?:/.test(id) ? 'Loading the wide pool, or it is not built yet.' : `Not one of the detailed shows: ${id}. Open Patterns to load the full rosters.`)] }];
  const fact = { tag: 'fact', source: x.url || 'https://en.wikipedia.org/wiki/Special:Search?search=' + encodeURIComponent(x.title) };
  const near = x.near?.[0];
  return [
    { label: 'Title', parts: [{ text: join(x.title, x.year, x.seasons ? `${x.seasons} season${x.seasons > 1 ? 's' : ''}` : '', x.status), ev: fact, strong: true }, { text: x.studio === 'apple' ? 'Apple TV' : x.studio === 'hbo' ? 'HBO' : x.platform || 'platform not recorded', ev: fact }] },
    { label: 'Premise', parts: [x.text ? { text: x.text, ev: fact } : none('no premise recorded')] },
    { label: 'Nearest', parts: [near ? { text: data.more[near[0]]?.title || near[0], ev: { tag: 'calculated', method: `Closest masked premise, cosine ${near[1].toFixed(2)}.` } } : none('none')] },
  ];
}

// A show of the wide pool.
export const spanOf = x => (x.year ? (x.running ? `${x.year}–` : x.last && x.last !== x.year ? `${x.year}–${x.last}` : `${x.year}`) : 'year not recorded');
export const seasonsOf = x => (x.seasons ? `${x.seasons} season${x.seasons > 1 ? 's' : ''}` : 'seasons not recorded');
function poolLines(data, pool, x) {
  const fact = { tag: 'fact', source: x.id };
  return [
    { label: 'Title', parts: [{ text: join(x.title, spanOf(x), seasonsOf(x)), ev: fact, strong: true }, { text: join(networkName(x.network), (x.genres || []).join(', ')) || 'network not recorded', ev: fact }] },
    { label: 'Opening', parts: [x.opening ? { text: x.opening, ev: fact } : none('no opening recorded')] },
    ...castLine(data, x.slug),
    { label: 'Nearest', parts: [wideNear(pool, x)] },
  ];
}
const NETWORKS = { sky: 'Sky', hulu: 'Hulu', apple: 'Apple TV', hbo: 'HBO', syndication: 'Syndication', usa: 'USA', 'disney-plus': 'Disney+', 'paramount-plus': 'Paramount+', 'channel-4': 'Channel 4', 'the-cw': 'The CW', 'the-wb': 'The WB', 'comedy-central': 'Comedy Central' };
export const networkName = n => NETWORKS[n] || (/^[a-z0-9]{2,4}$/.test(n || '') ? n.toUpperCase() : /^[a-z]/.test(n || '') ? n[0].toUpperCase() + n.slice(1) : n || '');

function showLines(ctx, st, id) {
  const { data, layouts } = ctx;
  if (!data.shows[id]) id = ctx.pool?.find(id)?.slug || id; // the same show under its address
  const show = data.shows[id];
  if (!show) return rosterLines(ctx, id);
  const ev = f => evidenceFor(show, f);
  const file = data.feelings[id];
  const year = currentYear(data, st);
  const per = mainPeriod(data, id, year);
  const role = roleOf(data, id, year);
  const lastRole = lastRoleOf(data, id, year);
  const wide = ctx.pool?.find(id), near = wide ? null : nearest(data, layouts, id);
  const claims = data.claims.filter(c => (c.about || []).includes(id));
  const roster = data.meta.rosters.find(r => r.shows.includes(id));
  const claim = claims[0] || data.claims.find(c => roster && (c.about || []).includes(`slate:${roster.id}`));

  return [
    { label: 'Title', parts: [
      { text: join(show.title, yearsOf(data, id)), ev: ev('first_release'), strong: true },
      { text: show.platform, ev: ev('platform') },
      show.studios?.length ? { text: show.studios.join(', '), ev: ev('studios') } : none('studio not recorded'),
    ] },
    { label: 'Concept', parts: [
      show.concept ? { text: show.concept, ev: ev('concept') } : none('no concept yet'),
      per ? { text: `Leads with ${per.lead}, countered by ${per.counter}`
          + (per.seasons && per.seasons !== 'all' ? ` (season ${per.seasons})` : ''),
        ev: periodEvidence(file, per, 'lead') } : none('feelings not scored yet'),
    ] },
    makerLine(show, ev('people')),
    seasonLine(data.seasons[id]),
    ...castLine(data, id),
    { label: `Role in ${year}`, parts: [
      !role ? none(`not on the slate in ${year}`)
        : role.primary ? { text: `${human(role.primary)}: ${role.matched[0].rule}`, ev: roleEvidence(role) }
        : { text: 'no rule matched', ev: { tag: 'calculated', method: 'Every rule in data/roles/rules.json was tried; none matched.' } },
      !role ? lastRole : null,
    ].filter(Boolean) },
    { label: 'Nearest', parts: [
      wide ? wideNear(ctx.pool, wide) : near ? { text: `${data.shows[near.id]?.title || near.id}, sharing ${human(near.layer) || 'no named layer'}${near.note ? `: ${near.note}` : ''}`, ev: near.ev }
        : none('no neighbour calculated yet'),
    ] },
    { label: 'Claim', parts: [
      claim ? { text: `${claim.speaker}${claims.length ? '' : ' (about the whole slate)'}: ${claim.paraphrase}${claim.quote ? ` “${claim.quote}”` : ''}`,
        ev: { tag: 'said', by: join(claim.speaker, claim.role, claim.org), date: claim.date, reason: claim.outlet, source: claim.source_url } }
        : none('no sourced claim'),
    ] },
  ];
}

const total = els => Object.values(els || {}).reduce((a, b) => a + (typeof b === 'number' ? b : b?.score || 0), 0);
export const tieStrength = t => total(t.from_elements) + total(t.to_elements);
export const tieSpoiler = t => t.spoiler_season || 0;

export function tiesOf(data, showId, charId) {
  return (data.ties[showId] || []).filter(t => t.from === charId || t.to === charId).sort((a, b) => tieStrength(b) - tieStrength(a));
}

// The value of a character's field, or null and the season that gives it away.
export function spoilerGate(char, field, seen) {
  const n = char.spoiler?.[field] || 0;
  return n > seen ? { hidden: true, season: n } : { hidden: false, value: char[field] };
}

const hiddenPart = n => ({ text: `hidden: gives away season ${n}`, ev: null, empty: true });

function characterLines({ data }, st, id) {
  const [showId, cid] = id.split('/');
  const c = (data.characters[showId] || []).find(x => x.id === cid);
  if (!c) return [{ label: 'Character', parts: [none(`Unknown character: ${id}`)] }];
  const part = f => {
    const g = spoilerGate(c, f, st.spoilers);
    return g.hidden ? hiddenPart(g.season) : g.value ? { text: g.value, ev: evidenceFor(c, f) } : none('empty');
  };
  const name = cid2 => data.characters[showId].find(x => x.id === cid2)?.name || human(cid2);
  const all = tiesOf(data, showId, cid);
  const t = all.find(t => tieSpoiler(t) <= st.spoilers);
  return [
    { label: 'Character', parts: [{ text: `${c.name} · ${data.shows[showId]?.title || showId}`, ev: evidenceFor(c, 'name'), strong: true }, part('who')] },
    { label: 'Summary', parts: [part('summary')] },
    { label: 'Strongest tie', parts: [t
      ? { text: `${name(t.from === cid ? t.to : t.from)} (${t.bond}): ${t.open_question || ''}`,
        ev: { tag: 'calculated', method: `Highest sum of element scores in both directions (${tieStrength(t)}) among ${all.length} recorded ties; the scores are judged.` } }
      : all.length ? hiddenPart(Math.min(...all.map(tieSpoiler))) : none('no tie recorded')] },
  ];
}

function makerLines({ data }, st, id) {
  const p = data.people[id];
  if (!p) return [{ label: 'Maker', parts: [none(`Unknown maker: ${id}`)] }];
  const claims = data.claims.filter(c => (p.claims || []).includes(c.id) || c.speaker === p.name);
  const rep = (p.repeat_collaborators || []).map(r => data.people[r]?.name || human(r));
  return [
    { label: 'Maker', parts: [{ text: p.name, ev: evidenceFor(p, 'name') || evidenceFor(p, 'shows'), strong: true }] },
    { label: 'Shows', parts: p.shows.length ? p.shows.map(x => ({
      text: `${data.shows[x.show]?.title || x.show}: ${x.role}${x.seasons ? `, seasons ${x.seasons}` : ''}`, ev: x.ev || evidenceFor(p, 'shows') })) : [none('none recorded')] },
    { label: 'Works again with', parts: [rep.length ? { text: rep.join(', '), ev: evidenceFor(p, 'repeat_collaborators') } : none('nobody recorded in this dataset')] },
    { label: 'Says', parts: claims.length ? claims.map(c => ({ text: c.paraphrase + (c.quote ? ` “${c.quote}”` : ''),
      ev: { tag: 'said', by: c.speaker, date: c.date, reason: c.outlet, source: c.source_url } })) : [none('no sourced claim')] },
  ];
}

export const linesFor = (ctx, st, kind, id) =>
  ({ show: showLines, character: characterLines, maker: makerLines })[kind](ctx, st, id);
export { ELEMENTS };
