// What keeps happening across the shows, found in episode summaries we did not write. Built by scripts/clusters.
import { h, tag } from '../../core/dom.js';
import { json } from '../../core/data.js';
import { ELEMENTS } from '../../core/evidence.js';

export const meta = {
  id: 'patterns', title: 'Patterns',
  question: 'What keeps happening across these shows, if nobody picks the labels first?',
  guess: 'Plot summaries will sort by what happens, not by how it feels.',
  status: 'sketch', verdict: null, covers: ['show', 'season'],
};

const COLORS = ['#008a17', '#ee7fac', '#f2a600', '#6a4ce2', '#00b894', '#ec4647', '#257de0', '#f47230'];
const DARK = new Set(['#008a17', '#6a4ce2', '#ec4647', '#257de0']);
const FEW = 8;                 // a season with fewer passages than this is too thin to read
const put = (node, ...kids) => node.replaceChildren(...kids.flat(Infinity).filter(k => k != null && k !== false && k !== ''));
const pct = x => `${Math.round(x * 100)}%`;
const css = `
.pt-pick { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 250px), 1fr)); gap: 8px; }
.pt-pick > div { border: 1px solid var(--line); border-top: 5px solid var(--c); border-radius: 4px; padding: 8px 10px; }
.pt-pick > div.on { border-color: var(--ink); border-top-color: var(--c); }
.pt-pick button.name { border: 0; padding: 6px 0; font-weight: 600; text-align: left; min-height: 36px; }
.pt-bar { display: flex; gap: 2px; height: 22px; min-width: 0; } .pt-bar span { font-size: 12px; line-height: 22px; text-align: center; overflow: hidden; white-space: nowrap; }
.pt-bar.thin { opacity: .45; } .pt-bar span:first-child { border-radius: 4px 0 0 4px; } .pt-bar span:last-child { border-radius: 0 4px 4px 0; }
.pt-row { display: grid; grid-template-columns: minmax(96px, 190px) 1fr; gap: 8px; align-items: center; margin: 3px 0; font-size: 14px; }
.pt-row > button { text-align: left; padding: 4px 6px; border-color: transparent; overflow-wrap: anywhere; } .pt-row > button[aria-pressed=true] { border-color: var(--ink); }
.pt-key { display: inline-block; width: 11px; height: 11px; border-radius: 2px; margin-right: 5px; }
.pt-legend { display: flex; flex-wrap: wrap; gap: 2px 14px; font-size: 13px; }
.pt-map { position: relative; height: clamp(260px, 46vh, 520px); border: 1px solid var(--line); border-radius: 4px; } .pt-map canvas { width: 100%; height: 100%; display: block; }
.pt-wide { overflow-x: auto; } .pt-wide table { border-collapse: collapse; font-size: 13px; } .pt-wide th, .pt-wide td { padding: 4px 8px; text-align: right; border-bottom: 1px solid var(--line); font-weight: 400; } .pt-wide th:first-child { text-align: left; }
.pt-passages li { margin: 0 0 10px; max-width: 75ch; }`;

export function mount(el, ctx) {
  let clean = () => {}, gone = false;
  el.append(h('p', {}, 'Loading the passages…'));
  json('clusters.json').then(cl => {
    if (gone) return;
    el.replaceChildren();
    if (!cl) el.append(h('p', { class: 'error' }, 'No clusters yet. Run “npm run corpus”, then “npm run clusters”.'));
    else clean = draw(el, ctx, cl);
  }).catch(e => { console.error(e); if (!gone) el.replaceChildren(h('p', { class: 'error' }, `This tab failed to draw: ${e.message}`)); });
  return () => { gone = true; clean(); };
}

