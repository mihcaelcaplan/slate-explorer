// How seasons move through their episodes: paths, tested against the same episodes in shuffled order. Built by scripts/shapes.
import { h, picker, s as svg, tag } from '../../core/dom.js';
import { pct, put } from './util.js';

const NAME = { speed: 'Speed', circuitousness: 'Detours' };
const LOW = { speed: 'calmer than shuffled', circuitousness: 'more direct than shuffled' }, HIGH = { speed: 'jumpier', circuitousness: 'more roundabout' };
const RANGE = [0.88, 1.12];

export function drawShapes(el, { data, store, tooltip }, sh) {
  const title = id => data.shows[id]?.title || id, main = sh.readings[0];
  const answer = h('div'), pick = h('div', { class: 'controls' }), path = h('div'), strips = h('div'), rest = h('div');
  el.append(answer, pick, path, strips, rest);
  const measure = () => (NAME[store.get().filters['patterns.m']] ? store.get().filters['patterns.m'] : 'speed');
  const current = () => store.get().sel.filter(id => sh.view[id]);
  const showButton = id => tooltip.bind(h('button', { type: 'button', 'aria-pressed': String(store.get().sel.includes(id)) }, title(id)), 'show', id);
  const at = x => `${Math.min(100, Math.max(0, (x - RANGE[0]) / (RANGE[1] - RANGE[0]) * 100))}%`;
  const find = (reading, m) => sh.tests.find(t => t.reading === reading && t.unit === 'episodes' && t.measure === m);

  const off = m => sh.readings.map(r => Math.round((1 - find(r, m).ratio) * 100));
  const span = l => (Math.min(...l) === Math.max(...l) ? `${l[0]}%` : `${Math.min(...l)} to ${Math.max(...l)}%`);
  put(answer,
    h('p', {}, h('strong', {}, sh.beats.speed && sh.beats.circuitousness ? 'Order matters, but only from one episode to the next. ' : 'The order of episodes cannot be told from a shuffle. '),
      `Read in order, a season moves ${span(off('speed'))} more calmly than the same episodes shuffled, and ${span(off('circuitousness'))} more directly. All three ways of reading the text agree. Two episodes apart, the likeness is gone, so this is one episode carrying on from the last, not a shape of the whole season. `, tag(sh.evidence)),
    h('p', {}, h('strong', {}, 'It says little about any one season. '), `Taken alone, ${pct(sh.seasons.filter(r => { const a = r.order.speed[main]; return a.ratio < a.low || a.ratio > a.high; }).length / sh.seasons.length)} of seasons fall outside their own shuffles, where luck gives 5%. Seasons of one show are no more alike in this than seasons of different shows.`));

  function drawPath() {
    const ids = current(), m = measure();
    put(pick, picker('Show', [['', 'choose a show'], ...Object.keys(sh.view).sort((a, b) => title(a).localeCompare(title(b))).map(id => [id, title(id)])], ids.at(-1) || '', v => v && store.set({ sel: [...store.get().sel.filter(x => x !== v).slice(-1), v] })),
      picker('Measure', Object.entries(NAME), m, v => store.set({ filters: { 'patterns.m': v === 'speed' ? null : v } })));
    put(path, ids.map(id => {
      const v = sh.view[id], seasons = [...new Set(v.episodes.map(e => e.season))], X = p => 100 + p[0] * 88, Y = p => 74 - p[1] * 62;
      return [h('h3', {}, `${title(id)}: the path of each season`), h('div', { style: 'display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,165px),1fr));gap:8px' }, seasons.map(n => {
        const mine = v.episodes.filter(e => e.season === n);
        return h('figure', { style: 'margin:0' }, h('figcaption', { style: 'font-size:13px' }, `Season ${n}`),
          svg('svg', { viewBox: '0 0 200 148', role: 'img', 'aria-label': `Path of season ${n} through ${mine.length} episodes`, style: 'width:100%;border:1px solid var(--line);border-radius:4px;display:block' },
            v.episodes.map(e => svg('circle', { cx: X(e.xy), cy: Y(e.xy), r: 2, fill: 'var(--axis)' })),
            svg('polyline', { points: mine.map(e => `${X(e.xy)},${Y(e.xy)}`).join(' '), fill: 'none', stroke: 'var(--ink2)', 'stroke-width': 1 }),
            mine.map(e => svg('g', {}, svg('title', {}, `Episode ${e.episode}: ${e.title}`), svg('circle', { cx: X(e.xy), cy: Y(e.xy), r: 7, fill: '#fff', stroke: 'var(--ink)' }), svg('text', { x: X(e.xy), y: Y(e.xy) + 3, 'text-anchor': 'middle', 'font-size': 9, fill: 'var(--ink)' }, e.episode)))));
      })), h('p', { class: 'muted' }, `Numbers are episodes; close together means similar summaries. Drawn from the second language model. This flat picture holds only ${pct(v.keeps)} of the differences, so read the strips below, not the drawing.`)];
    }), !ids.length ? h('p', { class: 'muted' }, store.get().sel.length ? 'No episode summaries for the picked show. Choose another.' : 'Choose a show to see its seasons.') : null);
  }

  function drawStrips() {
    const m = measure(), ids = current(), all = sh.seasons.map(r => r.order[m][main].ratio);
    const line = (kids, name) => h('div', { class: 'ax-test', style: 'grid-template-columns:minmax(90px,200px) 1fr' }, h('span', {}, name), h('div', { class: 'ax-line' }, kids));
    const tick = (x, on) => h('i', { style: `left:${at(x)};width:2px;margin-left:-1px;top:3px;height:14px;background:${on ? 'var(--ink)' : 'var(--axis)'}` });
    put(strips, h('h3', {}, `${NAME[m]} against each season’s own shuffles `, tag(sh.evidence)),
      h('p', { class: 'muted' }, `Middle line: the same episodes in random order. Left: ${LOW[m]}. Right: ${HIGH[m]}. Grey band: where 95% of the shuffles fall. Large dot: the paper’s word vectors, filled when outside the band; small dots: two other language models.`),
      line(sh.seasons.map((r, i) => tick(all[i], ids.includes(r.show))), `All ${all.length} seasons`),
      sh.seasons.filter(r => ids.includes(r.show)).map(r => { const o = r.order[m], a = o[main];
        return line([h('i', { style: `left:${at(a.low)};right:calc(100% - ${at(a.high)})` }), ...sh.readings.slice(1).map(k => h('b', { title: `${k}: ${o[k].ratio.toFixed(2)}`, style: `left:${at(o[k].ratio)};width:7px;height:7px;margin-left:-3px;top:7px;border-width:1px` })),
          h('b', { class: a.ratio < a.low || a.ratio > a.high ? 'yes' : '', title: `${a.ratio.toFixed(2)}, shuffles ${a.low.toFixed(2)} to ${a.high.toFixed(2)}`, style: `left:${at(a.ratio)}` })], `${ids.length > 1 ? `${title(r.show)} ` : 'Season '}${r.season}`); }));
  }

  function drawRest() {
    const A = sh.arcs, T = sh.ties, five = T.rows.filter(r => r.spans >= 5).length, M = Object.values(T.motion), hit = M[0];
    const Q = { studio: 'Apple or HBO', cancelled: 'Cancelled or not', long: 'Three seasons or more' };
    const best = q => { const r = sh.outcomes[q].results; return r ? sh.readings.map(k => r[`shape, plain facts out: ${k}`]) : null; };
    put(rest,
      h('h3', {}, 'Does the shape go with anything? ', tag({ tag: 'calculated', method: 'First seasons only, tested on shows held out; year, number of passages and their length taken out first.' })),
      h('ul', {}, Object.keys(Q).filter(q => sh.outcomes[q]).map(q => { const o = sh.outcomes[q], b = best(q); return h('li', {}, h('strong', {}, `${Q[q]}: `), b ? `${b.every(r => r.p < 0.05) ? 'yes' : 'nothing we can show'}. Right show of a pair picked ${b.map(r => pct(r.auc)).join(', ')} of the time by the three readings; luck reaches ${pct(Math.max(...b.map(r => r.chance_high)))} with ${o.n} shows.` : `too few shows (${o.positives} of ${o.n}).`); })),
      h('p', { class: 'muted' }, 'With so few shows only a very strong link could be seen. The study this comes from used 12,401 episodes.'),
      h('h3', {}, 'Emotional arcs: not enough text ', tag({ tag: 'calculated', method: 'labMT happiness ratings, as in Reagan et al. 2016; each episode’s rated words split in two at random, 200 times.' })),
      h('p', {}, `A summary has about ${Math.round(A.rated_words_per_episode)} words with a happiness rating. Drawn from two halves of the same words, the arcs barely agree (reliability ${A.reliability.toFixed(2)}, where 1 is perfect). A usable line needs about ${Math.round(A.words_needed / 10) * 10} rated words an episode, some ${Math.round(A.words_needed / A.rated_words_per_episode)} times what is here. So no arcs are drawn.`),
      h('h3', {}, 'Relationships over time: not enough text ', tag({ tag: 'calculated', method: 'Sentences that name both characters of a hand-written tie.' })),
      h('p', {}, `${T.spans} sentences name both people of our ${T.rows.length} hand-written ties; the study used 380,408 passages. ${five} ties have five or more. What is said about a pair does not cluster by season in both models, and the largest change falls on the season we wrote down ${hit.shift_hit} times in ${hit.shift_tested}, where luck gives ${hit.shift_by_luck.toFixed(1)}.`),
      h('h3', {}, 'What can be trusted here'),
      h('ul', {},
        h('li', {}, `That neighbouring episodes read alike. Even that may partly be the writing, if one volunteer summarised several episodes in a row. We have not checked who wrote what.`),
        h('li', {}, 'Speed and detours are nearly the same number here, so they are one finding, not two.'),
        h('li', {}, 'Volume, the paper’s third measure, does not look at order, so shuffling cannot test it. It is not shown.'),
        h('li', {}, `These are summaries of about ${Math.round(sh.size.words_per_season)} words a season. The studies used the full text.`)));
  }

  const redraw = () => { drawPath(); drawStrips(); };
  redraw(); drawRest();
  return store.subscribe((_, c) => { if (c.some(k => k === 'sel' || k === 'filters')) redraw(); });
}
