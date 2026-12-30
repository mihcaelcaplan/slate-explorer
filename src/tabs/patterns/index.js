// Which studio would make this show, and what else tells shows apart. Axes from scripts/axes, events from scripts/clusters.
import { h, picker, tag } from '../../core/dom.js';
import { json } from '../../core/data.js';
import { css, pct, put } from './util.js';
import { drawEvents } from './events.js';
import { drawShapes } from './shapes.js';

export const meta = {
  id: 'patterns', title: 'Patterns',
  question: 'Can a program tell who made a show from its premise alone, and what else tells shows apart?',
  guess: 'Release year and genre will explain most of whatever it finds.',
  status: 'sketch', verdict: null, covers: ['show'],
};

const TESTS = [
  ['text_masked', 'Premise, names and brands hidden'], ['text_second_model', 'The same, by a second language model'],
  ['text_same_years', 'Comparing only shows from about the same year'], ['text_no_genre_words', 'Genre words hidden too'], ['text_as_written', 'Premise as written, names and all'],
  ['text_minus_facts', 'What is left once year, length, genre and format are taken out'], ['second_minus_facts', 'The same, by the second model'], ['text_minus_facts_and_wording', 'Small words and punctuation taken out as well'],
  ['text_opening', 'Opening words only, nothing about seasons or what came later'], ['text_opening_second', 'The same, by the second model'], ['opening_minus_facts', 'Opening words with the facts taken out'], ['opening_second_minus_facts', 'The same, by the second model'],
  ['only_year', 'Release year alone'], ['only_length', 'Length of the premise alone'], ['only_genre', 'Listed genres alone'], ['only_format', 'Format alone: animated, not in English, miniseries, where on the page the premise stood'], ['only_studio', 'Which studio alone'], ['only_wording', 'Small words and punctuation alone'], ['only_all_facts', 'All facts together, wording left out'],
  ['strict', 'Premise'], ['strict_second', 'Premise, second model'], ['strict_facts', 'Facts together'], ['strict_minus_facts', 'Premise with the facts taken out'], ['strict_second_minus_facts', 'The same, by the second model'],
];
const kind = k => (k.startsWith('only_') ? 'facts' : k.startsWith('strict') ? 'strict' : 'premise');
const pv = p => (p < 0.01 ? 'p < 0.01' : `p = ${p.toFixed(2)}`);
const TARGET = { studio: 'Apple or HBO', cancelled: 'Cancelled or not', one_season: 'One season or three and more' };

export function mount(el, ctx) {
  let stops = [], gone = false;
  el.append(h('p', {}, 'Loading the rosters…'));
  Promise.all(['axes.json', 'clusters.json', 'generated.json', 'shapes.json'].map(f => json(f).catch(() => null))).then(([ax, cl, gen, sh]) => {
    if (gone) return;
    el.replaceChildren(h('style', {}, css));
    if (ax) { ctx.data.more = ax.shows; ctx.tooltip.refresh(); stops.push(drawAxes(el, ctx, ax, gen)); }
    else el.append(h('p', { class: 'error' }, 'No axes yet. Run “npm run axes”.'));
    const { store } = ctx;
    // Two more sections, folded. Which one is open is kept in the address, so a finding can be reopened.
    const section = (id, name, draw, also = () => false) => {
      const body = h('div'), chosen = () => store.get().filters['patterns.open'] === id;
      const fold = h('details', { open: chosen() || also() }, h('summary', { style: 'font-size:17px;font-weight:600;padding:10px 0' }, name), body);
      fold.addEventListener('toggle', () => { if (fold.open && !chosen() && !also()) store.set({ filters: { 'patterns.open': id } }); else if (!fold.open && chosen()) store.set({ filters: { 'patterns.open': null } }); });
      stops.push(store.subscribe((_, c) => { if (c.includes('filters') && (chosen() || also())) fold.open = true; }));
      el.append(fold); stops.push(draw(body));
    };
    if (sh) section('shapes', 'How a season moves from episode to episode', b => drawShapes(b, ctx, sh));
    if (cl) section('events', 'What happens in the episodes: four kinds of event', b => drawEvents(b, ctx, cl), () => store.get().filters['patterns.c'] != null);
  }).catch(e => { console.error(e); if (!gone) el.replaceChildren(h('p', { class: 'error' }, `This tab failed to draw: ${e.message}`)); });
  return () => { gone = true; stops.forEach(f => f()); };
}

