import { h, picker, tag } from '../../core/dom.js';
import { createCloud } from '../../lib3d/cloud.js';
import { controls, legend, NO_LAYOUT, rosters, showButton, swatch, view } from '../../lib3d/map.js';

export const meta = {
  id: 'time', title: 'Time (4D)',
  question: 'How does the slate change shape?',
  guess: 'The gaps between seasons will be plainer than any drift of the centre.',
  status: 'sketch', verdict: null, covers: ['show', 'season'],
};

const BY = { year: 'Year', size: 'Size of the bet', strange: 'Strangeness', repeatable: 'Repeatability' };
const FEW = 3;                  // a centre of fewer shows than this is those shows, not a slate
const yearOf = d => (d ? +d.slice(0, 4) : null);
const avg = pts => pts[0].map((_, i) => pts.reduce((a, p) => a + p[i], 0) / pts.length);
const apart = (a, b) => Math.hypot(...a.map((v, i) => v - b[i]));

function random(seed) {         // small seeded generator, so the check below gives the same answer every time
  return () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

export function mount(el, ctx) {
  const { data, layouts, store, tooltip } = ctx;
  if (!layouts?.spaces?.whole) { el.append(h('p', { class: 'error' }, NO_LAYOUT)); return () => {}; }
  const slates = rosters(data);
  const title = id => data.shows[id]?.title || id;

  // When each show was on: every dated season, as the years it touched.
  const runs = {};
  for (const [id, show] of Object.entries(data.shows)) {
    const seasons = (data.seasons[id]?.seasons || []).filter(s => s.start).map(s => ({ n: s.n, from: yearOf(s.start), to: yearOf(s.end) || yearOf(s.start), size: s.size }));
    if (!seasons.length && show.first_release) seasons.push({ n: 1, from: yearOf(show.first_release), to: yearOf(show.first_release), guess: true });
    if (seasons.length) runs[id] = { seasons, first: Math.min(...seasons.map(s => s.from)), last: Math.max(...seasons.map(s => s.to)), over: show.status_kind !== 'running' };
  }
  const first = Math.min(...Object.values(runs).map(r => r.first));
  const last = Math.max(data.meta.default_year || 0, ...Object.values(runs).map(r => r.last));
  const inSlate = (id, y) => { const r = runs[id]; return !!r && y >= r.first && (!r.over || y <= r.last); };

  const by = () => (BY[store.get().filters['time.by']] ? store.get().filters['time.by'] : 'year');
  const range = () => (by() === 'year' ? [first, last] : [1, 5]);
  const value = () => {
    const [lo, hi] = range(), st = store.get();
    return Math.min(hi, Math.max(lo, by() === 'year' ? st.year ?? data.meta.default_year ?? last : +(st.filters['time.cut'] || 3)));
  };
  const setValue = v => store.set(by() === 'year' ? { year: v === data.meta.default_year ? null : v } : { filters: { 'time.cut': String(v) } });

  function stateAt(id, at) {    // how a dot looks at this point of the slider
    if (by() !== 'year') return data.shows[id].scores?.[by()] === at ? { r: 9, alpha: 1, text: 'on' } : { r: 4, alpha: 0.15, text: '' };
    const r = runs[id];
    if (!r || at < r.first) return { r: 0, alpha: 0, text: '' };
    const done = r.seasons.filter(s => s.from <= at), airing = done.some(s => s.to >= at);
    const grown = 5 + 2.5 * Math.sqrt(done.length);
    if (airing) return { r: grown, alpha: 1, text: 'airing' };
    if (r.over && at > r.last) return { r: 4, alpha: 0.15, text: 'over' };
    const gap = at - Math.max(...done.map(s => s.to));
    return { r: grown, alpha: gap === 1 ? 0.5 : 0.3, text: `no new season for ${gap} year${gap > 1 ? 's' : ''}` };
  }
  const members = (slate, at, pos) => slate.shows.filter(id => pos[id] && (by() === 'year' ? inSlate(id, at) : data.shows[id].scores?.[by()] === at));

  function trailOf(slate, pos, upTo) {
    const points = [];
    for (let at = range()[0]; at <= upTo; at++) {
      const ids = members(slate, at, pos);
      if (ids.length) points.push({ pos: avg(ids.map(id => pos[id])), at, n: ids.length, unsure: ids.length < FEW });
    }
    if (points.length) points.at(-1).text = slate.name;
    return points;
  }
  // Is the drift more than chance? Deal the same positions to the slate's shows at random and measure again.
  function driftOf(slate, pos) {
    const net = p => { const ok = trailOf(slate, p, range()[1]).filter(x => !x.unsure); return ok.length > 1 ? { d: apart(ok[0].pos, ok.at(-1).pos), a: ok[0].at, b: ok.at(-1).at } : null; };
    const real = net(pos);
    if (!real) return null;
    const ids = slate.shows.filter(id => pos[id]), rnd = random(7);
    let more = 0;
    for (let k = 0; k < 400; k++) {
      const deal = [...ids];
      for (let i = deal.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [deal[i], deal[j]] = [deal[j], deal[i]]; }
      if (net(Object.fromEntries(ids.map((id, i) => [id, pos[deal[i]]]))).d >= real.d) more++;
    }
    return { ...real, chance: more / 400 };
  }

  const head = h('div'), bar = h('div', { class: 'controls' }), stage = h('div'), key = h('div'), below = h('div');
  el.append(head, bar, stage, key, below);
  const cloud = createCloud(stage, { tooltip, store, label: 'Map of shows over time. The table below says the same in words.' });

  let timer = 0, slider, readout, play;
  function stopPlay() { clearInterval(timer); timer = 0; if (play) play.textContent = 'Play'; }
  function drawBar() {
    stopPlay();
    const [lo, hi] = range();
    slider = h('input', { type: 'range', min: lo, max: hi, step: 1, 'aria-label': BY[by()], style: 'flex:1;min-width:140px;height:36px', oninput: e => { stopPlay(); setValue(+e.target.value); } });
    slider.value = value();
    readout = h('strong', { style: 'font-size:20px;min-width:3em' });
    play = h('button', { type: 'button', onclick: () => {
      if (timer) return stopPlay();
      if (value() >= hi) setValue(lo);
      play.textContent = 'Pause';
      timer = setInterval(() => { if (value() >= range()[1]) stopPlay(); else setValue(value() + 1); }, 1100);
    } }, 'Play');
    bar.replaceChildren(play, slider, readout,
      picker('Slider cuts by', Object.entries(BY), by(), v => store.set({ filters: { 'time.by': v === 'year' ? null : v } })));
  }

  function draw(full) {
    const st = store.get(), v = view(layouts, st), at = value(), year = by() === 'year';
    slider.value = at; readout.textContent = year ? at : `${at} of 5`;
    const dots = Object.keys(v.pos).filter(id => data.shows[id]).map(id => {
      const s = stateAt(id, at), slate = slates.find(r => r.shows.includes(id));
      return { id, name: title(id), pos: v.pos[id], r: s.r, alpha: s.alpha, color: slate?.color || '#888', unsure: v.unsure(id), sel: st.sel.includes(id) && s.alpha > 0, quiet: s.alpha < 1 };
    });
    cloud.draw({ flat: st.flat, dots, trails: slates.map(s => ({ color: s.color, points: trailOf(s, v.pos, at) })) });

    const col = s => {
      const ids = s.shows.filter(id => v.pos[id]), on = ids.filter(id => stateAt(id, at).alpha === 1), wait = year ? ids.filter(id => /^no new/.test(stateAt(id, at).text)) : [];
      return h('div', {}, h('h3', {}, swatch(s.color), `${s.name}: ${on.length} ${year ? 'on air' : 'shows'}`),
        on.map(id => showButton(ctx, id)),
        wait.length ? h('div', { class: 'muted' }, 'Between seasons: ', wait.map(id => h('div', {}, showButton(ctx, id), ' ', stateAt(id, at).text))) : null);
    };
    now.replaceChildren(h('h2', {}, year ? `The slates in ${at}${at > (data.meta.default_year ?? at) ? ' (dated so far, not yet released)' : ''}` : `${BY[by()]}: ${at} of 5`, ' ', year ? tag({ tag: 'calculated', method: 'Season start and end dates; each date carries its own source in the data.' }) : tag({ tag: 'judged', reason: 'Scores are first-draft judgements, 1 to 5.' })),
      h('div', { style: 'display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:4px 16px' }, slates.map(col)));
    if (!full) return;

    head.replaceChildren(controls(ctx));
    key.replaceChildren(legend([
      ...slates.map(s => [swatch(s.color), s.name]), 'square: centre of the slate, with its trail',
      year ? 'larger: more seasons so far' : null, year ? 'faded: between seasons or over' : 'faint: another score',
      [swatch('#666', true), 'hollow: do not trust its place']].filter(Boolean)));
    drift.replaceChildren(h('h2', {}, year ? 'Did the centre really move?' : 'Does the centre move with the score?', ' ', tag(layouts.evidence)),
      h('ul', {}, slates.map(s => {
        const d = driftOf(s, v.pos);
        if (!d) return h('li', {}, `${s.name}: too few shows at once to say.`);
        const p = Math.round(d.chance * 100);
        return h('li', {}, `${s.name}, ${d.a} to ${d.b}: `, h('strong', {}, d.chance <= 0.05 ? 'more than chance' : 'could be chance'),
          `. Dealing the same places to its shows at random moves the centre as far or further ${p < 1 ? 'less than 1' : p} times in 100.`);
      })),
      h('p', { class: 'muted' }, `One layout is used for all years, so a dot never moves; only its size and strength change. The centre is the plain average of the ${year ? 'shows on the slate that year, from first season to last, or to today if still running' : 'shows with that score'}. A hollow square with a dotted trail rests on fewer than ${FEW} shows.`),
      h('p', { class: 'muted' }, 'This is a sample of 12 shows per slate, chosen by hand. The trail shows how the sample moves, not the whole studio. Distances on the map are rough: check any drift on another layer and with PCA before believing it.'));
  }
  const now = h('div'), drift = h('div');
  below.append(now, drift);
  drawBar(); draw(true);
  const stop = store.subscribe((_, changed) => {
    if (changed.includes('filters')) drawBar();
    if (changed.some(k => ['layer', 'flat', 'filters'].includes(k))) draw(true);
    else if (changed.some(k => ['year', 'sel'].includes(k))) draw(false);
  });
  if (import.meta.env?.DEV) window.__cloud = cloud;
  return () => { stopPlay(); stop(); cloud.destroy(); };
}