function draw(el, { data, store, tooltip }, cl) {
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
  const cards = h('div', { class: 'pt-pick' }), detail = h('div'), chosen = h('div'), all = h('div'), mapBox = h('div', { class: 'pt-map' }), mapNote = h('p', { class: 'muted' });
  const fixed = h('div');
  el.append(h('style', {}, css),
    h('p', {}, `${cl.corpus.passages} passages of Wikipedia plot summary from ${cl.corpus.shows} shows, sorted by a program that saw no titles, no platforms and none of our labels. `, tag(cl.evidence)),
    h('p', {}, h('strong', {}, 'These are kinds of event, not feelings. '), `They were named afterwards. Only ${pct(cl.names_a_feeling)} of the passages use a feeling word at all.`),
    cards, chosen, detail, all, h('h2', {}, 'Every passage as a dot'), mapBox, mapNote, fixed);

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
      h('h2', {}, key(c), nameOf(c), own ? ` in ${title(cur)}` : ': the most typical passages'),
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
      if (!s) return [h('h2', {}, title(id)), h('p', {}, `Wikipedia has no episode summaries for ${title(id)}, so it is not here. We did not write any to fill the gap.`)];
      const cover = cl.corpus.coverage[id].wikipedia, felt = data.feelings[id]?.periods || [];
      return [h('h2', {}, `${title(id)}, season by season `, tag(cl.evidence)),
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
    put(all, h('h2', {}, 'Every show ', tag(cl.evidence)), legend(),
      ...rosters.flatMap(r => [
        h('h3', {}, r.name), h('div', { class: 'pt-row' }, h('strong', {}, 'Average show'), bar(r.s.share, 99)),
        ...[...r.s.shows].sort((a, b) => cl.shows[a].lead - cl.shows[b].lead || Math.max(...cl.shows[b].share) - Math.max(...cl.shows[a].share)).map(id => h('div', { class: 'pt-row' }, showName(id), bar(cl.shows[id].share, cl.shows[id].n)))]),
      h('p', { class: 'muted' }, `Not here, because Wikipedia has no episode summaries: ${cl.corpus.missing.map(title).join(', ')}.`));
  }

  // ---- the map: flat only, one dot per passage, and a path through a picked show's seasons ----
  const canvas = h('canvas', { role: 'img', 'aria-label': 'Map of all passages. The bars above say the same in numbers.' }); mapBox.append(canvas);
  let at = [], hover = null;
  function drawMap() {
    const W = mapBox.clientWidth, H = mapBox.clientHeight, g = canvas.getContext('2d'), st = store.get(), c = picked();
    if (!W) return;
    canvas.width = W * devicePixelRatio; canvas.height = H * devicePixelRatio; g.setTransform(devicePixelRatio, 0, 0, devicePixelRatio, 0, 0);
    const X = p => W / 2 + p[0] * (W / 2 - 14), Y = p => H / 2 - p[1] * (H / 2 - 14), shown = st.sel.filter(id => cl.shows[id]);
    at = cl.passages.map(p => ({ p, x: X(p.xy), y: Y(p.xy), on: shown.length ? shown.includes(p.show) : c == null || p.c === c }));
    for (const d of [...at].sort((a, b) => a.on - b.on)) {
      g.globalAlpha = d.on ? 0.85 : 0.13; g.fillStyle = color(d.p.c); g.beginPath(); g.arc(d.x, d.y, d.on ? 4 : 3, 0, 7); g.fill();
      if (d.p === hover) { g.globalAlpha = 1; g.strokeStyle = '#191919'; g.lineWidth = 2; g.stroke(); }
    }
    g.globalAlpha = 1; g.font = '600 12px system-ui, sans-serif'; g.textBaseline = 'middle';
    for (const id of shown) {
      const pts = Object.entries(cl.shows[id].seasons).filter(([, s]) => s.n >= FEW).map(([n]) => { const l = cl.passages.filter(p => p.show === id && p.season === +n); return [n, [0, 1].map(i => l.reduce((a, p) => a + p.xy[i], 0) / l.length)]; });
      g.strokeStyle = '#191919'; g.lineWidth = 2; g.beginPath(); pts.forEach(([, p], i) => (i ? g.lineTo(X(p), Y(p)) : g.moveTo(X(p), Y(p)))); g.stroke();
      for (const [n, p] of pts) {
        g.fillStyle = '#fff'; g.beginPath(); g.arc(X(p), Y(p), 9, 0, 7); g.fill(); g.stroke();
        g.fillStyle = '#191919'; g.textAlign = 'center'; g.fillText(n, X(p), Y(p)); g.textAlign = 'left';
      }
    }
    mapNote.textContent = `${shown.length ? `Bright: ${shown.map(title).join(' and ')}. Numbered circles are the middle of each season. ` : ''}`
      + `The picture keeps ${pct(cl.map_keeps)} of true neighbours side by side, so use it to get a feel, not to measure. There are no clear gaps between the groups: ${pct(cl.unclear_share)} of passages could as well be next door.`;
  }
  const near = e => { const r = canvas.getBoundingClientRect(); let b = null, m = 14; for (const d of at) { const far = Math.hypot(d.x - e.clientX + r.left, d.y - e.clientY + r.top) + (d.on ? 0 : 6); if (far < m) { b = d.p; m = far; } } return b; };
  canvas.addEventListener('pointermove', e => { if (e.pointerType !== 'mouse') return; const p = near(e); if (p !== hover) { hover = p; drawMap(); if (p) tooltip.show('show', p.show, { x: e.clientX, y: e.clientY }); else tooltip.hide(); } });
  canvas.addEventListener('pointerleave', () => { if (hover) { hover = null; tooltip.hide(); drawMap(); } });
  canvas.addEventListener('click', e => { const p = near(e); if (p) tooltip.pin('show', p.show); });

  function drawFixed() {
    const F = cl.feelings, gap = cl.slate_gap, L = cl.ladder, hbo = cl.slates.hbo, apple = cl.slates['apple-tv'];
    const hits = F.rho.flatMap((r, c) => r.map((v, e) => ({ c, e, v, p: F.p[c][e] }))).filter(x => x.p < 0.05);
    const never = [['Apple TV', apple], ['HBO', hbo]].flatMap(([n, s]) => s.share.map((x, c) => [n, c, s.touched_by[c]])).filter(x => !x[2]);
    put(fixed, 
      h('h2', {}, 'What each slate returns to ', tag(cl.evidence)),
      h('ul', {}, cl.clusters.map(c => h('li', {}, h('strong', {}, nameOf(c.id)), `: ${pct(apple.share[c.id])} of the average Apple show, ${pct(hbo.share[c.id])} of the average HBO show. `,
        `It leads ${apple.led_by[c.id]} of ${apple.shows.length} and ${hbo.led_by[c.id]} of ${hbo.shows.length}. `, gap.p[c.id] < 0.05 ? h('strong', {}, `More than chance (p = ${gap.p[c.id]}).`) : 'The gap could be chance.'))),
      h('p', {}, never.length ? `Never touched: ${never.map(([n, c]) => `${nameOf(c)} by ${n}`).join('; ')}.` : 'Neither slate leaves any of these alone. With groups this broad, that says little.'),
      h('p', { class: 'muted' }, 'We chose the shows by hand, so a gap may be our choice of shows and not the studio’s.'),
      h('h2', {}, 'Do they match the ten hand-scored feelings? ', tag({ tag: 'calculated', method: `Rank correlation across ${F.shows} shows; the p values allow for looking at every pair. The scores themselves are judged.` })),
      h('p', {}, `Mostly not. Of ${F.rho.flat().length} pairs, ${hits.length || 'none'} ${hits.length === 1 ? 'is' : 'are'} beyond chance${hits.length ? `${hits.every(x => x.p > 0.02) ? ', barely' : ''}: ${hits.map(x => `${nameOf(x.c)} with ${ELEMENTS[x.e]} (${x.v > 0 ? '+' : '−'}${Math.abs(x.v).toFixed(2)}, p = ${x.p})`).join('; ')}` : ''}. `,
        `Shows with a similar mix are ${F.whole_p < 0.05 ? 'slightly' : 'not reliably'} closer in feeling too (correlation ${F.whole_r.toFixed(2)}).`),
      h('div', { class: 'pt-wide' }, h('table', {}, h('tr', {}, h('th', {}, ''), ELEMENTS.map(e => h('th', {}, e))),
        F.rho.map((r, c) => h('tr', {}, h('th', {}, key(c), nameOf(c)), r.map((v, e) => h('td', {}, F.p[c][e] < 0.05 ? h('strong', {}, v.toFixed(2)) : v.toFixed(2))))))),
      h('h2', {}, 'How much of this is just “which show is it”?'),
      h('p', {}, 'Share of a passage’s ten nearest passages that come from the same show or world. ', `Chance is ${pct(cl.chance_same_world)}.`),
      L.map(s => h('div', { class: 'pt-row' }, h('span', {}, s.step), h('div', { style: 'display:flex;align-items:center;gap:6px' }, h('span', { style: `width:${s.same_world * 85}%;height:12px;border-radius:0 4px 4px 0;background:var(--ink2)` }), pct(s.same_world)))),
      h('p', { class: 'muted' }, `The groups use the third step. Masked there: every name, and ${cl.masked.own_words} words that belong to one show or world, such as ${cl.masked.examples.slice(0, 8).join(', ')}.`),
      h('h2', {}, 'What can be trusted here'),
      h('ul', {},
        h('li', {}, `${cl.clusters.filter(c => c.holds).length} broad groups hold. Cut finer, they come apart: ${cl.sweep.filter(s => s.k > cl.clusters.length).map(s => `${s.holds} of ${s.k}`).join(', ')} hold. Shuffled numbers gave ${Math.max(...cl.shuffled.map(s => s.holds))} in ${cl.shuffled.length} tries.`),
        h('li', {}, h('strong', {}, `When each show’s own average is taken out, ${Math.max(...cl.sweep_show_removed.map(s => s.holds)) || 'none'} hold. `), 'So the groups are largely kinds of show. Inside a show, passages shade into each other without clear kinds.'),
        h('li', {}, `Knowing only the show, you would guess a passage’s group right ${pct(cl.guess.from_show)} of the time, against ${pct(cl.guess.without)} without.`),
        h('li', {}, 'Summaries are written by many volunteers, about plot, at different lengths. They leave out tone, jokes and silence.'),
        h('li', {}, 'Shows with more episodes had more say in where the lines fell.')),
      h('p', { class: 'muted' }, 'Passages: ', cl.corpus.licence.wikipedia, '. Each links to the exact revision.'));
  }

  const redraw = () => { drawCards(); drawDetail(); drawChosen(); drawAll(); drawMap(); };
  redraw(); drawFixed();
  const watch = new ResizeObserver(drawMap); watch.observe(mapBox);
  const stop = store.subscribe((_, changed) => { if (changed.some(k => k === 'sel' || k === 'filters')) redraw(); });
  if (import.meta.env?.DEV) window.__at = id => { const d = at.find(x => x.p.show === id), r = canvas.getBoundingClientRect(); return { x: r.left + d.x, y: r.top + d.y }; };
  return () => { stop(); watch.disconnect(); tooltip.hide(); };
}