// generated.json comes from another program. Take any list of judged pitches in it, whatever wraps the list.
function pitchesIn(gen, axes) {
  const out = [];
  const walk = (x, round) => {
    if (Array.isArray(x)) x.forEach(v => walk(v, round));
    else if (x && typeof x === 'object') {
      const v = x.verdict || x;           // the generator files the judge's answer under "verdict"
      if (typeof x.text === 'string' && v.studio?.apple != null && v.axes) out.push({ id: String(x.id), title: x.title || String(x.id), text: x.text, apple: v.studio.apple, at: axes.map(a => v.axes[a.id]?.at ?? null), near: v.nearest || [], onto: v.collapse?.onto_real_show, round: x.round ?? round ?? null, aim: x.target || null, control: x.control || null });
      else for (const [k, v] of Object.entries(x)) if (v && typeof v === 'object') walk(v, x.round ?? x.n ?? round);
    }
  };
  walk(gen, null);
  return out;
}

function drawAxes(el, { data, store, tooltip }, ax, gen) {
  const css1 = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const color = { apple: css1('--blue'), hbo: css1('--orange') }, studioName = { apple: 'Apple', hbo: 'HBO' };
  const shows = Object.entries(ax.shows).map(([id, s]) => ({ id, ...s })), pitches = pitchesIn(gen, ax.axes);
  const S = ax.targets.studio?.results, good = r => r && r.p < 0.05;
  const axisName = a => a.name || `Unnamed direction ${a.id.replace('axis', '')}`;
  const coords = [{ id: 'studio', name: 'Studio score', low: 'more like HBO', high: 'more like Apple', of: s => s.apple, ok: good(S?.text_minus_facts) && good(S?.second_minus_facts) },
    ...ax.axes.map((a, i) => ({ id: a.id, name: axisName(a), low: a.low_name || 'one end', high: a.high_name || 'other end', of: s => s.at[i], ok: a.holds })),
    { id: 'year', name: 'First release', low: 'earlier', high: 'later', of: s => s.year ?? null, ok: true }];
  const chosen = (k, d) => coords.find(c => c.id === store.get().filters[k]) || coords.find(c => c.id === d) || coords[0];
  const showButton = id => tooltip.bind(h('button', { type: 'button', style: `border-left:4px solid ${color[ax.shows[id].studio]}`, 'aria-pressed': String(store.get().sel.includes(id)) }, ax.shows[id].title), 'show', id);

  const verdict = h('div'), tests = h('div'), bar = h('div', { class: 'controls' }), box = h('div', { class: 'ax-map' }), key = h('div'), picked = h('div'), ends = h('div');
  el.append(verdict, bar, box, key, picked, ends, tests);

  // ---- the answer first ----
  function sentence(t) {
    const r = ax.targets[t]?.results, T = ax.targets[t];
    if (!r) return null;
    const a = r.text_masked, m = r.text_minus_facts, m2 = r.second_minus_facts, plain = r.only_all_facts, o = r.opening_minus_facts, o2 = r.opening_second_minus_facts;
    const beyond = good(m) && good(m2), early = good(o) && good(o2);
    const head = !good(a) ? (a.p < 0.1 ? 'Not clearly. The premise is at the edge of luck.' : 'No. The premise does no better than luck.')
      : beyond && early ? 'Yes, and beyond plain facts.'
        : beyond ? 'Not fairly. The signal comes from text written after the outcome was known.'
        : plain.auc >= a.auc ? 'Yes, but plain facts do it better.'
          : 'Yes, but we cannot show that it goes beyond plain facts.';
    return h('li', {}, h('strong', {}, `${TARGET[t]}? ${head} `), `Given one show of each kind that it has never seen, it picks the right one ${pct(a.auc)} of the time. A coin gets 50%, luck can reach ${pct(a.chance_high)}, and year, length, genre and format alone get ${pct(plain.auc)}. `,
      `With those taken out, the premise keeps ${pct(m.auc)} (${pv(m.p)}); a second language model gets ${pct(m2.auc)} (${pv(m2.p)}). From the opening words alone, with nothing about seasons or later events, ${pct(o.auc)} and ${pct(o2.auc)} are left. `,
      h('span', { class: 'muted' }, `${a.positive} ${T.positive}, ${a.n - a.positive} ${T.negative}.`));
  }
  put(verdict,
    ax.draft ? h('p', { class: 'error', style: 'padding:0' }, 'Draft on the 24 detailed shows only. Nothing below counts until the full rosters are in.') : null,
    h('p', {}, `${ax.counts.shows} scripted shows: ${ax.counts.apple} Apple, ${ax.counts.hbo} HBO from 2015 on. `, tag(ax.evidence)),
    h('ul', {}, Object.keys(TARGET).map(sentence)),
    h('p', { class: 'muted' }, `Left out because Wikipedia has no premise, or too little story in it: ${ax.counts.left_out.apple.length} Apple, ${ax.counts.left_out.hbo.length} HBO.${ax.older_hbo ? ` The last two questions also use ${ax.older_hbo.shows} HBO shows from 2005 to 2014. Pages of long-running shows keep growing, which is why the opening words are tested on their own.` : ''}`));

  // ---- every check, on one scale ----
  function drawTests() {
    const have = Object.keys(TARGET).filter(t => ax.targets[t]), t = have.includes(store.get().filters['patterns.t']) ? store.get().filters['patterns.t'] : have[0];
    if (!t) return put(tests, h('p', {}, 'Too few shows to test anything.'));
    const at = x => `${Math.min(100, Math.max(0, (x - 0.2) / 0.6 * 100))}%`;
    const row = ([k, name]) => { const r = ax.targets[t].results[k]; return r ? h('div', { class: 'ax-test', title: `Chance ${r.chance_low.toFixed(2)} to ${r.chance_high.toFixed(2)}, p = ${r.p.toFixed(3)}` }, h('span', {}, name),
      h('div', { class: 'ax-line' }, h('i', { style: `left:${at(r.chance_low)};right:calc(100% - ${at(r.chance_high)})` }), h('b', { class: good(r) ? 'yes' : '', style: `left:${at(r.auc)}` })), h('span', {}, pct(r.auc))) : null; };
    put(tests, h('h2', {}, 'How each check came out ', tag(ax.evidence)), h('div', { class: 'controls' }, picker('Telling apart', have.map(x => [x, TARGET[x]]), t, v => store.set({ filters: { 'patterns.t': v } }))),
      h('p', { class: 'muted' }, 'How often the right show of a pair is picked. The line in the middle is a coin; the grey band is what luck gives. Filled dot: beyond luck (p < 0.05, not corrected for the number of checks).'),
      [['premise', 'The premise'], ['facts', 'Plain facts'], ['strict', 'The same on a stricter sample: English, live action, 2019 or later']].map(([g, name]) => {
        const rows = TESTS.filter(([k]) => kind(k) === g).map(row).filter(Boolean);
        return rows.length ? [h('h3', {}, name), h('div', { class: 'ax-tests' }, rows)] : null;
      }));
  }

  // ---- the map: two chosen directions, real shows as circles, generated pitches as diamonds ----
  const canvas = h('canvas', { role: 'img', 'aria-label': 'Shows placed on the two chosen directions. The lists below name the shows at each end.' }); box.append(canvas);
  let at = [], hover = null, openPitch = null;
  function drawMap() {
    const W = box.clientWidth, H = box.clientHeight, g = canvas.getContext('2d'), st = store.get(), X = chosen('patterns.x', 'studio'), Y = chosen('patterns.y', 'axis1');
    if (!W) return;
    canvas.width = W * devicePixelRatio; canvas.height = H * devicePixelRatio; g.setTransform(devicePixelRatio, 0, 0, devicePixelRatio, 0, 0);
    const gen1 = st.filters['patterns.g'] === 'off' ? [] : pitches, all = [...shows, ...gen1.map(p => ({ ...p, pitch: true }))].filter(s => X.of(s) != null && Y.of(s) != null);
    const span = (c, a, b) => { const v = all.map(c.of).sort((p, q) => p - q), lo = v[0], hi = v.at(-1); return s => a + (hi > lo ? (c.of(s) - lo) / (hi - lo) : 0.5) * (b - a); };
    const px = span(X, 22, W - 22), py = span(Y, H - 34, 30);
    at = all.map(s => ({ s, x: px(s), y: py(s) + (Y.id === 'year' ? 0 : 0) }));
    const any = st.sel.some(id => ax.shows[id]);
    for (const { s, x, y } of [...at].sort((a, b) => st.sel.includes(a.s.id) - st.sel.includes(b.s.id))) {
      const on = !s.pitch && st.sel.includes(s.id), hot = hover === s || (hover && hover.id === s.id);
      g.globalAlpha = on || hot || !any ? 0.9 : 0.35;
      g.beginPath();
      if (s.pitch) { const r = pitches.length > 40 ? 5 : 7; g.moveTo(x, y - r); g.lineTo(x + r, y); g.lineTo(x, y + r); g.lineTo(x - r, y); g.closePath(); g.fillStyle = '#fff'; g.fill(); g.strokeStyle = hot ? '#191919' : color[s.aim] || '#666'; g.lineWidth = 2; g.setLineDash(s.onto ? [2, 2] : []); g.stroke(); g.setLineDash([]); }
      else { g.arc(x, y, on ? 7 : 5, 0, 7); g.fillStyle = color[s.studio]; g.fill(); g.strokeStyle = on || hot ? '#191919' : '#fff'; g.lineWidth = on ? 2.5 : 1; g.stroke(); }
    }
    g.globalAlpha = 1; g.textBaseline = 'middle'; g.fillStyle = '#666'; g.font = '12px system-ui, sans-serif';
    g.fillText(`← ${X.low}`, 8, H - 12); g.textAlign = 'right'; g.fillText(`${X.high} →`, W - 8, H - 12); g.textAlign = 'left';
    g.fillText(`↑ ${Y.high}`, 8, 12); g.fillText(`↓ ${Y.low}`, 8, H - 28);
    const taken = at.map(d => [d.x - 5, d.y - 5, d.x + 5, d.y + 5]).concat([[0, H - 38, W, H], [0, 0, W, 20]]);
    // Names where there is room: picked shows first, then those furthest from the middle, which define the ends.
    for (const d of [...at].filter(d => !d.s.pitch || d.s === hover).sort((a, b) => st.sel.includes(b.s.id) - st.sel.includes(a.s.id) || Math.hypot(b.x - W / 2, b.y - H / 2) - Math.hypot(a.x - W / 2, a.y - H / 2))) {
      const must = st.sel.includes(d.s.id); g.font = `${must ? 600 : 400} 12px system-ui, sans-serif`;
      const w = g.measureText(d.s.title).width, spots = [[d.x + 9, d.y], [d.x - 9 - w, d.y]].filter(([x]) => x > 2 && x + w < W - 2);
      const spot = spots.find(([x, y]) => !taken.some(t => x < t[2] && x + w > t[0] && y - 7 < t[3] && y + 7 > t[1])) || (must && spots[0]);
      if (!spot) continue;
      taken.push([spot[0], spot[1] - 7, spot[0] + w, spot[1] + 7]);
      g.lineWidth = 3; g.strokeStyle = '#fff'; g.strokeText(d.s.title, ...spot); g.fillStyle = '#191919'; g.fillText(d.s.title, ...spot);
    }
    const weak = [X, Y].filter(c => !c.ok);
    put(key, h('p', { class: 'pt-legend muted' }, h('span', {}, h('span', { class: 'pt-key', style: `border-radius:50%;background:${color.apple}` }), 'Apple'), h('span', {}, h('span', { class: 'pt-key', style: `border-radius:50%;background:${color.hbo}` }), 'HBO'),
      pitches.length ? h('span', {}, `◇ generated pitch (${pitches.length}), coloured by the studio it was aimed at, grey for neither; dashed when nearly an existing show`) : h('span', {}, 'No generated pitches yet')),
      pitches.length ? h('p', {}, h('strong', {}, 'Do pitches land where they were aimed? '), ['apple', 'hbo'].map(k => { const l = pitches.filter(p => p.aim === k && !p.control); return l.length ? `Aimed at ${studioName[k]}: read as ${pct(l.reduce((n, p) => n + p.apple, 0) / l.length)} Apple (${l.length}). ` : ''; }), tag({ tag: 'calculated', method: 'Average studio score from the judge, pitches written as controls left out.' })) : null,
      weak.length ? h('p', {}, h('strong', {}, 'Do not trust: '), weak.map(c => (c.id === 'studio' ? 'the studio score, which has no firm support beyond plain facts such as year and format' : `“${c.name}”, which did not hold in the tests`)).join('; '), '.') : null,
      [X, Y].some(c => c.id === 'studio') ? h('p', { class: 'muted' }, 'Each real show’s studio score comes from a program that had not seen that show.') : null);
  }
  function drawBar() {
    const opts = coords.map(c => [c.id, c.name + (c.ok ? '' : ' (weak)')]);
    put(bar, picker('Across', opts, chosen('patterns.x', 'studio').id, v => store.set({ filters: { 'patterns.x': v } })), picker('Up', opts, chosen('patterns.y', 'axis1').id, v => store.set({ filters: { 'patterns.y': v } })),
      pitches.length ? h('label', {}, h('input', { type: 'checkbox', checked: store.get().filters['patterns.g'] !== 'off', onchange: e => store.set({ filters: { 'patterns.g': e.target.checked ? null : 'off' } }) }), ' Generated') : null);
  }

  function drawPicked() {
    const p = openPitch, sel = store.get().sel.filter(id => ax.shows[id]);
    put(picked, p ? [h('h2', {}, `Generated: ${p.title} `, tag({ tag: 'calculated', method: 'Written by the generator, scored by the judge. Not a real show.' })), h('p', {}, p.text),
      h('p', { class: 'muted' }, `${p.aim ? `Aimed at ${studioName[p.aim] || p.aim}. ` : ''}${p.control ? `A control: ${String(p.control).replace(/[-_]/g, ' ')}. ` : ''}Reads ${pct(p.apple)} Apple. Nearest real show: `, p.near[0] ? (ax.shows[p.near[0].id] ? showButton(p.near[0].id) : p.near[0].title) : 'none', p.onto ? ' It is nearly that show.' : '')] : null,
    sel.map(id => { const s = ax.shows[id]; return [h('h2', {}, `${s.title}: reads ${pct(Math.max(s.apple, 1 - s.apple))} ${s.apple >= 0.5 ? 'Apple' : 'HBO'}, and is ${studioName[s.studio]} `, tag(ax.evidence)),
      h('p', {}, 'Closest premises: ', s.near.map(([n]) => showButton(n))), h('details', {}, h('summary', { class: 'muted' }, 'What the program read'), h('p', {}, s.masked))]; }));
  }

  function drawEnds() {
    const block = (title, low, high, lowIds, highIds, note) => [h('h3', {}, title), note, h('div', { class: 'ax-ends' }, h('div', {}, h('div', { class: 'muted' }, low), lowIds.slice(0, 6).map(showButton)), h('div', {}, h('div', { class: 'muted' }, high), highIds.slice(0, 6).map(showButton)))];
    const also = a => (a.goes_with.length ? ` Goes with ${a.goes_with.slice(0, 3).map(([k, v]) => `${k} (${v > 0 ? '+' : '−'}${Math.abs(v).toFixed(2)})`).join(', ')}.` : '');
    const sa = ax.studio_axis;
    put(ends, h('h2', {}, 'The directions, and the shows at each end ', tag(ax.evidence)),
      block('Studio', 'Most like HBO', 'Most like Apple', sa.low, sa.high, h('p', { class: 'muted' }, `Found again at ${sa.found_again.toFixed(2)} with a quarter of the shows gone.${also(sa)}`)),
      h('p', {}, `The rest is what tells shows apart once the studio direction is taken out. Together these carry ${pct(ax.axes.reduce((n, a) => n + a.share, 0))} of the differences between shows: most of what makes a show itself is not on this map.`),
      ax.axes.map(a => block([axisName(a), ' ', a.name ? tag(a.evidence) : null, a.holds ? '' : ' (does not hold)'], a.low_name || 'One end', a.high_name || 'Other end', a.low, a.high,
        h('p', { class: 'muted' }, `Carries ${pct(a.share)} of the differences between shows. Found again at ${a.found_again.toFixed(2)} with a quarter of the shows gone, by a second model at ${a.second_model.toFixed(2)}.${also(a)}`))));
  }

  const near = (e, reach) => { const r = canvas.getBoundingClientRect(); let b = null, m = reach; for (const d of at) { const f = Math.hypot(d.x - e.clientX + r.left, d.y - e.clientY + r.top); if (f < m) { b = d.s; m = f; } } return b; };
  canvas.addEventListener('pointermove', e => { if (e.pointerType !== 'mouse') return; const s = near(e, 12); if (s?.id === hover?.id) return; hover = s; canvas.style.cursor = s ? 'pointer' : ''; drawMap(); if (s && !s.pitch) tooltip.show('show', s.id, { x: e.clientX, y: e.clientY }); else tooltip.hide(); });
  canvas.addEventListener('pointerleave', () => { if (hover) { hover = null; tooltip.hide(); drawMap(); } });
  canvas.addEventListener('click', e => { const s = near(e, 22); if (!s) return; if (s.pitch) { openPitch = openPitch?.id === s.id ? null : s; drawPicked(); } else tooltip.pin('show', s.id); });

  const redraw = () => { drawBar(); drawMap(); drawPicked(); drawEnds(); drawTests(); };
  redraw();
  const watch = new ResizeObserver(drawMap); watch.observe(box);
  const stop = store.subscribe((_, c) => { if (c.some(k => k === 'sel' || k === 'filters')) redraw(); });
  if (import.meta.env?.DEV) window.__ax = id => { const d = at.find(x => x.s.id === id), r = canvas.getBoundingClientRect(); return d && { x: r.left + d.x, y: r.top + d.y }; };
  return () => { stop(); watch.disconnect(); tooltip.hide(); };
}
