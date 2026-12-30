// The map. Closeness (lists, rings) always comes from the full vectors through taste-maths, never from the picture.
import { h, picker, tag } from '../../core/dom.js';
import { json } from '../../core/data.js';
import { networkName } from '../../core/lines.js';
import { near, unpack } from '../../core/taste-maths.js';
import { createStars } from '../../lib3d/stars.js';
import { legend, pct, rosters, SPACES, swatch } from '../../lib3d/map.js';
import { card } from './card.js';
import './style.css';
import { align, bundled, bundles, groups, HELD, moves, step } from '../../lib3d/pyramid.js';
import { density, EIGHT, night, THEMES } from '../../lib3d/themes.js';
import { sits, word as pole } from '../../lib3d/axes.js';
import { bubbles } from '../../lib3d/bubble.js';
import { history, LEAST, mixing, spark, usualDistance } from './slates.js';
import { hulls, neural } from '../../lib3d/net.js';
import { boundaries, regions } from '../../lib3d/svm.js';
import { classesOf, EXTRA, layerOf, menu, ramp } from './classes.js';
import { LAYERS, PARTS, PICTURES } from './explain.js';
import { CHOICES, dots, legend as feelingLegend, READ, shade } from './feelings.js';

const LIKE = '#b3204d', NEXT = '#e3a5b8', POOL = '#7a7a7a', LINE = '#191919', MYTH = '#7a48bd';
const small = 'padding:3px 8px;margin:2px 4px 2px 0', FEW = 3;
const plain = t => t.toLowerCase().normalize('NFD').replace(/&/g, ' and ').replace(/[^a-z0-9 ]/g, '').replace(/\s+/g, ' ').trim().replace(/^the (?=.)/, '');

