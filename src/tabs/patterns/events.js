// Kinds of event in the episode summaries, folded under the axes. Built by scripts/clusters.
// Retired after round two: the dot map (kept 29% of true neighbours), the slate list and the feelings table; one line each remains.
import { h, tag } from '../../core/dom.js';
import { ELEMENTS } from '../../core/evidence.js';
import { put, pct } from './util.js';

const COLORS = ['#008a17', '#ee7fac', '#f2a600', '#6a4ce2', '#00b894', '#ec4647', '#257de0', '#f47230'];
const DARK = new Set(['#008a17', '#6a4ce2', '#ec4647', '#257de0']);
const FEW = 8;                 // a season with fewer passages than this is too thin to read
export function drawEvents(el, { data, store, tooltip }, cl) {
  const color = c => COLORS[c % COLORS.length], ink = c => (DARK.has(color(c)) ? '#fff' : '#191919');
  const nameOf = c => cl.clusters[c].name || `“${cl.clusters[c].words.slice(0, 3).join(', ')}”`;
  const title = id => data.shows[id]?.title || id;
  const key = c => h('span', { class: 'pt-key', style: `background:${color(c)}`, 'aria-hidden': 'true' });
  const by = {};
  for (const p of cl.passages) { [p.show, p.season] = p.id.split('/'); p.season = +p.season; by[p.id] = p; }
  const picked = () => { const c = store.get().filters['patterns.c']; return c != null && cl.clusters[c] ? +c : null; };
  const pick = c => store.set({ filters: { 'patterns.c': picked() === c ? null : String(c) } });

  const bar = (share, n) => h('div', { class: `pt-bar${n < FEW ? ' thin' : ''}`, role: 'img', 'aria-label': share.map((x, c) => `${nameOf(c)} ${pct(x)}`).join(', ') },
    share.map((x, c) => (x > 0 ? h('span', { style: `flex:${x} 1 0;background:${color(c)};color:${ink(c)}`, title: `${nameOf(c)}: ${pct(x)} of ${n} passages` }, x >= 0.14 ? pct(x) : '') : null)));
  const legend = () => h('p', { class: 'pt-legend' }, cl.clusters.map(c => h('span', {}, key(c.id), nameOf(c.id))));
  const showName = id => tooltip.bind(h('button', { type: 'button', 'aria-pressed': String(store.get().sel.includes(id)) }, title(id)), 'show', id);

  // ---- one block per question ----
  const cards = h('div', { class: 'pt-pick' }), detail = h('div'), chosen = h('div'), all = h('div');
  const fixed = h('div');
  el.append(
    h('p', {}, `${cl.corpus.passages} passages of Wikipedia plot summary from ${cl.corpus.shows} shows, sorted by a program that saw no titles, no platforms and none of our labels. `, tag(cl.evidence)),
    h('p', {}, h('strong', {}, 'These are kinds of event, not feelings. '), `They were named afterwards. Only ${pct(cl.names_a_feeling)} of the passages use a feeling word at all.`),
    cards, chosen, detail, all, fixed);

  function drawCards() {
    put(cards, cl.clusters.map(c => h('div', { class: picked() === c.id ? 'on' : '', style: `--c:${color(c.id)}` },
      h('button', { type: 'button', class: 'name', 'aria-pressed': String(picked() === c.id), onclick: () => pick(c.id) }, nameOf(c.id)), ' ', c.name ? tag(c.name_evidence) : null,
      h('div', {}, c.summary || 'Not named yet.'),
      h('div', { class: 'muted' }, 'Typical words: ', c.words.slice(0, 8).join(', '), '. ', c.holds ? '' : h('strong', {}, 'Does not hold: ignore it.')),
      h('div', { class: 'muted' }, `${pct(c.size / cl.corpus.passages)} of passages`))));
  }

  function passage(p, blind) {   // names masked first, so the cluster can be judged blind and nothing is given away by accident
    const ep = `${title(p.show)}, season ${p.season}, episode ${p.id.split('/')[2]}`;
    return h('li', {}, p.masked, p.unclear ? h('span', { class: 'muted' }, ' (could as well be in another group)') : null,
      h('details', {}, h('summary', { class: 'muted' }, blind ? 'Which show? (gives away part of the plot)' : 'Original text'),
        h('p', {}, h('strong', {}, ep), ' ', tag({ tag: 'fact', source: p.url, reason: 'Wikipedia text, CC BY-SA 4.0; split, wording unchanged' })), h('p', {}, p.text)));
  }

  function drawDetail() {
    const c = picked(), st = store.get();
    if (c == null) return put(detail, h('p', { class: 'muted' }, 'Tap a name to read its passages.'));
    const cur = st.sel.at(-1), own = cur && cl.shows[cur];
    const list = own ? cl.passages.filter(p => p.show === cur && p.c === c) : cl.clusters[c].typical.map(id => by[id]);
    const rows = Object.entries(cl.shows).sort((a, b) => b[1].share[c] - a[1].share[c]), t = cl.clusters[c].tests;
    put(detail, 
      h('h3', {}, key(c), nameOf(c), own ? ` in ${title(cur)}` : ': the most typical passages'),
      !list.length ? h('p', {}, 'No passage of this show is here.')
        : !own ? h('ul', { class: 'pt-passages' }, list.map(p => passage(p, true)))
          // The show is known here, so a masked passage still gives things away: folded until that season is marked as seen.
          : [...new Set(list.map(p => p.season))].map(n => { const l = list.filter(p => p.season === n);
            return h('details', { open: n <= st.spoilers }, h('summary', {}, `Season ${n}: ${l.length} passage${l.length > 1 ? 's' : ''} (gives away season ${n})`), h('ul', { class: 'pt-passages' }, l.map(p => passage(p, false)))); }),
      h('h3', {}, 'How much of each show is this ', tag(cl.evidence)),
      rows.map(([id, s]) => h('div', { class: 'pt-row' }, showName(id), h('div', { style: 'display:flex;align-items:center;gap:6px' },
        h('span', { style: `width:${s.share[c] * 85}%;height:12px;border-radius:0 4px 4px 0;background:${color(c)}` }), h('span', {}, pct(s.share[c]))))),
      h('h3', {}, 'Does it hold?'),
      h('p', {}, `Found again at ${pct(t.reseed)} overlap from other random starts, ${pct(t.second_model)} by a second model (${pct(t.show_only)} is what knowing the show alone would give) and ${pct(t.quarter_dropped)} with a quarter of the shows gone. `,
        `Two larger models, not used to choose anything, find it at ${Object.values(t.witnesses).map(pct).join(' and ')}. `,
        Math.min(...Object.values(t.witnesses)) < 0.4 ? h('strong', {}, 'One of them draws this line somewhere else.') : ''));
  }

  function drawChosen() {
    const st = store.get();
    if (!st.sel.length) return put(chosen);
    put(chosen, st.sel.flatMap(id => {
      const s = cl.shows[id];
      if (!s) return [h('h3', {}, title(id)), h('p', {}, `Wikipedia has no episode summaries for ${title(id)}, so it is not here. We did not write any to fill the gap.`)];
      const cover = cl.corpus.coverage[id].wikipedia, felt = data.feelings[id]?.periods || [];
      return [h('h3', {}, `${title(id)}, season by season `, tag(cl.evidence)),
        h('p', {}, 'Mostly ', h('strong', {}, nameOf(s.lead)), ', then ', h('strong', {}, nameOf(s.counter)), '.'),
        ...Object.entries(cover).map(([n, c]) => h('div', { class: 'pt-row' },
          h('span', {}, `Season ${n}`, h('span', { class: 'muted' }, c.with_text < c.episodes ? ` (${c.with_text} of ${c.episodes} episodes)` : '')),
          s.seasons[n] ? bar(s.seasons[n].share, s.seasons[n].n) : h('span', { class: 'muted' }, 'no summaries'))),
        h('p', { class: 'muted' }, `Each season is ${Math.min(...Object.values(s.seasons).map(x => x.n))} to ${Math.max(...Object.values(s.seasons).map(x => x.n))} passages, so a change of 10 or 20 points can be chance. Pale: fewer than ${FEW}.`),
        felt.length ? h('p', {}, 'Scored by hand: ', felt.map(p => `${p.seasons === 'all' ? '' : `season ${p.seasons} `}${p.lead}, countered by ${p.counter}`).join('; '), '. ', tag({ tag: 'judged', reason: 'Hand-scored feelings from data/feelings, for comparison only.' })) : ''];
    }));
  }

  function drawAll() {
    const rosters = data.meta.rosters.map(r => ({ ...r, s: cl.slates[r.id] })).filter(r => r.s);
    put(all, h('h3', {}, 'Every show ', tag(cl.evidence)), legend(),
      ...rosters.flatMap(r => [
        h('h3', {}, r.name), h('div', { class: 'pt-row' }, h('strong', {}, 'Average show'), bar(r.s.share, 99)),
        ...[...r.s.shows].sort((a, b) => cl.shows[a].lead - cl.shows[b].lead || Math.max(...cl.shows[b].share) - Math.max(...cl.shows[a].share)).map(id => h('div', { class: 'pt-row' }, showName(id), bar(cl.shows[id].share, cl.shows[id].n)))]),
      h('p', { class: 'muted' }, `Not here, because Wikipedia has no episode summaries: ${cl.corpus.missing.map(title).join(', ')}.`));
  }

  function drawFixed() {
    const F = cl.feelings, L = cl.ladder, hits = F.rho.flatMap((r, c) => r.map((v, e) => ({ c, e, v, p: F.p[c][e] }))).filter(x => x.p < 0.05);
    const gaps = cl.clusters.filter(c => cl.slate_gap.p[c.id] < 0.05);
    put(fixed,
      h('p', {}, h('strong', {}, 'Slates: '), gaps.length ? gaps.map(c => `${nameOf(c.id)} fills ${pct(cl.slates['apple-tv'].share[c.id])} of the average Apple show here and ${pct(cl.slates.hbo.share[c.id])} of the average HBO show (p = ${cl.slate_gap.p[c.id]})`).join('; ') + '. We chose these shows by hand, so that may be our doing.' : 'no gap beyond chance.', ' ', tag(cl.evidence)),
      h('p', {}, h('strong', {}, 'Hand-scored feelings: '), `the groups cut across them. ${hits.length} of ${F.rho.flat().length} pairs beyond chance${hits.length ? `: ${hits.map(x => `${nameOf(x.c)} with ${ELEMENTS[x.e]} (${x.v.toFixed(2)}, p = ${x.p})`).join('; ')}` : ''}.`),
      h('h3', {}, 'How much of this is just “which show is it”?'),
      h('p', {}, 'Share of a passage’s ten nearest passages that come from the same show or world. ', `Chance is ${pct(cl.chance_same_world)}.`),
      L.map(s => h('div', { class: 'pt-row' }, h('span', {}, s.step), h('div', { style: 'display:flex;align-items:center;gap:6px' }, h('span', { style: `width:${s.same_world * 85}%;height:12px;border-radius:0 4px 4px 0;background:var(--ink2)` }), pct(s.same_world)))),
      h('p', { class: 'muted' }, `The groups use the third step. Masked there: every name, and ${cl.masked.own_words} words that belong to one show or world, such as ${cl.masked.examples.slice(0, 8).join(', ')}.`),
      h('h3', {}, 'What can be trusted here'),
      h('ul', {},
        h('li', {}, `${cl.clusters.filter(c => c.holds).length} broad groups hold. Cut finer, they come apart: ${cl.sweep.filter(s => s.k > cl.clusters.length).map(s => `${s.holds} of ${s.k}`).join(', ')} hold. Shuffled numbers gave ${Math.max(...cl.shuffled.map(s => s.holds))} in ${cl.shuffled.length} tries.`),
        h('li', {}, h('strong', {}, `When each show’s own average is taken out, ${Math.max(...cl.sweep_show_removed.map(s => s.holds)) || 'none'} hold. `), 'So the groups are largely kinds of show. Inside a show, passages shade into each other without clear kinds.'),
        h('li', {}, `Knowing only the show, you would guess a passage’s group right ${pct(cl.guess.from_show)} of the time, against ${pct(cl.guess.without)} without.`),
        h('li', {}, 'Summaries are written by many volunteers, about plot, at different lengths. They leave out tone, jokes and silence.'),
        h('li', {}, 'Shows with more episodes had more say in where the lines fell.')),
      h('p', { class: 'muted' }, 'Passages: ', cl.corpus.licence.wikipedia, '. Each links to the exact revision.'));
  }

  const redraw = () => { drawCards(); drawDetail(); drawChosen(); drawAll(); };
  redraw(); drawFixed();
  const stop = store.subscribe((_, changed) => { if (changed.some(k => k === 'sel' || k === 'filters')) redraw(); });
  return stop;
}
