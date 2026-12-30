import { h, tag, picker, redraw } from '../../core/dom.js';
import { human } from '../../core/evidence.js';
import { json } from '../../core/data.js';
import { CHECKS, fit, passes, rank, slateHas, standing } from './rank.js';
import './style.css';

export const meta = {
  id: 'propose', title: 'Propose', question: 'What has nobody made yet?',
  guess: 'A known kind of show with one change is easier to judge than a point on a map, and some empty cells are empty for no good reason.',
  status: 'sketch', verdict: null, covers: ['show', 'proposal'],
};

const LAYER_NAMES = { hook: 'Hook', genre: 'Genre', engine: 'Engine', character_question: 'Character question', theme: 'Theme' };
const plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;

export function mount(el, ctx) {
  const { data, store, tooltip, notes } = ctx;
  let P = null, gone = false, limit = 8;
  el.append(h('p', { class: 'muted' }, 'Loading…'));
  json('proposals.json').then(d => {
    if (gone) return;
    P = d;
    if (!P) return el.replaceChildren(h('p', { class: 'error' }, 'No proposals yet. Run “npm run propose”.'));
    // Shows outside the 24 detailed ones still get a tooltip.
    data.more ??= {};
    for (const [id, x] of Object.entries(P.shows)) if (!data.shows[id] && !data.more[id] && x.title) data.more[id] = { id, ...x };
    tooltip.refresh?.();
    draw();
  }).catch(e => { console.error(e); if (!gone) el.replaceChildren(h('p', { class: 'error' }, `Proposals could not be drawn: ${e.message}`)); });

  const set = (f, jump) => { limit = 8; store.set({ filters: f }); if (jump) el.querySelector('.proposals')?.scrollIntoView({ block: 'start' }); };
  const name = (list, id) => P[list].find(x => x.id === id)?.name || human(id);
  const title = id => data.shows[id]?.title || P.shows[id]?.title || data.more?.[id]?.title || human(id);
  const show = id => tooltip.bind(h('button', { type: 'button', class: 'chip', 'data-k': `show-${id}`, 'data-show': id, 'aria-pressed': String(store.get().sel.includes(id)) }, title(id)), 'show', id);

  // The slate to fit: one of the two rosters, or titles typed in.
  function slate(st) {
    const v = st.filters['propose.slate'];
    if (!v) return null;
    if (v !== 'typed') { const r = data.meta.rosters.find(r => r.id === v); const ids = Object.keys(P.shows).filter(id => ({ 'apple-tv': 'apple' }[v] || v) === P.shows[id].studio); return { name: r?.name || v, ...slateHas(P.shows, ids), typed: [] }; }
    const typed = (st.filters['propose.titles'] || '').split(',').map(x => x.trim()).filter(Boolean), plain = t => String(t).toLowerCase().normalize('NFKD').replace(/[^a-z0-9 ]/g, '').replace(/^the /, '').trim();
    const by = Object.fromEntries(Object.keys(P.shows).map(id => [plain(title(id)), id]));
    const found = typed.map(t => by[plain(t)]);
    return { name: 'your slate', ...slateHas(P.shows, found.filter(Boolean)), typed, missing: typed.filter((_, i) => !found[i]) };
  }

  function slateBox(st, sl) {
    return h('div', {},
      h('div', { class: 'controls' },
        picker('Rank for', [['', 'no slate'], ...data.meta.rosters.map(r => [r.id, r.name]), ['typed', 'titles I type']], st.filters['propose.slate'] || '', v => set({ 'propose.slate': v || null })),
        st.filters['propose.slate'] === 'typed' ? h('form', { class: 'titles', onsubmit: e => { e.preventDefault(); set({ 'propose.titles': e.target.elements.t.value || null }); } },
          h('input', { name: 't', 'data-k': 'titles', 'aria-label': 'Titles on the slate, with commas between', placeholder: 'Titles, with commas between', value: st.filters['propose.titles'] || '' }), h('button', {}, 'Rank')) : null),
      sl ? h('p', { class: 'muted' }, sl.known.length ? `What ${sl.name} lacks rests on ${plural(sl.known.length, 'show')} whose parents and twist are recorded. ` : 'No show on this slate has its parents and twist recorded, so nothing can be ranked by it. ',
        sl.missing?.length ? `Not found: ${sl.missing.join(', ')}. ` : '',
        tag({ tag: 'calculated', method: 'A proposal gets one point if the slate has no show from that kind of parent, and one if it has none with that twist. Counts only; it does not know what the slate wants.' })) : null, sl ? castLead(st.filters['propose.slate']) : null);
  }

  function castLead(which) {
    const c = P.report?.casting_lead, me = c?.[which], other = c && Object.entries(c).find(([k, x]) => k !== which && x?.of);
    if (!me?.of || !other) return null;
    const nm = id => data.meta.rosters.find(r => r.id === id)?.name || id;
    return h('p', { class: 'muted' }, h('strong', {}, 'A lead, not a finding: '), `since ${c.since}, ${nm(which)} cast a little-known ensemble in ${me.n} of ${me.of} English-language live-action shows, ${nm(other[0])} in ${other[1].n} of ${other[1].of}. It does not change the ranking. `, tag(c.evidence));
  }

  function grid(st) {
    const K = st.filters['propose.kind'], T = st.filters['propose.twist'];
    const real = Object.fromEntries(Object.entries(P.cells).map(([k, c]) => [k, c.ids])), made = {}, never = new Set(P.match);
    for (const p of P.proposals) (made[`${p.kind}/${p.twist}`] ??= []).push(p);
    return [h('p', { class: 'muted' }, 'Rows: the kind of show it comes from. Columns: the one change. A number counts real shows. ', h('b', { class: 'cellkey new' }, '+'), ' nobody has made it, and there is a proposal. ', h('b', { class: 'cellkey' }, '·'), ' empty, no proposal yet. ', h('b', { class: 'cellkey' }, '×'), ' empty because no such show has what the change starts from. ',
      'With this few shows, almost no gap is bigger than chance: an empty cell is a place to look, not a finding. ',
      tag(P.evidence?.grid || { tag: 'judged', reason: 'Parents and twists were assigned by a model.' })),
    h('div', { class: 'scroll gridbox' }, h('table', { class: 'cells' },
      h('thead', {}, h('tr', {}, h('td'), P.twists.map(t => h('th', { scope: 'col', title: t.says, class: t.id === T ? 'on' : null }, h('button', { type: 'button', 'data-k': `t-${t.id}`, 'aria-pressed': String(t.id === T), onclick: () => set({ 'propose.twist': t.id === T ? null : t.id, 'propose.pick': null }) }, h('span', {}, t.name)))))),
      h('tbody', {}, P.kinds.map(k => h('tr', {},
        h('th', { scope: 'row', class: k.id === K ? 'on' : null }, h('button', { type: 'button', 'data-k': `k-${k.id}`, 'aria-pressed': String(k.id === K), onclick: () => set({ 'propose.kind': k.id === K ? null : k.id, 'propose.pick': null }) }, k.name)),
        P.twists.map(t => {
          const key = `${k.id}/${t.id}`, n = real[key]?.length || 0, m = made[key]?.length || 0, on = k.id === K && t.id === T, mine = (real[key] || []).some(id => st.sel.includes(id));
          return h('td', {}, h('button', { type: 'button', 'data-k': key, class: `${n ? 'real' : m ? 'new' : 'none'}${mine ? ' mine' : ''}`, 'aria-pressed': String(on),
            'aria-label': `${k.name}, ${t.name}: ${n ? plural(n, 'real show') : never.has(key) ? 'empty, nothing to change' : 'empty'}${m ? `, ${plural(m, 'proposal')}` : ''}`,
            onclick: () => set(on ? { 'propose.kind': null, 'propose.twist': null, 'propose.pick': null } : { 'propose.kind': k.id, 'propose.twist': t.id, 'propose.pick': null }, !on) }, n || (m ? '+' : never.has(key) ? '×' : '·')));
        }))))))];
  }

  function lineage(id) {
    const x = P.shows[id];
    if (!x?.parents?.length) return h('p', { class: 'muted' }, `${title(id)}: no parent recorded${x ? ', it is among the earliest shows here' : ''}.`);
    const ps = x.parents;
    return h('p', {}, h('strong', {}, title(id)), ': ', x.twist_text || 'no twist recorded.', ' ', x.twist ? `The change: ${name('twists', x.twist).toLowerCase()}. ` : 'The change is on no list. ', x.clear === false ? 'Two readers disagreed on it. ' : '', tag(x.evidence), h('br'), 'Parents, best first: ', ps.map(p => show(p.id)),
      x.kind && x.twist ? h('button', { type: 'button', class: 'link', onclick: () => set({ 'propose.kind': x.kind, 'propose.twist': x.twist, 'propose.pick': null }) }, 'show its cell') : null);
  }

  const toneName = id => P.tones?.find(t => t.id === id)?.name || human(id);
  function flip(p) { // same parent, opposite tone
    const want = P.tones?.find(t => t.id === p.tone)?.opposite, l = P.proposals.filter(q => q.kind === p.kind && q.tone === want);
    return l.find(q => q.twist === p.twist) || l[0];
  }

  const marks = v => CHECKS.map(([, label, f]) => { const ok = f(v); return h('span', { class: ok == null ? 'na' : ok ? 'yes' : 'no' }, `${ok == null ? '?' : ok ? '✓' : '✗'} ${label}`); });

  // Why to doubt one version. v is a first version or a rewrite; p is the proposal, for its parent, twist and tone.
  function doubts(p, v) {
    const c = v.checks || {};
    return [
      c.copy?.is_copy ? ['A copy: ', `a fresh reader, not told what it was, said “${c.copy.title}”, ${c.copy.sure}% sure.`, c.copy.evidence]
        : c.copy?.title ? ['', `Reminds a fresh reader of ${c.copy.title} (${c.copy.sure}% sure it is that show).`, c.copy.evidence] : null,
      c.nearest?.too_close ? ['Close to an existing show: ', `${c.nearest.title}${c.nearest.is_parent ? ', its own parent' : ''}.`, c.nearest.evidence] : null,
      c.readback && !c.readback.twist_hit ? ['The change does not come through: ', `read back as ${c.readback.twist ? name('twists', c.readback.twist).toLowerCase() : 'a change on no list'}. ${steady()}`, c.readback.evidence] : null,
      c.readback && c.readback.parent_hit === false ? ['The parent does not come through: ', `a reader did not name ${title(p.parent)}, and the parent finder says ${c.readback.found[0]}.`, c.readback.evidence] : null,
      c.tone && !c.tone.hit ? ['The tone does not come through: ', `asked for ${toneName(p.tone)}, read as ${c.tone.read}.`, c.tone.evidence] : null,
      v !== p && c.why_empty ? [c.why_empty.kind === 'none' ? 'What a new reader says: ' : 'What a new reader still objects: ', c.why_empty.text, c.why_empty.evidence]
        : c.why_empty ? [c.why_empty.kind === 'none' ? 'Why nobody has made it: ' : 'Why it may be empty: ', c.why_empty.text, c.why_empty.evidence] : null,
    ].filter(Boolean);
  }
  const doubtList = l => l.length ? [h('h4', {}, 'Reasons to doubt it'), h('ul', {}, l.map(([a, b, ev]) => h('li', {}, h('strong', {}, a), b, ' ', ev ? tag(ev) : null)))] : null;

  // First version, the objection, the rewrite: side by side when there is room.
  function versions(p) {
    const s = p.second, o = s.checks.objection, held = { no: 'gone', partly: 'partly answered', yes: 'still holds' }[o.holds] || o.holds;
    return h('div', { class: 'versions' },
      h('div', {}, h('h4', {}, 'First version'), h('p', {}, p.text, ' ', tag(p.evidence?.text)), h('p', { class: 'marks' }, marks(p))),
      h('div', { class: 'objection' }, h('h4', {}, 'The objection'), h('p', {}, p.checks.why_empty.text, ' ', tag(p.checks.why_empty.evidence)),
        h('p', {}, h('strong', {}, `Now ${held}. `), o.because ? `${o.because}. `.replace(/\.\. $/, '. ') : '', tag(o.evidence)), h('p', { class: 'muted' }, `What changed: ${s.answer} `, tag(s.evidence.answer))),
      h('div', {}, h('h4', {}, 'Rewrite'), h('p', {}, s.text, ' ', tag(s.evidence.text)), h('p', { class: 'marks' }, marks(s))));
  }

  function card(p, sl, open) {
    const v = standing(p), c = v.checks || {}, has = sl && sl.known.length ? sl : null, casting = v.casting || p.casting;
    return h('article', { class: `proposal${open ? ' on' : ''}${c.copy?.is_copy ? ' copy' : ''}`, 'data-pick': p.id },
      h('h3', {}, h('button', { type: 'button', class: 'plain', 'data-k': `p-${p.id}`, 'aria-expanded': String(open), onclick: () => store.set({ filters: { 'propose.pick': open ? null : p.id } }) }, v.lineage)),
      h('p', { class: 'from' }, h('b', { class: 'fiction' }, 'Fiction'), ' From ', show(p.parent), ` · ${name('twists', p.twist)} · ${toneName(p.tone)} `, tag(v.evidence?.lineage)),
      open && p.second ? [p.stands === 'first' ? h('p', {}, h('strong', {}, 'The rewrite was stopped: '), `${(p.braked || []).join(', and ')}. The first version stands.`) : null, versions(p)]
        : [h('p', {}, v.text, ' ', tag(v.evidence?.text)), h('p', { class: 'marks' }, marks(v), has ? h('span', { class: 'fit' }, ['has both the parent and the twist already', !has.kinds[p.kind]?.length ? 'new kind of parent for it' : 'new twist for it', 'new parent and new twist for it'][fit(p, has)]) : null)],
      !open && p.second && p.stands === 'second' ? h('p', { class: 'muted' }, `Rewritten once. The objection, “${p.checks.why_empty.text}”, is ${{ no: 'gone', partly: 'partly answered', yes: 'still there' }[c.objection.holds]}. `, tag(c.objection.evidence)) : null,
      p.arm === 'other_tone' ? h('p', { class: 'muted' }, 'Written as an opposite-tone version of another proposal. ', rare()) : null,
      doubtList(doubts(p, v)),
      open ? [
        h('dl', {}, Object.entries(LAYER_NAMES).map(([k, n]) => v.layers?.[k] ? [h('dt', {}, n), h('dd', {}, v.layers[k])] : null)), tag(v.evidence?.layers),
        casting?.known ? h('div', {}, h('h4', {}, 'The kind of lead shows like it had'),
          h('p', {}, `Of the ${plural(casting.known, 'nearest show')} where it is known, ${casting.film} had a lead known from film. Usual: about ${Math.round(casting.usual_film * 10)} in 10. `, tag(casting.evidence)),
          h('ul', {}, casting.examples.map(x => h('li', {}, show(x.id), x.kind, x.shape ? h('span', { class: 'muted' }, `; cast: ${x.shape}`) : null))), casting.parent || casting.parent_shape ? h('p', { class: 'muted' }, `Its parent, ${title(p.parent)}: ${[casting.parent, casting.parent_shape && `cast: ${casting.parent_shape}`].filter(Boolean).join('; ')}.`) : null,
          h('p', { class: 'muted' }, 'A description of what was done, not a suggestion of anyone.')) : null,
        c.nearest ? h('p', {}, 'Nearest existing show: ', show(c.nearest.id), ` closeness ${Number(c.nearest.sim).toFixed(2)} `, tag(c.nearest.evidence)) : null] : null,
      h('p', { class: 'controls' }, h('button', { type: 'button', onclick: () => { store.set({ filters: { 'propose.pick': p.id } }); notes.open({ about: `Proposal ${p.id}: ${v.lineage}` }); } }, 'Keep with a sentence'),
        p.tone ? flip(p) ? h('button', { type: 'button', onclick: () => { const q = flip(p); set({ 'propose.kind': q.kind, 'propose.twist': q.twist, 'propose.tone': null, 'propose.pick': q.id }, true); } }, `Same parent, opposite tone${flip(p).twist === p.twist ? '' : ', another twist'} (a rare move)`) : h('span', { class: 'muted' }, 'No proposal yet with the opposite tone') : null,
        open ? null : h('button', { type: 'button', onclick: () => store.set({ filters: { 'propose.pick': p.id } }) }, p.second ? 'Both versions' : 'More')));
  }

  // Turning a parent's tone round is not one of the common changes.
  function rare() {
    const r = P.report?.tone_change, f = x => `${x.clear_flips} of ${x.clear_pairs}`;
    return r ? [r.enough ? `Rare in real descent: a clear flip in ${f(r.wonder)} for wonder and ${f(r.dread)} for dread. ` : 'Rare in real descent: real shows mostly keep the tone of the show they come from. ', tag(r.evidence)] : [];
  }

  const leadKind = p => { const c = standing(p).casting || p.casting; return c?.known ? `${c.film} of ${c.known} near shows had a lead known from film` : 'not known'; };
  const steady = () => { const s = P.report?.steady; return s ? `Reading a change back is not steady: ${s.read_back_before - s.still} of ${s.read_back_before} were “lost” on a second reading of untouched texts. ` : ''; };

  function shortlist(st) {
    const ten = (P.shortlist || []).map(id => P.proposals.find(p => p.id === id)).filter(Boolean), r = P.report?.rewrite, plain = P.report?.second;
    if (!ten.length) return null;
    const clean = ten.filter(p => passes(standing(p)) === CHECKS.length).length;
    return h('details', { class: 'shortlist', open: st.filters['propose.short'] !== 'off', ontoggle: e => { const off = !e.target.open; if (off !== (store.get().filters['propose.short'] === 'off')) store.set({ filters: { 'propose.short': off ? 'off' : null } }); } },
      h('summary', {}, `Shortlist: the ${ten.length} strongest by the checks`),
      h('p', {}, h('b', { class: 'fiction' }, 'Fiction'), ' None of these is a real or planned show. They were written, objected to, rewritten and judged by one family of language models. No person has judged them. ',
        tag({ tag: 'calculated', method: `Rewrites whose objection is gone, not a copy, not too close. ${clean} pass all five checks; the rest miss one, named on the row. Then: no new objection from a fresh reader, then distance from existing shows. One for each parent, two for each change at most.` })),
      h('ol', {}, ten.map(p => { const v = standing(p), miss = CHECKS.filter(([, , f]) => f(v) !== true).map(([, l]) => l); return h('li', { 'data-short': p.id },
        h('button', { type: 'button', class: 'plain', 'data-k': `s-${p.id}`, onclick: () => set({ 'propose.pick': p.id, 'propose.kind': null, 'propose.twist': null, 'propose.tone': null }, true) }, v.lineage),
        h('p', {}, v.text, ' ', tag(v.evidence.text)),
        h('dl', {}, h('dt', {}, 'Parent'), h('dd', {}, show(p.parent)), h('dt', {}, 'Twist'), h('dd', {}, name('twists', p.twist)), h('dt', {}, 'Tone'), h('dd', {}, toneName(p.tone)),
          h('dt', {}, 'Answered'), h('dd', {}, p.checks.why_empty.text, ' ', tag(p.checks.why_empty.evidence)), h('dt', {}, 'Still said'), h('dd', {}, v.checks.why_empty.text, ' ', tag(v.checks.why_empty.evidence)),
          h('dt', {}, 'Lead'), h('dd', {}, `${leadKind(p)} `, tag((v.casting || p.casting).evidence)), h('dt', {}, 'Checks'), h('dd', {}, miss.length ? h('span', { class: 'marks' }, h('span', { class: 'no' }, `✗ ${miss.join(', ')}`)) : '✓ all five'))); })),
      r ? h('p', { class: 'muted' }, `Of ${r.n} pitches with an objection, each rewritten twice, ${r.stands} have a rewrite in use; for ${r.objection_gone} the objection is gone. Elsewhere the rewrite lost the change or the parent, or came too close to a real show, and the first version stands. Rewritten without being told the objection, ${plain.objection.rewritten_without_it.gone} of ${plain.objection.rewritten_without_it.n} lost it. ${steady()}`) : null);
  }

  // A proposal from an earlier set, reached from a kept note.
  function old(p) {
    return h('article', { class: 'proposal on', 'data-pick': p.id }, h('p', { class: 'standin' }, `From an earlier set: ${p.set}. It is kept so that notes still open it.`),
      h('h3', {}, p.lineage), h('p', { class: 'from' }, h('b', { class: 'fiction' }, 'Fiction'), ` From ${p.parent_title || p.parent} · ${p.twist_name || p.twist} · ${toneName(p.tone)}`), h('p', {}, p.text, ' ', tag(p.evidence?.text)), h('p', { class: 'marks' }, marks(p)),
      h('ul', {}, p.checks?.why_empty ? h('li', {}, p.checks.why_empty.text, ' ', tag(p.checks.why_empty.evidence)) : null));
  }

  function list(st, sl) {
    const K = st.filters['propose.kind'], T = st.filters['propose.twist'], pick = st.filters['propose.pick'];
    const here = P.proposals.filter(p => (!K || p.kind === K) && (!T || p.twist === T) && (!st.filters['propose.tone'] || p.tone === st.filters['propose.tone'])), has = sl?.known.length ? sl : null;
    let rows = rank(here, has);
    const chosen = P.proposals.find(p => p.id === pick);
    if (chosen) rows = [chosen, ...rows.filter(p => p !== chosen)]; // a reopened note shows its proposal first
    const inCell = K || T ? Object.entries(P.cells).filter(([k]) => (!K || k.startsWith(`${K}/`)) && (!T || k.endsWith(`/${T}`))).flatMap(([, c]) => c.ids) : [];
    const tw = P.twists.find(t => t.id === T), survivors = here.filter(p => !standing(p).checks?.copy?.is_copy).length, gone = !chosen && pick ? (P.archived || []).find(p => p.id === pick) : null;
    return [
      h('h2', {}, K || T ? [K ? name('kinds', K) : 'Any parent', T ? `, but: ${name('twists', T).toLowerCase()}` : ''] : 'All proposals'),
      tw ? h('p', {}, tw.says, tw.holds ? '' : ' Blind sorters do not agree well enough on this change, or it is rare: hold it loosely.') : null,
      K || T ? h('p', {}, inCell.length ? ['Made already: ', inCell.slice(0, 14).map(show), inCell.length > 14 ? ` and ${inCell.length - 14} more` : ''] : K && T ? P.match.includes(`${K}/${T}`) ? 'Empty, and a reader found no such show that has what the change starts from.' : 'Nobody in this dataset has made it. That is a gap in what we recorded, not proof that it does not exist.' : 'No real show here.') : null,
      here.length ? h('p', { class: 'muted' }, `${plural(here.length, 'proposal')}, ${survivors} not recognised as a renamed show. All are fiction. Order: copies last, ${has ? 'then what the slate lacks, ' : ''}then checks passed, then distance from existing shows. ${steady()}`)
        : h('p', { class: 'muted' }, K && T ? 'No proposal has been written for this cell yet.' : 'No proposal here yet.'),
      gone ? old(gone) : null,
      rows.slice(0, limit).map(p => card(p, sl, p.id === pick)),
      rows.length > limit ? h('button', { type: 'button', onclick: () => { limit += 12; draw(); } }, `Show more (${rows.length - limit})`) : null,
    ];
  }

  function draw() {
    if (!P) return;
    const st = store.get(), sl = slate(st);
    redraw(el,
      P.pool?.wide ? null : h('p', { class: 'standin' }, `Rests on ${P.pool?.shows} Apple and HBO shows only. A show’s parent here is the closest earlier one among them, so most real parents are missing.`),
      shortlist(st),
      h('div', { class: 'controls' },
        picker('Kind of parent', [['', 'any'], ...P.kinds.map(k => [k.id, k.name])], st.filters['propose.kind'] || '', v => set({ 'propose.kind': v || null, 'propose.pick': null })),
        picker('Twist', [['', 'any'], ...P.twists.map(t => [t.id, t.name])], st.filters['propose.twist'] || '', v => set({ 'propose.twist': v || null, 'propose.pick': null })),
        P.tones ? picker('Tone', [['', 'any'], ...P.tones.map(t => [t.id, t.name])], st.filters['propose.tone'] || '', v => set({ 'propose.tone': v || null, 'propose.pick': null })) : null),
      slateBox(st, sl), st.sel.map(lineage),
      h('details', { class: 'gridwrap', open: st.filters['propose.grid'] !== 'off', ontoggle: e => { const off = !e.target.open; if (off !== (store.get().filters['propose.grid'] === 'off')) store.set({ filters: { 'propose.grid': off ? 'off' : null } }); } }, h('summary', {}, 'The grid: what has been made, and what has not'), grid(st)),
      h('div', { class: 'proposals' }, list(st, sl)));
  }
  const stop = store.subscribe((_, changed) => { if (changed.some(k => ['sel', 'filters'].includes(k))) draw(); });
  return () => { gone = true; stop(); };
}