export function mount(el, ctx) {
  const { store, tooltip, pool, taste, data } = ctx;
  const head = h('div'), stage = h('div'), years = h('div'), duel = h('div'), land = h('div'), key = h('div'), below = h('div'); el.append(head, duel, stage, years, land, key, below);
  head.append(h('p', { class: 'muted' }, 'Loading the shows…'));
  const places = {}, pools = {}, stops = [];      // positions by layer; for one layer alone, the vectors its lists are made from
  let p = null, map = null, extra = null, sky = null, dead = false, word = '', controls = null, now = null, timer = 0;
  let myths = null, asked = false, region = null, tale = null, singles = [], end = null, node = null, mixed = 0, playing = 0, more_ = {};      // node: [step, number] of the group tapped; mixed: how far towards the state compared with
  //     // singles: [region, myth] of the small diamonds drawn

  Promise.all([pool.load(), json('map.json'), json('map-cards.json'), json('map-layers.json'), place('whole')])
    .then(([a, b, c, d]) => { if (dead) return; if (!b || !c) throw new Error('The map is not built yet (scripts/map/build.py).'); p = a; map = b; extra = c; more_ = d?.layers || {}; start(); })
    .catch(e => { console.error(e); head.replaceChildren(h('p', { class: 'error' }, e.message)); });
  async function place(l) {
    const [at, bin] = await Promise.all([json(`map-${l}.json`), l === 'whole' ? null : fetch(`${import.meta.env.BASE_URL}data/map-${l}.bin`).then(r => r.arrayBuffer())]);
    if (!at) throw new Error(`No map for ${l} yet.`);
    if (bin) { const dims = bin.byteLength / p.shows.length; pools[l] = { shows: p.shows, index: p.index, dims, vectors: unpack(bin, dims) }; }
    places[l] = { ...at, gone: new Set(at.without) };
  }

  const f = k => store.get().filters[`wide.${k}`] || '', put = (k, v) => store.set({ filters: { [`wide.${k}`]: v || null } });
  const linked = {};      // links by layer: { pairs, strength }, fetched when first wanted
  function wantLinks(l) {
    if (f('links') !== 'on') return null;
    if (!(l in linked)) { linked[l] = null; fetch(`${import.meta.env.BASE_URL}data/map-${l}-links.bin`).then(r => r.arrayBuffer()).then(b => { const n = b.byteLength / 5; linked[l] = { pairs: new Uint16Array(b, 0, 2 * n), strength: Float32Array.from(new Uint8Array(b, 4 * n), x => x / 255) }; if (!dead) draw(); }); }
    return linked[l];
  }
  // The texts that placed the shows, one file per layer, fetched when first read.
  const words = {}, JUDGED = { tag: 'judged', by: 'a language model', reason: 'Written from the show’s Wikipedia opening and genres (data/layers), or for the 24 in an earlier round. The map is made from these words.' };
  function textOf(i) {
    const parts = PARTS[layerNow()] || [layerNow()], miss = parts.filter(l => !(l in words)); for (const l of miss) { words[l] = null; json(`map-${l}-texts.json`).then(t => { words[l] = t || []; if (!dead && parts.every(x => words[x])) draw(); }); }
    return parts.every(l => words[l]) ? parts.map(l => words[l][i]).filter(Boolean).join(' ') : null;
  }
  const why = i => { const t = textOf(i); return t ? h('div', { class: 'why' }, t) : null; };
  const gainNow = () => (f('gain') === '' ? 0.4 : +f('gain') / 100);
  const layerNow = () => (map.layers.includes(store.get().layer) ? store.get().layer : 'whole'), layerName = l => SPACES.find(x => x[0] === l)[1].toLowerCase();
  const name = i => p.shows[i].title, idOf = i => p.shows[i].slug || p.shows[i].id, row = id => p.index.get(p.short.get(id) ?? id);
  const btn = i => tooltip.bind(h('button', { type: 'button', style: small }, name(i)), 'show', idOf(i));
  const heart = i => { const on = taste.has(p.shows[i].id); return h('button', { type: 'button', 'aria-pressed': String(on), 'aria-label': `Like ${name(i)}`, style: small, onclick: () => taste.toggle(p.shows[i].id) }, on ? '♥' : '♡'); };
  const about = i => h('span', { class: 'muted' }, [networkName(p.shows[i].network), p.shows[i].year].filter(Boolean).join(', '));
  const list = (rows, told) => h('ol', {}, rows.map(i => h('li', {}, btn(i), heart(i), about(i), told ? why(i) : null)));

  const narrow = () => innerWidth < 760;
  const slates = rosters(data), slateOf = x => slates.find(r => (x.slug && r.shows.includes(x.slug)) || r.name.toLowerCase().startsWith(x.network === 'apple' ? 'apple' : x.network === 'hbo' ? 'hbo' : '?'));
  const lastYear = x => (x.running ? 9999 : x.last || x.year), here = (i, y) => p.shows[i].year <= y && lastYear(p.shows[i]) >= y;
  let spanned = null; const span = () => spanned ||= (() => { const ys = p.shows.map(x => x.year).filter(Boolean); return [Math.max(1950, Math.min(...ys)), Math.max(...ys)]; })();
  const yearNow = () => (f('time') === 'on' ? Math.min(span()[1], Math.max(span()[0], +f('year') || data.meta.default_year || span()[1])) : null);

  const byNow = () => f('by') || (f('theme') === 'islands' || f('vs') ? 'cluster' : '');      // groups are easier to follow in their own colours
  const picNow = () => ({ umap: 'umap', pca24: 'fixed' }[f('pic')] || 'refit');

  function passes() {
    const net = f('net'), dec = +f('decade') || 0, fam = map.families.indexOf(f('genre')), of = f('of'), k = f('only') === '' ? null : klass(), one = +f('only'), exact = k && (k.exact || k.of);
    return i => { const x = p.shows[i]; return (!of || map.tier[i] <= (of === '24' ? 0 : 1)) && (!net || x.network === net) && (!dec || Math.floor(x.year / 10) * 10 === dec) && (fam < 0 || (map.family[i] >> fam) & 1) && (!exact || exact(i) === one); };
  }

  const grouped = (label, sets, value, onpick) => h('label', { class: 'picker' }, h('span', {}, label), h('select', { 'aria-label': label, onchange: e => onpick(e.target.value) }, sets.map(([g, l]) => h('optgroup', { label: g }, l.map(([v, t]) => h('option', { value: v, selected: v === value }, t))))));
  const klass = () => { const at = places[layerNow()]; return at && layerOf(byNow(), more_)?.kind !== 'scale' ? classesOf(byNow(), { p, map, at, liked: [], slateOf, more: more_ }) : null; };
  let byRank = null, born = null, filed = '';
  function start() {
    born = Float32Array.from(p.shows, x => x.year || 9999);
    byRank = p.shows.map((_, i) => i).sort((a, b) => map.rank[a] - map.rank[b]);
    sky = createStars(stage, { label: 'Map of shows by meaning. Search and the lists below say the same in words.',
      onpick: (q, deep) => {      // the view then turns so that the show just stays in the frame; a double tap turns around the show itself
        if (q.i != null) { if (!deep || !store.get().sel.includes(idOf(q.i))) tooltip.pin('show', idOf(q.i)); return setTimeout(() => (narrow() && stage.scrollIntoView({ block: 'start' }), store.get().sel.includes(idOf(q.i)) ? sky.centre(q.i, deep) : sky.release()), 80); }
        if (q.node) { node = String(node) === String(q.node) ? null : q.node; draw(); return; }
        if (q.pole) { end = String(end) === String(q.pole) ? null : q.pole; draw(); return; }
        const large = f('motif') !== '' || f('lens') ? 0 : myths.regions.length;
        if (q.shape < large) { region = region === q.shape ? null : q.shape; tale = null; } else [region, tale] = singles[q.shape - large];
        draw();
      },
      onhover: q => (q?.i != null ? tooltip.show('show', idOf(q.i), sky.where(q.i)) : tooltip.hide()) });

    const search = h('input', { type: 'search', placeholder: 'Find a show', 'aria-label': 'Find a show', style: 'min-height:34px;padding:4px 8px;width:min(100%,220px)' }), hits = h('div');
    search.addEventListener('input', () => { word = search.value; found(); });
    const open = i => { search.value = word = ''; found(); if (!store.get().sel.includes(idOf(i))) tooltip.pin('show', idOf(i)); if (innerWidth < 760) stage.scrollIntoView({ block: 'start' }); if (!places[layerNow()]?.gone.has(i)) setTimeout(() => sky.goto(i), 80); };
    function found() {
      const q = plain(word), parts = q.split(' '); if (q.length < 2) return hits.replaceChildren();
      const rank = i => { const t = plain(name(i)); return t === q ? 0 : t.startsWith(q) ? 1 : t.includes(q) ? 2 : 3; };
      const got = p.shows.flatMap((x, i) => (parts.every(w => plain(x.title).includes(w)) ? [i] : [])).sort((a, b) => rank(a) - rank(b) || name(a).length - name(b).length).slice(0, 8);
      hits.replaceChildren(...(got.length ? got.map(i => h('button', { type: 'button', style: small, onclick: () => open(i) }, `${name(i)}${p.shows[i].year ? ` (${p.shows[i].year})` : ''}`)) : [h('p', { class: 'muted' }, 'Not on this map yet.')]));
    }
    const tally = fn => { const m = new Map(); p.shows.forEach((x, i) => { for (const v of fn(x, i)) m.set(v, (m.get(v) || 0) + 1); }); return [...m].sort((a, b) => b[1] - a[1]); };
    const nets = tally(x => (x.network ? [x.network] : [])), decs = tally(x => (x.year ? [Math.floor(x.year / 10) * 10] : [])).sort((a, b) => b[0] - a[0]), fams = tally((_, i) => map.families.filter((_, k) => (map.family[i] >> k) & 1));
    const bar = h('div', { class: 'controls map-view' }), more = h('div'), tells = h('div'); let asking = false; head.replaceChildren(h('div', { class: 'controls map-top' }, search, h('button', { type: 'button', onclick: () => sky.fit(p.shows.flatMap((_, i) => (now?.keep(i) ? [i] : []))) }, 'Reset view'), narrow() ? h('details', {}, h('summary', {}, 'View'), bar) : bar), hits, more, tells);
    let folded = !['of', 'net', 'decade', 'genre', 'only'].some(f);
    const tick = (label, k) => h('label', {}, h('input', { type: 'checkbox', checked: f(k) === 'on', onchange: e => put(k, e.target.checked ? 'on' : null) }), ` ${label}`);
    const gain = () => { const el = h('input', { type: 'range', min: 0, max: 100, 'aria-label': 'How many links', style: 'width:90px;height:34px', oninput: e => sky.gain(e.target.value / 100), onchange: e => put('gain', e.target.value) }); el.value = gainNow() * 100; return el; };
    controls = () => {
      const set = ['of', 'net', 'decade', 'genre', 'only'].filter(f).length, kl = klass(), kinds = kl && (kl.each || kl.classes.map(c => c.name)), count = kinds?.map(() => 0); if (kl) p.shows.forEach((_, i) => { const c = (kl.exact || kl.of)(i); if (c >= 0) count[c]++; });
      const [what, near_] = LAYERS[layerNow()], at = places[layerNow()], share = at?.share[picNow() + (store.get().flat ? 2 : 3)];
      tells.replaceChildren(h('p', { class: 'tells' }, h('strong', {}, `${SPACES.find(x => x[0] === layerNow())[1]}. `), what, h('span', { class: 'muted' }, ' Near means: '), near_, ' ', h('button', { type: 'button', class: 'ask', 'aria-expanded': String(asking), 'aria-label': 'What am I looking at?', onclick: () => { asking = !asking; controls(); } }, '?')),
        asking ? h('ul', { class: 'tells' }, PICTURES(picNow() !== 'umap' && share ? pct(share) : '').map(([t, x]) => h('li', {}, h('strong', {}, `${t} `), x))) : '');
      bar.replaceChildren(
        picker('Picture', [['', 'PCA'], ['pca24', 'PCA of the 24'], ['umap', 'UMAP']], f('pic'), v => put('pic', v)),
        picker('Layer', SPACES.filter(([l]) => l === 'whole' || map.layers.includes(l)), layerNow(), v => store.set({ layer: v })),
        grouped('Colour by', menu(CHOICES, more_), byNow(), v => store.set({ filters: { 'wide.by': v || null, 'wide.only': null } })),
        picker('Compare with', [['', 'nothing'], ...SPACES.filter(([l]) => l !== layerNow() && (l === 'whole' || map.layers.includes(l))).map(([l, t]) => [`l:${l}`, `layer: ${t}`]), ...[['refit', 'PCA'], ['fixed', 'PCA of the 24'], ['umap', 'UMAP']].filter(([k]) => k !== picNow()).map(([k, t]) => [`p:${k}`, `picture: ${t}`]), ...[1980, 2000, 2010, 2020].map(y => [`y:${y}`, `up to ${y} and since`])], f('vs'), v => { mixed = 0; node = null; put('vs', v); }),
        ...slatePickers(),
        picker('Boundaries', [['', 'none'], ['by', 'between the colours'], ['liked', 'liked or not'], ['filter', 'the filter against the rest']], f('svm'), v => put('svm', v)),
        f('svm') ? picker('found by', [['', 'SVM'], ['net', 'neural net']], f('how'), v => put('how', v)) : '',
        picker('Theme', THEMES, f('theme'), v => put('theme', v)),
        ...(f('myths') === 'on' && myths ? [picker('Motif', [['', 'any'], ...myths.families.map((x, k) => [k, x.name, Object.values(myths.of).filter(m => m.motifs[k]).length]).sort((a, b) => b[2] - a[2]).map(([k, n, c]) => [k, `${n} (${c})`])], f('motif'), v => { region = tale = null; put('motif', v); }), picker('Stories by', [['', 'region'], ...myths.lenses.map(l => [l.id, l.name])], f('lens'), v => put('lens', v)), tick('Parallels between stories', 'ties')] : []),
        h('button', { type: 'button', 'aria-pressed': String(store.get().flat), onclick: () => store.set({ flat: !store.get().flat }) }, store.get().flat ? 'Show in 3D' : 'Show flat'),
        tick('Years', 'time'), tick('Myths', 'myths'), tick('Links', 'links'), h('label', {}, h('input', { type: 'checkbox', checked: f('axes') !== 'off', onchange: e => put('axes', e.target.checked ? null : 'off') }), ' Axes'),
        f('links') === 'on' ? h('label', { class: 'picker' }, h('span', {}, 'Fewer'), gain(), h('span', {}, 'more links')) : '');
      more.replaceChildren(h('details', { open: !folded, ontoggle: e => { folded = !e.target.open; } }, h('summary', {}, `Filters${set ? ` (${set} on)` : ''}`), h('div', { class: 'controls map-filters' },
        picker('Shows', [['', 'all'], ['24', 'only the 24'], ['two', 'Apple and HBO']], f('of'), v => put('of', v)),
        picker('Network', [['', 'all'], ...nets.map(([n, c]) => [n, `${networkName(n)} (${c})`])], f('net'), v => put('net', v)),
        picker('Decade', [['', 'all'], ...decs.map(([d, c]) => [d, `${d}s (${c})`])], f('decade'), v => put('decade', v)),
        picker('Genre', [['', 'all'], ...fams.map(([g, c]) => [g, `${g} (${c})`])], f('genre'), v => put('genre', v)),
        kinds ? picker(kl.name[0].toUpperCase() + kl.name.slice(1), [['', 'all'], ...kinds.map((n, k) => [k, `${n} (${count[k]})`]).filter((_, k) => count[k])], f('only'), v => put('only', v)) : null,
        tick('Keep the others faintly', 'rest'))));
    };
    stops.push(store.subscribe((st, ch) => {
      // Only the year moved: the picture stays, the dots fade by themselves.
      const rest = JSON.stringify({ ...st.filters, 'wide.year': 0 }); if (ch.length === 1 && ch[0] === 'filters' && rest === filed && f('time') === 'on' && now) { const y = yearNow(); yearBar(y); landNow(y); if (node?.[0] === 'slate') draw(); return sky.year(y); }
      filed = rest; if (ch.some(k => ['sel', 'flat', 'filters', 'layer', 'year'].includes(k))) draw(); }), taste.subscribe(draw));
    if (tooltip.extend) stops.push(tooltip.extend(id => cardFor(row(id))));
    if (import.meta.env?.DEV) window.__sky = sky;
    draw();
  }

  // ---- years: a slider that dims what is not out yet, and the path of a slate's middle ----
  let slider = null;
  function pause() { clearInterval(timer); timer = 0; const b = years.querySelector('button'); if (b) b.textContent = 'Play'; }
  function yearBar(y) {
    if (y == null) { pause(); slider = null; return years.replaceChildren(); }
    if (!slider) {
      const [lo, hi] = span(); slider = h('input', { type: 'range', min: lo, max: hi, step: 1, 'aria-label': 'Year', style: 'flex:1;min-width:140px;height:36px', oninput: e => { pause(); put('year', e.target.value); } });
      years.replaceChildren(h('div', { class: 'controls', style: 'margin:6px 0 0' }, h('button', { type: 'button', onclick: e => {
        if (timer) return pause();
        if (yearNow() >= hi) put('year', lo); e.target.textContent = 'Pause'; timer = setInterval(() => (yearNow() >= hi ? pause() : put('year', yearNow() + 1)), 700);
      } }, 'Play'), slider, h('strong', { style: 'font-size:20px;min-width:3em' })));
    }
    slider.value = y; years.querySelector('strong').textContent = y;
  }
  function trail(members, at, ax, dim, color) {      // the middle of a slate's shows on air, year by year
    const pts = [], m = members.filter(i => !at.gone.has(i) && p.shows[i].year);
    for (let t = span()[0]; t <= span()[1]; t++) { const on = m.filter(i => here(i, t)); if (on.length >= FEW) pts.push([0, 1, 2].map(k => (k < dim ? on.reduce((a, i) => a + at[ax][i * dim + k], 0) / (on.length * 1000 * at.radius[ax]) : 0)).concat(t)); }
    return { color, pts };
  }

  function wantMyths() {
    if (f('myths') !== 'on') return null;
    if (!asked) { asked = true; json('map-myths.json').then(m => { m.at = {}; m.of = {}; m.regions.forEach((r, k) => r.myths.forEach((x, j) => { m.at[x.id] = [k, j]; m.of[x.id] = x; })); myths = m; if (!dead) draw(); }); }
    return myths;
  }
  // The colour of a story under a lens: the kind it is, or, for the lists of parts, darker the more of them it shows.
  function lensOf(my) {
    const l = my.lenses.find(x => x.id === f('lens')); if (!l) return null; const listed = Object.values(my.of).some(m => Array.isArray(m.lenses[l.id])), most = listed ? Math.max(...Object.values(my.of).map(m => m.lenses[l.id]?.length || 0)) : 0, kinds = l.parts.map((name, k) => ({ name, color: EIGHT[k % 8] }));
    const dark = n => shadeOf(n / most); return { l, of: m => { const v = m.lenses[l.id]; return v == null || v === 'none of these' ? null : listed ? dark(v.length) : (kinds[typeof v === 'number' ? v - 1 : l.parts.indexOf(v)] || {}).color; }, legend: listed ? [[swatch(dark(1)), 'one part'], [swatch(dark(most)), `${most} parts`]] : kinds.map(k => [swatch(k.color), k.name]) };
  }
  const shadeOf = q => `#${[[214, 196, 240], [74, 20, 130]].reduce((a, b) => a.map((x, k) => Math.round(x + (b[k] - x) * q).toString(16).padStart(2, '0'))).join('')}`;
  function mythCard(my) {
    const r = my.regions[region], t = r?.myths[tale], link = m => h('a', { href: m.url, target: '_blank', rel: 'noopener' }, m.title);
    const motif = f('motif') === '' ? null : my.families[+f('motif')], lens = my.lenses.find(l => l.id === f('lens'));
    const story = q => h('button', { type: 'button', style: small, onclick: () => { [region, tale] = my.at[q]; draw(); } }, my.of[q].title);
    const scheme = lens ? [h('h2', {}, lens.name), h('p', {}, `${lens.who}. ${lens.says} `, h('strong', {}, 'Objection: '), lens.objection, ' ', h('a', { href: lens.source, target: '_blank', rel: 'noopener' }, 'Page read'), ' ', tag({ tag: 'judged', by: 'a language model', reason: my.lens_evidence.reason }))] : [];
    if (motif && !t) return [...scheme, h('h2', {}, motif.name), h('p', {}, motif.description), h('h3', {}, 'Shows nearest to it in words ', tag(my.motif_evidence)), h('p', { class: 'muted' }, 'A likeness, not descent; some matches are poor.'), list(motif.near.filter(i => now.keep(i)).slice(0, 12)),
      h('h3', {}, 'Stories built on it'), h('p', {}, Object.values(my.of).filter(m => m.motifs[f('motif')] === 2).map(m => story(m.id))), h('button', { type: 'button', onclick: () => put('motif', null) }, 'All motifs')];
    if (!r) return [...scheme, h('h2', {}, 'Regions of myth'), h('p', {}, `${my.count} old stories in ${my.regions.length} loose groups, each among the shows nearest to it. Tap one. `, tag(my.evidence)),
      h('ul', {}, my.regions.map((x, j) => h('li', {}, h('button', { type: 'button', style: small, onclick: () => { region = j; tale = null; draw(); } }, x.name)))),
      h('p', { class: 'muted' }, 'Closeness in words, not proof that a show comes from a myth.')];
    const kin = t ? my.links.filter(l => l.a === t.id || l.b === t.id) : [];
    const told = t && [h('h2', {}, t.title), h('p', {}, link(t), ` (${t.tradition}): ${t.opening}`), Object.keys(t.motifs).length ? h('p', {}, 'Motifs: ', Object.entries(t.motifs).sort((a, b) => b[1] - a[1]).map(([k, v]) => h('button', { type: 'button', style: small, onclick: () => { tale = region = null; put('motif', k); } }, my.families[k].name, v === 2 ? '' : ' (in part)')), tag({ tag: 'judged', by: 'a language model', reason: 'Motifs given from the story’s Wikipedia summary, data/myths.' })) : null,
      my.lenses.map(l => { const v = t.lenses[l.id]; return v == null || v === 'none of these' ? null : h('p', { class: 'muted' }, `${l.name}: ${Array.isArray(v) ? `${v.length} of ${l.parts.length} parts (${v.map(k => l.parts[k - 1]).join(', ')})` : typeof v === 'number' ? l.parts[v - 1] : v}. Objection: ${l.objection}`); }),
      kin.length ? [h('h3', {}, 'Like other stories'), h('ul', {}, kin.map(l => h('li', {}, story(l.a === t.id ? l.b : l.a), `${l.says ? `: ${l.says}. ` : ' '}`, l.stated ? h('span', { class: 'muted' }, l.source ? h('a', { href: l.source, target: '_blank', rel: 'noopener' }, 'A page compares them') : 'A page compares them') : h('span', { class: 'muted' }, 'Our guess: they share motifs and words'), ' ', tag(my.link_evidence[l.stated ? 'stated' : 'inferred']))))] : null];
    return [...scheme, told, h('h2', {}, r.name), h('p', {}, r.drives, ' ', tag(r.evidence)),
      h('h3', {}, 'Shows nearest to this region ', tag(my.evidence)), list(r.near.slice(0, 12)),
      h('details', {}, h('summary', {}, `Its ${r.myths.length} myths, most typical first`), h('ul', {}, r.myths.map(m => h('li', {}, link(m), h('span', { class: 'muted' }, ` ${m.tradition}`))))),
      h('button', { type: 'button', onclick: () => { region = tale = null; draw(); } }, 'All regions')].flat();
  }

  // ---- the state every part draws from ----
  function look() {
    const st = store.get(), layer = layerNow(), at = places[layer], pic = picNow(), dim = st.flat ? 2 : 3;
    if (!at || (layer !== 'whole' && !pools[layer])) return null;
    const ok = passes(), keep = i => ok(i) && !at.gone.has(i), lp = pools[layer] || p, alone = layer === 'whole' ? {} : { genre: 0 };
    const nearest = (ids, n, skip = []) => near(lp, ids.map(i => p.shows[i].id), { limit: n, skip, keep: x => keep(p.index.get(x.id)), ...alone }).map(x => p.index.get(x.id));
    const ev = { tag: 'calculated', method: `Closeness between ${layer === 'whole' ? 'the five layer texts, plus shared genres' : 'the texts of this layer'}, compared in full (${lp.dims} numbers per show), never on the picture. ${p.evidence?.method || ''}` };
    return { st, layer, at, pic, dim, ax: pic + dim, keep, nearest, ev };
  }
  // ---- the axes: words for their ends, from the shows furthest out there (scripts/map/axes.py). UMAP has none. ----
  const namesOf = ({ at, ax }) => (f('axes') === 'off' || !at.axes?.[ax] ? null : at.axes[ax].map(a => ({ ...a, low: a.clear ? a.low.word : null, high: a.clear ? a.high.word : null, shows: a.low && [a.low.shows, a.high.shows] })));
  const spread = {}; function place3(i) {      // how far a show lies from the average show on each axis, in standard deviations
    const { at, ax, dim, layer } = now, k0 = `${layer}/${ax}`; spread[k0] ||= Array.from({ length: dim }, (_, k) => { const x = p.shows.flatMap((_, j) => (at.gone.has(j) ? [] : [at[ax][j * dim + k]])), m = x.reduce((a, b) => a + b, 0) / x.length; return [m, Math.sqrt(x.reduce((a, b) => a + (b - m) ** 2, 0) / x.length)]; });
    return spread[k0].map(([m, sd], k) => (at[ax][i * dim + k] - m) / sd);
  }
  function signature(i) {
    const axes = namesOf(now); if (!axes?.some(a => a.low)) return null; const z = place3(i);
    return [...axes.flatMap((a, k) => (a.low ? [pole(k, z[k] > 0 ? 1 : 0, sits(z[k], a)), '; '] : [])).slice(0, -1), ' ', tag({ tag: 'calculated', method: 'Where the show lies on each axis of this picture against all shows. The words name the shows furthest out at each end (proposed by a model, tested on others); they say which way this show lies, not what it is.' })];
  }
  const WAYS = [['left', 'right'], ['down', 'up'], ['back', 'front']];
  function axisLine(axes, flat) {
    const press = (k, high, text) => h('button', { type: 'button', 'aria-pressed': String(String(end) === String([k, high])), style: 'padding:2px 6px;border-color:transparent;background:none', onclick: () => { end = String(end) === String([k, high]) ? null : [k, high]; draw(); } }, pole(k, high, text));
    return h('p', { class: 'map-legend', style: 'font-size:13px' }, axes.map((a, k) => h('span', {}, a.low ? [press(k, 0, a.low + (flat ? ` (${WAYS[k][0]})` : '')), '–', press(k, 1, a.high + (flat ? ` (${WAYS[k][1]})` : ''))] : `${flat ? WAYS[k].join('–') : `axis ${k + 1}`}: no clear contrast`)));
  }
  function poleCard(axes) {
    const a = end && axes?.[end[0]]; if (!a?.low) return null; const [k, high] = end;
    return [h('h2', {}, pole(k, high, high ? a.high : a.low)), h('p', {}, `Named from these shows, far out at this end. The other end is “${high ? a.low : a.high}”. Told only the two words, a second model put ${a.right} of ${a.of} other shows from the outer tenths on the right side. `, tag({ tag: 'judged', by: 'a language model', reason: 'Words proposed from the shows at each end of the axis; the axis itself is calculated.' })), list(a.shows[high], true), h('button', { type: 'button', onclick: () => { end = null; draw(); } }, 'Close')];
  }

  // ---- slates: the bubble of a network's shows in a year, and its numbers over time (lib3d/bubble.js, slates.js) ----
  const HUES = ['#00b894', '#6a4ce2', '#ec4647'], picked = () => [...new Set(['b1', 'b2', 'b3'].map(f).filter(Boolean))];
  let many = null; const bigNets = () => (many ||= [...p.shows.reduce((m, x) => m.set(x.network, (m.get(x.network) || 0) + 1), new Map())].filter(([n, c]) => n && c >= 15 && !n.startsWith('_')).sort((a, b) => b[1] - a[1]));
  function slatePickers() {
    const chosen = picked(), set = (k, v) => store.set({ filters: { [`wide.${k}`]: v || null, ...(k === 'b1' && v ? { 'wide.time': 'on' } : {}), ...(k === 'b1' && !v ? { 'wide.b2': null, 'wide.b3': null } : {}), ...(k === 'b2' && !v ? { 'wide.b3': null } : {}) } }), opts = none => [['', none], ...bigNets().map(([n, c]) => [n, `${networkName(n)} (${c})`])];
    return [picker('Slate bubble', opts('none'), f('b1'), v => set('b1', v)), ...(f('b1') ? [picker('against', opts('nobody'), f('b2'), v => set('b2', v))] : []), ...(f('b2') ? [picker('and', opts('nobody'), f('b3'), v => set('b3', v))] : []), ...(chosen.length ? [picker('holding', [['', 'on air that year'], ['all', 'all released so far']], f('bin'), v => put('bin', v))] : [])];
  }
  let territory = null, work = 0;
  function slatesNow() {
    const chosen = picked(); if (!chosen.length) { territory = null; clearTimeout(work); return null; }
    const { layer, at, keep } = now, all = f('bin') === 'all', id = [layer, chosen, f('bin'), ...['of', 'decade', 'genre', 'only', 'net'].map(f)].join('|'); if (territory?.id === id) return territory;
    const V = pools[layer] || p, usual = usualDistance(V.vectors, V.dims, p.shows.flatMap((_, i) => (at.gone.has(i) || i % 3 ? [] : [i]))), [lo, hi] = span(); clearTimeout(work);
    const slates = chosen.map((n, k) => {
      const rows = p.shows.flatMap((x, i) => (x.network === n && x.year && keep(i) ? [i] : [])), color = { apple: slates_('apple'), hbo: slates_('hbo') }[n] || HUES[k], from = Math.max(lo, Math.min(hi, ...rows.map(i => p.shows[i].year))), years = Array.from({ length: hi - from + 1 }, (_, i) => from + i), inside = y => rows.filter(i => p.shows[i].year <= y && (all || lastYear(p.shows[i]) >= y));
      return { n, title: networkName(n), color, rows, years, inside, past: history(V.vectors, V.dims, inside, years, usual), mixed: {}, weight: (i, y) => { const x = p.shows[i], t = Math.min(1, Math.max(0, y - x.year + 1)); return all ? t : t * Math.min(1, Math.max(0, lastYear(x) + 1 - y)); }, text: (y, c) => `${networkName(n)} ${y}: ${c}` };
    });
    territory = { id, slates, all }; if (slates.length > 1) mixUp(territory, V); return territory;
  }
  const slates_ = k => slates.find(r => r.name.toLowerCase().startsWith(k))?.color || HUES[0];
  // How the slates mix, year by year, a few milliseconds at a time.
  function mixUp(t, V) {
    const jobs = t.slates.flatMap(a => t.slates.filter(b => b !== a).flatMap(b => a.years.filter(y => b.years.includes(y) && (!t.all || (y - a.years.at(-1)) % 4 === 0)).reverse().map(y => [a, b, y]))); let run = null, job = null, drawnAt = 0;
    const go = () => { if (dead || territory !== t) return; const t0 = performance.now(); while (performance.now() - t0 < 10) { if (!run) { job = jobs.shift(); if (!job) return landNow(yearNow()); const [a, b, y] = job, A = a.inside(y), B = b.inside(y); if (A.length < LEAST || B.length < LEAST) continue; run = mixing(V.vectors, V.dims, A, B); } const s = run.next(); if (s.done) { const [a, b, y] = job; (a.mixed[b.n] ||= {})[y] = s.value; run = null; } } if (t0 - drawnAt > 400) { drawnAt = t0; landNow(yearNow()); } work = setTimeout(go, 4); }; work = setTimeout(go, 300);
  }
  const by2 = x => (x == null ? '–' : x.toFixed(2));
  function drift(s, y) {      // in words, on a PCA picture: along which named axis the middle has moved since the first year with enough shows, if by more than luck
    const axes = namesOf(now), first = s.past.find(q => q.n >= 8), here = s.past.find(q => q.year === y); if (!axes || !first || !here || here.n < 8 || here.year <= first.year) return null; const pos = rows => rows.map(place3).reduce((a, z) => a.map((x, k) => x + z[k] / rows.length), axes.map(() => 0)), a = pos(first.rows), b = pos(here.rows), luck = Math.sqrt(1 / first.n + 1 / here.n), k = axes.map((x, k) => (x.low ? Math.abs(b[k] - a[k]) : 0)).reduce((m, d, k, l) => (d > l[m] ? k : m), 0), d = b[k] - a[k];
    return Math.abs(d) > Math.max(.3, 2 * luck) ? h('span', {}, `Its middle moved towards `, pole(k, d > 0 ? 1 : 0, d > 0 ? axes[k].high : axes[k].low), ` between ${first.year} and ${y}.`) : `Its middle has not moved along a named axis since ${first.year} by more than luck allows.`;
  }
  function landNow(y) {
    const t = territory; if (!t || y == null) return land.replaceChildren(); const pic = now.pic;
    land.replaceChildren(h('div', { class: 'land' }, t.slates.map(s => {
      const q = s.past.find(x => x.year === y) || { n: 0 }, cell = (label, values, text) => h('div', { class: 'stat' }, h('span', { class: 'muted' }, label), spark(values, s.years, y, s.color), h('span', {}, text));
      return h('div', { class: 'slate' }, h('h3', {}, h('button', { type: 'button', style: `${small};border-color:${s.color}`, onclick: () => { node = ['slate', t.slates.indexOf(s)]; draw(); } }, swatch(s.color), `${s.title}, ${y}`)), h('div', { class: 'stats' },
        cell('shows', s.past.map(x => x.n), String(q.n)), cell('spread', s.past.map(x => x.spread), by2(q.spread)), cell(`moved since ${s.past.find(x => x.first)?.first ?? '–'}`, s.past.map(x => x.since), `${by2(q.since)}; last year ${by2(q.moved)}`),
        t.slates.filter(o => o !== s).map(o => { const m = s.mixed[o.n] || {}; return cell(`mixed with ${o.title}`, s.years.map(x => m[x]?.share), m[y] ? `${pct(m[y].share)}; evenly mixed ${pct(m[y].even)}` : q.n < LEAST ? '–' : '…'); })), q.n < LEAST ? h('p', { class: 'muted' }, 'Too few shows for a bubble.') : pic === 'umap' ? null : h('p', { class: 'muted' }, drift(s, y))); })),
      h('p', { class: 'muted', style: 'font-size:13px;max-width:none' }, `Bubble: nine in ten of the shows ${t.all ? 'released so far' : 'on air that year'}; the others hang on a hair line. `, pic === 'umap' ? 'On UMAP its size and place mean little. ' : null, 'Numbers: from the full texts, not the picture; 1 is the usual distance between two shows. Moves have the wander of small numbers taken off. ', tag({ tag: 'calculated', method: 'Years from Wikipedia. A show with no known end counts in its first year only. “Mixed with”: of the five nearest shows in both slates together, the share that belongs to the other.' })));
  }

  // ---- groups and what changes between two states of the map (lib3d/pyramid.js) ----
  const units = {}, unit = (layer, ax) => (units[`${layer}/${ax}`] ||= (() => { const at = places[layer], d = +ax.slice(-1), s = 1 / (1000 * at.radius[ax]), out = new Float32Array(3 * p.shows.length); for (let i = 0; i < p.shows.length; i++) for (let k = 0; k < d; k++) out[3 * i + k] = at[ax][i * d + k] * s; return out; })());
  let turned = {};
  function versus() {
    const [kind, what] = f('vs').split(':'), { at, ax, dim, layer, pic, keep } = now; if (!what || (kind === 'l' && what === layer) || (kind === 'p' && what === pic)) return null;
    const l2 = kind === 'l' ? what : layer, ax2 = kind === 'p' ? what + dim : ax; if (!places[l2]) { place(l2).then(() => !dead && draw()); return null; }
    const there = places[l2], a = unit(layer, ax), both = i => !at.gone.has(i) && !there.gone.has(i), all = p.shows.map((_, i) => i).filter(both), rows = all.filter(keep), y = +what;
    let b = a; if (kind !== 'y') { const id = [layer, ax, l2, ax2].join(); if (turned.id !== id) turned = { id, b: align(a, unit(l2, ax2), all, dim) }; b = turned.b; }
    const before = kind === 'y' ? rows.filter(i => born[i] <= y) : rows, after = kind === 'y' ? rows.filter(i => born[i] > y && born[i] < 9999) : rows, made = {}, had = s => { const m = new Map(); p.shows.forEach((_, i) => { if (keep(i)) m.set(at.clusters[s][i], (m.get(at.clusters[s][i]) || 0) + 1); }); return m; };
    const of = s => (made[s] ||= (() => { const m = had(s), l = moves(at.clusters[s], a, b, before, after); return kind === 'y' ? l : l.filter(x => x.n >= .4 * m.get(x.c)); })());      // a group of which few have the other text says nothing
    const title = (l, x) => (kind === 'p' ? { refit: 'PCA', fixed: 'PCA of the 24', umap: 'UMAP' }[x.slice(0, -1)] : layerName(l));
    return { kind, l2, there, b, of, rows, names: kind === 'y' ? [`up to ${y}`, `since ${y + 1}`] : [title(layer, ax), title(l2, ax2)], lost: p.shows.filter((_, i) => keep(i) && there.gone.has(i)).length,
      arrows: zoom => { const s = step(zoom), list = of(s).slice(0, 60), top = Math.max(...list.map(m => m.n), 1); return list.map(m => { const me = String(node) === String([s, m.c]); return { ...m, node: [s, m.c], text: at.clusters.names[s][m.c], wide: 1 + 3 * Math.sqrt(m.n / top), on: me || (node?.[0] === s ? false : undefined) }; }); } };
  }
  function halt() { cancelAnimationFrame(playing); playing = 0; const b = duel.querySelector('button'); if (b) b.textContent = 'Play'; }
  function duelBar(vs) {
    el.classList.toggle('duel', !!vs); if (!vs) { halt(); if (mixed) sky.mix(mixed = 0); return duel.replaceChildren(); }
    const far = vs.of('small').slice(0, 3).map(m => now.at.clusters.names.small[m.c]), set = t => { sky.mix(mixed = t); bar.value = t * 100; };
    const bar = h('input', { type: 'range', min: 0, max: 100, 'aria-label': `From ${vs.names[0]} to ${vs.names[1]}`, style: 'flex:1;min-width:110px;height:36px', oninput: e => { halt(); sky.mix(mixed = e.target.value / 100); } }); bar.value = mixed * 100;
    const play = h('button', { type: 'button', onclick: () => { if (playing) return halt(); const back = mixed > .5, from = mixed, to = back ? 0 : 1, t0 = performance.now(); play.textContent = 'Stop'; const go = t => { const k = Math.min(1, (t - t0) / 2200), e = k * k * (3 - 2 * k); set(from + (to - from) * e); if (k < 1) playing = requestAnimationFrame(go); else halt(); }; playing = requestAnimationFrame(go); } }, playing ? 'Stop' : 'Play');
    duel.replaceChildren(vs.kind === 'y' ? '' : h('div', { class: 'controls', style: 'margin:6px 0 0' }, play, h('span', {}, vs.names[0]), bar, h('span', {}, vs.names[1])),
      h('p', { style: 'margin:4px 0;font-size:13px;max-width:none' }, far.length ? [h('strong', {}, 'Moved most, of the 40 middle-sized groups: '), far.join('; '), '. '] : 'No group has four shows on both sides. ', h('span', { class: 'muted' }, vs.kind === 'y' ? 'Arrows: from the middle of a group’s older shows to the middle of its newer ones.' : `${vs.names[1]} is turned to fit ${vs.names[0]} first, so an arrow is a change of neighbours, not a rotated picture.${vs.lost ? ` ${vs.lost} shows have no text for ${vs.names[1]}; groups that mostly lack one have no arrow.` : ''}`)));
  }
  function nodeCard(vs) {
    if (node?.[0] === 'slate') {
      const q = territory?.slates[node[1]], y = yearNow(); if (!q || y == null) return null; const rows = q.inside(y).sort((a, b) => p.shows[b].year - p.shows[a].year || map.rank[a] - map.rank[b]);
      return [h('h2', {}, `${q.title}, ${territory.all ? 'released by' : 'on air in'} ${y}: ${rows.length} shows, newest first`), list(rows.slice(0, 40)), rows.length > 40 ? h('p', { class: 'muted' }, `and ${rows.length - 40} older ones`) : null, h('button', { type: 'button', onclick: () => { node = null; draw(); } }, 'Close')];
    }
    if (!node) return null; const [s, c] = node, C = now.at.clusters, all = byRank.filter(i => C[s][i] === c && now.keep(i)); if (!all.length || !C.names[s][c]) return null;
    const head = h('h2', {}, `${C.names[s][c]} `, tag({ tag: 'calculated', method: 'A group found by k-means in the full vectors of this layer, named by the genre and words that set it apart.' })), foot = h('p', {}, h('button', { type: 'button', onclick: () => sky.fit(all) }, 'Zoom to this group'), ' ', h('button', { type: 'button', onclick: () => { node = null; draw(); } }, 'Close'));
    const m = vs?.of(s).find(x => x.c === c), how = m && h('p', {}, `Moved ${m.far.toFixed(2)} of the map’s radius; ${{ 1: 'held together better than most groups', 0: 'spread about as most groups did', '-1': 'scattered more than most groups' }[m.held]}.`);
    const both = vs?.kind === 'l' ? all.filter(i => vs.there.clusters[s][i] >= 0) : [];
    if (!both.length) return [head, h('p', {}, `${all.length} shows${s === 'tiny' ? '' : ', the best known first'}.`), how, list(all.slice(0, 15)), foot];
    const T = vs.there.clusters, homes = new Map(); for (const i of both) { const q = T[s][i]; homes.set(q, (homes.get(q) || 0) + 1); } const [home, n] = [...homes].sort((a, b) => b[1] - a[1])[0] || [-1, 0], stay = both.filter(i => T[s][i] === home), left = both.filter(i => T[s][i] !== home);
    return [head, how, h('p', {}, `By ${vs.names[1]}, ${n} of the ${both.length} shows with a text for it fall into one group, “${T.names[s][home]}”; the others into ${homes.size - 1} more.${both.length < all.length ? ` ${all.length - both.length} of the ${all.length} shows here have none.` : ''}`), h('h3', {}, 'Still together'), list(stay.slice(0, 10)), h('h3', {}, 'Left for other groups'), h('ol', {}, left.slice(0, 15).map(i => h('li', {}, btn(i), h('span', { class: 'muted' }, ` to ${T.names[s][T[s][i]]}`)))), foot];
  }
  // The colour of a group: the class it has more of than the map as a whole, or the mean of a feeling.
  function tinting(by, sort) {
    const x = layerOf(by, more_); if (x?.kind === 'scale') { const r = ramp(x); return all => { const q = all.map(i => r.t[i]).filter(t => t != null); return q.length > 1 ? r.color(q.reduce((a, b) => a + b, 0) / q.length) : '#b4b4b4'; }; }
    if (READ.includes(by)) return all => { const x = all.filter(i => map.tone[by][i]); return x.length ? shade(x.reduce((t, i) => t + map.feel[by][i], 0) / x.length / 100) : '#b4b4b4'; };
    if (!sort || by === 'cluster') return null; const total = sort.classes.map(() => 1), over = p.shows.length; p.shows.forEach((_, i) => { const c = sort.of(i); if (c >= 0) total[c]++; });
    return all => { const n = sort.classes.map(() => 0); for (const i of all) { const c = sort.of(i); if (c >= 0) n[c]++; } const lift = n.map((x, c) => (x < 2 ? 0 : x / all.length / (total[c] / over))), c = lift.indexOf(Math.max(...lift)); return lift[c] > 0 ? sort.classes[c].color : '#b4b4b4'; };
  }

  // ---- boundaries: an SVM on the flat picture between the classes chosen (lib3d/svm.js), trained again when they or the filters change ----
  let trained = {}, learner = 0; const saying = h('span');
  // The net learns over about a second, a little per frame, and its shapes are drawn as they form.
  function learn(t) { cancelAnimationFrame(learner); const go = () => { if (dead || trained !== t) return; t.net.train(9); sky.again(); if (t.net.done()) { t.right = t.net.right(); saying.textContent = netSays(t); } else learner = requestAnimationFrame(go); }; learner = requestAnimationFrame(go); }
  const netSays = t => (t.right == null ? 'learning …' : `${pct(t.right)} of shows held back fall on the right side, each class counted equally; the SVM gets ${pct(t.got.right)}, guessing ${pct(t.got.chance)}.${t.right <= t.got.right + .02 ? ' No better than the simpler SVM.' : ''}`);
  function fence(sort, liked) {
    const kind = f('svm'), { st, at, ax, keep, layer } = now; if (!kind) return null;
    if (!st.flat) return { say: 'Boundaries (SVM) show on the flat map only.' };
    const ok = passes(), c = kind === 'liked' ? classesOf('liked', { p, map, at, liked, slateOf, more: more_ }) : kind === 'filter' ? { classes: [{ name: 'in the filter', color: '#0f766e' }, { name: 'the rest', color: '#7a7a7a' }], of: i => (ok(i) ? 0 : 1) } : sort || classesOf(f('by'), { p, map, at, liked, slateOf, more: more_ });
    if (!c) return { say: 'No boundaries for this colouring: only 24 shows have it.' };
    if (kind === 'filter' && !['of', 'net', 'decade', 'genre', 'only'].some(f)) return { say: 'Boundaries: set a filter first.' };
    const y = [], xy = [], tiny = []; p.shows.forEach((_, i) => { if (kind === 'filter' ? at.gone.has(i) : !keep(i)) return; const q = c.of(i); if (q < 0) return; y.push(q); tiny.push(at.clusters.tiny[i]); xy.push(at[ax][2 * i] / (1000 * at.radius[ax]), at[ax][2 * i + 1] / (1000 * at.radius[ax])); });
    const id = [layer, ax, kind, kind === 'by' ? f('by') || f('theme') : '', ...['of', 'net', 'decade', 'genre', 'only'].map(f), kind === 'liked' ? liked.join() : ''].join('|'); if (trained.id !== id) trained = { id, got: boundaries(xy, y, c.classes.length) };
    const b = trained.got; if (!b) return { say: 'Boundaries need at least four shows in each of two classes.' };
    if (f('how') === 'net') {
      const say = [`Boundaries (small neural net${kind === 'by' ? '' : `, ${c.classes.map(x => x.name).join(' against ')}`}): `, saying]; if (!trained.net) { trained.net = neural(xy, y, c.classes.length, tiny); learn(trained); } saying.textContent = netSays(trained); return { settle: true, under: hulls(trained.net, c.classes.map(x => x.color), f('theme') === 'night' ? night.tone : x => x), say };
    }
    return { under: regions(b.score, c.classes.map(x => x.color), f('theme') === 'night' ? night.tone : x => x), say: `Boundaries (SVM${kind === 'by' ? '' : `, ${c.classes.map(x => x.name).join(' against ')}`}): ${pct(b.right)} of shows held back fall on the right side, each class counted equally; guessing gives ${pct(b.chance)}.` };
  }

  function cardFor(i) {
    if (i == null || !now) return null;
    const lost = now.at.gone.has(i);
    const nearby = lost ? [] : now.nearest([i], 8);
    return card(ctx, { i, why: lost || !textOf(i) ? null : [textOf(i), ' ', tag(JUDGED)], because: nearby.length && textOf(nearby[0]) ? h('details', {}, h('summary', {}, 'Read why they are near'), h('ul', {}, nearby.map(j => h('li', {}, h('strong', {}, name(j)), why(j))))) : null, layer: SPACES.find(x => x[0] === now.layer)[1], centre: lost ? null : () => sky.centre(i, true), sits: lost ? null : signature(i), slug: p.shows[i].slug, extra, tone: map.tone, btn, evidence: now.ev, near: nearby, kin: map.edges.filter(e => e[0] === i || e[1] === i), region: extra.regions[extra.region[i]], motifs: extra.motif[i].map(k => extra.motifs[k]) });
  }

  const scaleBar = x => { const r = ramp(x); return h('span', {}, `${x.ends[0]} (${r.at(.05)})`, h('span', { 'aria-hidden': 'true', style: `display:inline-block;width:110px;height:9px;border-radius:5px;margin:0 7px;background:linear-gradient(90deg,${r.color(0)},${r.color(1)})` }), `${x.ends[1]} (${r.at(.95)}); half lie above ${r.at(.5)}`); };

  function draw() {
    controls();
    now = look();
    if (!now) { const l = layerNow(); return place(l).then(() => { if (!dead && layerNow() === l) draw(); }); }      // drawn when the layer's file is here
    const { st, layer, at, pic, dim, ax, keep, nearest, ev } = now, theme = f('theme'), by = byNow(), own_ = layerOf(by, more_), sized = own_?.kind === 'scale', sorted = EXTRA.some(x => x[0] === by) || (!!own_ && !sized), felt = !!by && !sorted && !sized, y = yearNow(); yearBar(y);
    const sel = st.sel.map(row).filter(i => i != null), cur = sel.at(-1), lost = cur != null && at.gone.has(cur), liked = taste.list().map(id => p.index.get(id)).filter(i => i != null);
    if (cur == null || lost) sky.release();
    const nbs = cur == null || lost ? [] : nearest([cur], 12), recs = liked.length ? nearest(liked, 20, taste.seen.list()) : [], kin = cur == null || lost ? [] : map.edges.filter(e => (e[0] === cur || e[1] === cur) && !at.gone.has(e[0]) && !at.gone.has(e[1]));
    const shown = Uint8Array.from(p.shows, (_, i) => (keep(i) ? 1 : 0)), pass = shown.slice(); let total = 0; for (const v of shown) total += v;
    for (const i of [...sel, ...kin.flatMap(e => e.slice(0, 2))]) if (!at.gone.has(i)) shown[i] = 1;
    const my = wantMyths(), motif = my && f('motif') !== '' ? my.families[+f('motif')] : null, lit = motif ? motif.near.filter(i => shown[i]) : my && region != null ? my.regions[region].near.filter(i => shown[i]) : [];
    const middleOf = nearby => { const q = middle(nearby); return [q[0], q[1], q[2] || 0]; }, middle = nearby => { const n = nearby.slice(0, 20).filter(i => !at.gone.has(i)); return Array.from({ length: dim }, (_, k) => n.reduce((a, i) => a + at[ax][i * dim + k], 0) / (1000 * at.radius[ax] * (n.length || 1))); };

    let base;
    const sort = sorted ? classesOf(by, { p, map, at, liked, slateOf, more: more_ }) : null;
    if (sized) { const r = ramp(own_), all = p.shows.map((_, i) => i); base = [{ color: '#b4b4b4', size: 1.5, alpha: .4, points: all.filter(i => r.t[i] == null) }, { colors: i => r.color(r.t[i]), size: own_.have < 600 ? 4.2 : 2.6, alpha: .9, points: all.filter(i => r.t[i] != null) }]; }
    else if (felt) base = dots(ctx, p, map, by);
    else if (sort) {
      const sets = [-1, ...sort.classes.keys()].map(c => [c, []]), of = new Map(sets); p.shows.forEach((_, i) => of.get(sort.of(i))?.push(i));
      base = sets.flatMap(([c, all]) => { const color = c < 0 ? POOL : sort.classes[c].color, a = c < 0 ? .35 : .8; return [{ color, size: c < 0 ? 1.7 : own_?.have < 600 ? 3.4 : 2.3, alpha: a, points: all.filter(i => map.tier[i]) }, { color, size: c < 0 ? 4 : 5.5, alpha: c < 0 ? .45 : 1, points: all.filter(i => !map.tier[i]) }]; });
    }
    else {
      const of = (t, r) => p.shows.flatMap((x, i) => (map.tier[i] === t && (!r || slateOf(x) === r) ? [i] : []));
      base = [{ color: POOL, size: 1.7, alpha: .5, points: of(2) }, ...slates.map(r => ({ color: r.color, size: 3, alpha: .75, points: of(1, r) })), ...slates.map(r => ({ color: r.color, size: 5.5, alpha: 1, points: of(0, r) }))];
    }
    const more = total < 350 ? 1.6 : total < 1000 ? 1.25 : 1;      // fewer shows, larger and stronger dots
    if (more > 1) base = base.map(q => (q.size < 3 ? { ...q, size: q.size * more, alpha: Math.min(1, q.alpha * more) } : q));
    if (f('rest') === 'on' && total < p.shows.length) {      // what the filters leave out, still there but faint
      const rest = p.shows.flatMap((_, i) => (pass[i] || at.gone.has(i) ? [] : [i])); base = [{ color: POOL, size: 1.4, alpha: .12, points: rest }, ...base.map(q => ({ ...q, points: q.points.filter(i => pass[i]) }))]; for (const i of rest) shown[i] = 1;
    }
    const paths = y == null || picked().length ? [] : cur != null && p.shows[cur].network ? [trail(p.shows.flatMap((x, i) => (x.network === p.shows[cur].network ? [i] : [])), at, ax, dim, slateOf(p.shows[cur])?.color || LINE)]
      : slates.map(r => trail(p.shows.flatMap((x, i) => (map.tier[i] < 2 && slateOf(x) === r ? [i] : [])), at, ax, dim, r.color));

    const meets = ['engine', 'character_question', 'theme', 'story'].includes(layer) ? layer : motif || f('lens') || f('ties') || region != null ? 'story' : null;      // the layers on which single myths sit among shows; elsewhere they show when asked for, placed by what drives them
    const lens = my && lensOf(my), twin = my && tale != null ? my.links.filter(l => [l.a, l.b].includes(my.regions[region].myths[tale].id)).flatMap(l => [l.a, l.b]) : [];
    const allTies = f('ties') === 'on', paired = new Set(my && allTies ? my.links.flatMap(l => [l.a, l.b]) : []);
    singles = my && meets && (allTies || motif || lens || region != null) ? my.regions.flatMap((r, k) => r.myths.flatMap((m, j) => (m.near[meets] && (twin.includes(m.id) || (motif ? m.motifs[f('motif')] : lens ? lens.of(m) : region != null ? region === k : paired.has(m.id))) ? [[k, j]] : []))) : [];
    const spots = {}; for (const [k, j] of singles) spots[my.regions[k].myths[j].id] = middleOf(my.regions[k].myths[j].near[meets]); const chosen = tale != null ? my.regions[region].myths[tale].id : null;
    const ties = my && (allTies || motif || region != null) ? my.links.filter(l => spots[l.a] && spots[l.b]).map(l => { const on = l.a === chosen || l.b === chosen; return { a: spots[l.a], b: spots[l.b], color: MYTH, width: on ? 2.4 : l.stated ? 1.1 : .9, dash: l.stated ? null : [3, 5], alpha: on ? .95 : (l.stated ? .4 : .22) * (chosen ? .5 : 1) }; }) : [];
    const first = [...sel, ...kin.flatMap(e => e.slice(0, 2)), ...nbs, ...lit.slice(0, 12), ...liked, ...recs], had = new Set();      // whose name comes first; then by how well known
    const order = [...first, ...(my && region == null ? byRank.slice(24) : byRank)].filter(i => (pass[i] || first.includes(i)) && shown[i] && !had.has(i) && had.add(i));
    const short = innerWidth < 760 ? 26 : 60, cut = t => (t.length > short ? `${t.slice(0, short).replace(/ \S*$/, '')} …` : t);
    const rows = p.shows.flatMap((_, i) => (pass[i] ? [i] : [])); if (theme === 'density') base = base.map(q => ({ ...q, alpha: q.alpha * .6 }));
    const net = wantLinks(layer), tints = sort ? (a, b) => { const c = sort.of(a); return c >= 0 && c === sort.of(b) ? sort.classes[c].color : '#64748b'; } : null;      // a link inside one class has its colour
    const own = []; if (net && sel.length) net.strength.forEach((t, k) => { const a = net.pairs[2 * k], b = net.pairs[2 * k + 1]; if ((sel.includes(a) || sel.includes(b)) && shown[a] && shown[b]) own.push({ from: a, to: b, color: '#0f766e', width: 1.2 + 2 * t, alpha: .45 + .5 * t }); });
    const land_ = slatesNow(); landNow(y); if (land_) { const grey = p.shows.map((_, i) => i); base = [{ color: POOL, size: 1.5, alpha: .2, points: grey }]; const S = new Set(land_.slates.flatMap(s => s.rows)), top = i => (!map.tier[i] ? 0 : liked.includes(i) ? 1 : 2); order.splice(0, order.length, ...first.filter(i => order.includes(i)), ...order.filter(i => S.has(i) && !first.includes(i)).sort((a, b) => top(a) - top(b) || map.rank[a] - map.rank[b])); }
    const vs = versus(), wall = fence(sort, liked), axes = vs && vs.kind !== 'y' ? null : namesOf(now), far = theme === 'islands', toned = theme === 'night' ? night.tone : c => c; duelBar(vs); if (!axes?.[end?.[0]]?.low) end = null;
    sky.draw({ axes, other: vs && vs.kind !== 'y' ? vs.b : null, arrows: vs?.arrows, bundled: net && cur == null ? bundled : null, fade: far || vs ? z => Math.min(1, Math.max(far ? .3 : .45, .3 + .35 * Math.log2(Math.max(1, z)))) : null, quick: theme !== 'density', settle: wall?.settle,
      flat: st.flat, pos: at[ax], radius: at.radius[ax], shown, years: born, paths, gain: gainNow(), links: net && { ...net, quiet: cur != null, color: (a, b) => (tints ? tints(a, b) : '#64748b') }, theme: theme === 'night' ? night : null, live: !!land_, under: [wall?.under, land_ ? bubbles(land_.slates, { circles: pic !== 'umap', tone: toned, last: span()[1] }) : null, theme === 'density' ? density(rows) : far ? groups(rows, at.clusters, tinting(by, sort), toned) : null, net && cur == null ? bundles(net, at.clusters, pass, toned('#64748b')) : null].filter(Boolean),
      groups: [...base, { color: MYTH, size: 3.6, alpha: .85, points: lit }, { color: NEXT, size: 4, alpha: 1, points: recs }, { color: LIKE, size: 5.5, alpha: 1, points: liked }],
      lines: [...ties, ...own, ...kin.map(([c, q, how, conf]) => ({ from: c, to: q, color: LINE, width: how === 0 ? 1.8 : 1, dash: how === 0 ? null : [4, 4], alpha: how === 0 ? .9 : conf >= 2 ? .6 : .3 }))],
      marks: lost ? [] : [...nbs.map(i => ({ i, ring: 6, width: 1, color: '#555' })), ...sel.filter(i => !at.gone.has(i)).map(i => ({ i, ring: 9 }))],
      shapes: my ? [...(motif || lens ? [] : my.regions).map((r, j) => ({ xyz: middle(r.near), color: MYTH, r: region == null || j === region ? 8 : 4, on: j === region, fill: j === region ? MYTH : '#fff', text: region == null || j === region ? cut(r.name) : '' })),
        ...singles.map(([r, j]) => { const m = my.regions[r].myths[j], c = lens?.of(m) || MYTH, main = motif && m.motifs[f('motif')] === 2, me = m.id === chosen; return { xyz: spots[m.id], color: c, r: me ? 6 : main ? 4.5 : lens ? 4 : 3, fill: lens || main || me ? c : '#fff', on: me, text: me || (chosen && twin.includes(m.id)) ? cut(m.title) : '' }; })] : [],
labels: { order, name, now: land_ ? (i, y) => first.includes(i) || land_.slates.some(s => s.n === p.shows[i].network && s.weight(i, Math.min(y, span()[1])) > .5) : null, bold: new Set(sel.filter(i => !at.gone.has(i))), off: () => 0 } });

    sky.year(y); filed = JSON.stringify({ ...st.filters, 'wide.year': 0 });
    key.replaceChildren(...[axes ? axisLine(axes, st.flat) : f('axes') !== 'off' && pic === 'umap' ? h('p', { class: 'muted map-legend', style: 'font-size:13px' }, 'UMAP: directions mean nothing here, so there are no axes.') : null, wall && h('p', { class: 'map-legend', style: 'font-size:13px' }, wall.say), legend([my && lens ? [h('strong', {}, `${lens.l.name}. Objection: `), lens.l.objection] : null, ...(lens ? lens.legend : []), theme === 'density' ? 'darker blue: more shows; lines: equal crowding' : theme === 'islands' ? 'areas: groups found in the full texts, sized by their shows; zoom in and they split; tap a name' : null, ...(land_ ? land_.slates.map(q => [swatch(q.color), q.title]) : sized ? [scaleBar(own_)] : felt ? feelingLegend(by) : sort ? sort.classes.map(c => [swatch(c.color), c.name]) : [...slates.map(r => [swatch(r.color), `${r.name}: large if one of the 24`]), [swatch(POOL), 'other shows']]), !land_ && own_ ? [`${own_.have} shows have this: ${own_.note} `, tag(own_.evidence)] : null,
      liked.length ? [swatch(LIKE), 'liked; pale: the 20 nearest you have not marked'] : null, cur != null ? 'circles: nearest to the pinned show' : null, kin.length ? 'line: parent or child on Wikipedia; dashed: a guess' : null,
      land_ ? 'grey: all other shows out by then; tap a bubble’s name for its shows' : y != null ? `faint: not out yet; path: the middle of the ${cur != null ? `${networkName(p.shows[cur].network)} shows` : 'two slates'} on air, year by year` : null, net ? 'links: each show’s 4 nearest; from afar, one line for all links between two groups' : null, vs ? 'arrows: groups' : null, ...(vs ? [[swatch(HELD[1]), 'held together'], [swatch(HELD[0]), 'as most'], [swatch(HELD[-1]), 'scattered']] : []), ties.length ? 'lines between stories: a page compares them; dashed: our guess' : null, my ? (motif ? 'filled diamonds: stories built on this motif; hollow: it is in them; purple dots: the shows nearest in words' : lens ? 'diamonds: single stories' : singles.length ? 'large diamonds: regions of myth; small: single stories' : 'diamonds: regions of myth; tap one, or pick a motif or a lens, for its stories') : null].filter(Boolean))].filter(Boolean));
    below.replaceChildren(...[
      h('p', {}, h('strong', {}, `${total} shows by ${layer === 'whole' ? 'the whole concept' : layerName(layer)}. `), h('span', { class: 'muted' },
        pic === 'umap' ? 'UMAP keeps near shows together; the distance between groups means nothing.' : `This picture holds ${pct(at.share[ax])} of the differences, so trust the lists more.`)),
      nodeCard(vs), poleCard(axes),
      my ? mythCard(my) : null,
      cur != null && !tooltip.extend ? [h('h2', {}, name(cur)), cardFor(cur)] : null,
      lost ? h('p', { class: 'muted' }, `${name(cur)} has no text for this layer.`) : null,
      nbs.length ? [h('h2', {}, `Nearest to ${name(cur)}${layer === 'whole' ? '' : ` by ${layerName(layer)}`} `, tag(ev)), textOf(cur) ? h('p', {}, h('strong', {}, `${name(cur)}: `), textOf(cur), ' ', tag(JUDGED)) : null, list(nbs, true)] : null,
      liked.length ? [h('h2', {}, 'Nearest to what you like, not yet marked ', tag(ev)), list(recs)] : h('p', { class: 'muted' }, cur == null ? 'Tap a dot, or find a show by name. ♡ marks a show you like: the nearest ones you have not marked are then listed here.' : '♡ marks a show you like.'),
    ].flat(Infinity).filter(Boolean));
    if (tooltip.extend) tooltip.refresh();
  }
  return () => { dead = true; pause(); halt(); cancelAnimationFrame(learner); clearTimeout(work); stops.forEach(s => s()); sky?.destroy(); tooltip.hide(); };
}
