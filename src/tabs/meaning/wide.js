// The map. Closeness (lists, rings) always comes from the full vectors through taste-maths, never from the picture.
import { h, redraw, tag } from '../../core/dom.js';
import { json } from '../../core/data.js';
import { networkName } from '../../core/lines.js';
import { near, unpack } from '../../core/taste-maths.js';
import { createStars } from '../../lib3d/stars.js';
import { pct, rosters, swatch } from '../../lib3d/map.js';
import { labelActions } from './actions.js';
import { createAround } from './around.js';
import { createBar } from './bar.js';
import { createGroups, outlines } from './groups.js';
import { brief, crowding, sized as bySize, sizes } from './sizes.js';
import { card, twoScores } from './card.js';
import './style.css';
import { align, bundled, bundles, groups, HELD, moves, step } from '../../lib3d/pyramid.js';
import { density, EIGHT, night } from '../../lib3d/themes.js';
import { sits, word as pole } from '../../lib3d/axes.js';
import { bubbles } from '../../lib3d/bubble.js';
import { history, LEAST, mixing, spark, usualDistance } from './slates.js';
import { hulls, neural } from '../../lib3d/net.js';
import { boundaries, regions } from '../../lib3d/svm.js';
import { classesOf, EXTRA, layerOf, menu, ramp } from './classes.js';
import { LAYERS, NAMES, PARTS, PICTURES, SHORT } from './explain.js';
import { CHOICES, dots, legend as feelingLegend, READ, shade } from './feelings.js';

const SIDE = 1.3;      // half the width of the square svm.js scores
const LIKE = '#b3204d', NEXT = '#e3a5b8', POOL = '#7a7a7a', LINE = '#191919', MYTH = '#7a48bd';
const small = 'padding:3px 8px;margin:2px 4px 2px 0', FEW = 3;
const plain = t => t.toLowerCase().normalize('NFD').replace(/&/g, ' and ').replace(/[^a-z0-9 ]/g, '').replace(/\s+/g, ' ').trim().replace(/^the (?=.)/, '');

export function mount(el, ctx) {
  const { store, tooltip, pool, taste, data } = ctx;
  const div = (c, ...k) => h('div', { class: c }, ...k), years = div(), circle = h('p', { class: 'note', hidden: true }), duel = div(), land = div(), key = div('map-key'), tells = h('p', { class: 'tells' }), empty = h('div', { class: 'nothing', hidden: true }), stage = div('stage'), board = div('board', tells, stage, div('seat', key), div('below-map', circle, duel, years, land)), head = div('first', h('p', { class: 'muted' }, 'Loading the shows…')), below = div('below'); el.append(head, below);
  const places = {}, pools = {}, stops = [];      // positions by layer; for one layer alone, the vectors its lists are made from
  let p = null, map = null, extra = null, sky = null, dead = false, word = '', controls = null, now = null, timer = 0;
  let myths = null, asked = false, region = null, tale = null, singles = [], end = null, node = null, mixed = 0, playing = 0, more_ = {};      // node: [step, number] of the group tapped; mixed: how far towards the state compared with
  let bar = null, atlas = false, full = false, asking = false, hush = false, drawnFor = null, around = null, outer = false, card_ = null, cardId = null, mine = null, wiping = null, pending = null, news = null, fading = false;      // mine: the reader's own groups; wiping: one about to be deleted; pending: one being computed again; news: [id, what came of it]      // singles: [region, myth] of the small diamonds drawn; atlas: the list of myth regions is open; full: the whole key

  Promise.all([pool.load(), json('map.json'), json('map-cards.json'), json('map-layers.json'), place('whole')])
    .then(([a, b, c, d]) => { if (dead) return; if (!b || !c) throw new Error('The map is not built yet (scripts/map/build.py).'); p = a; map = b; extra = c; more_ = d?.layers || {}; start(); })
    .catch(e => { console.error(e); head.replaceChildren(h('p', { class: 'error' }, e.message)); });
  async function place(l) {
    const [at, bin] = await Promise.all([json(`map-${l}.json`), l === 'whole' ? null : fetch(`${import.meta.env.BASE_URL}data/map-${l}.bin`).then(r => r.arrayBuffer())]);
    if (!at) throw new Error(`No map for ${l} yet.`);
    if (bin) { const dims = bin.byteLength / p.shows.length; pools[l] = { shows: p.shows, index: p.index, dims, vectors: unpack(bin, dims) }; }
    places[l] = { ...at, gone: new Set(at.without) };
  }

  const raw = k => store.get().filters[`wide.${k}`] || '', many_ = o => store.set({ filters: Object.fromEntries(Object.entries(o).map(([k, v]) => [`wide.${k}`, v || null])) }), put = (k, v) => many_({ [k]: v });
  // While two maps are compared, what belongs to one of them only waits; it comes back afterwards.
  const WAIT = ['blend', 'time', 'b1', 'b2', 'b3', 'myths', 'motif', 'lens', 'ties', 'svm'], comparing = () => !!raw('vs'), f = k => (WAIT.includes(k) && comparing() ? '' : raw(k));
  const SCORES = [['critics', 'Critics'], ['audience', 'Audience']], FILTERS = ['of', 'net', 'decade', 'genre', 'critics', 'audience', 'only', 'in', 'out', 'my'], filtering = (k, g = raw) => (k === 'my' ? /(^|,)[oh]:/.test(g('my')) : !!g(k)), unfiltered = () => ({ ...Object.fromEntries(FILTERS.map(k => [k, null])), my: modes().filter(m => m[0] === 'l').map(m => m.join(':')).join(','), myall: null });
  // The reader's groups in use: [[o only, h hide or l outline, id]].
  const modes = () => raw('my').split(',').filter(Boolean).map(x => x.split(':')), modeOf = id => modes().find(m => m[1] === id)?.[0] || '', setMode = (id, m) => put('my', [...modes().filter(x => x[1] !== id), ...(m ? [[m, id]] : [])].map(x => x.join(':')).join(','));
  // Values that no longer exist, or that contradict each other, as in old addresses. Returns true if it changed something: a new draw follows.
  // Each kept group is a colour of its own; all of them together are one more.
  let tinted = '';
  function groupColours() {
    const v = `${mine.version()}`; if (tinted === v) return; tinted = v; for (const k in more_) if (k.startsWith('my_')) delete more_[k]; const l = mine.all(), ev = { tag: 'calculated', method: 'Groups kept by the reader. Who is in one was fixed when it was kept; its card says how it was made.' };
    for (const g of l) { const q = mine.rows(g); more_[`my_${g.id}`] = { group: 'My groups', name: g.name, kind: 'class', classes: [g.name, 'not in it'], colors: [g.color, '#7a7a7a'], values: p.shows.map((_, i) => (q.has(i) ? 0 : 1)), have: q.size, note: 'a group you kept', evidence: ev }; }
    if (l.length > 1) { const some = l.slice(0, 7), sets = some.map(mine.rows), at = p.shows.map((_, i) => { const n = sets.flatMap((q, k) => (q.has(i) ? [k] : [])); return n.length > 1 ? some.length : n.length ? n[0] : -1; }); more_.my_all = { group: 'My groups', name: 'all my groups', kind: 'class', classes: [...some.map(g => g.name), 'in several'], colors: [...some.map(g => g.color), '#191919'], values: at, have: at.filter(x => x >= 0).length, note: l.length > 7 ? 'the first seven of your groups' : 'the groups you kept', evidence: ev }; }
  }
  const used = () => [...new Set([...modes().map(m => m[1]), ...[raw('in'), ...raw('out').split(',')].filter(t => t.startsWith('m:')).map(t => t.slice(2)), ...(raw('by') === 'x:my_all' ? mine.all().map(g => g.id) : raw('by').startsWith('x:my_') ? [raw('by').slice(5)] : [])])].filter(id => mine.find(id));
  let unsent = [], lostSets = 0, readFrom = '';
  let bent = false, lent = true;      // bent: borders flattened the map; lent: the slate switched the years on. Each undoes what it did.
  function mend() {
    const kept = modes().filter(m => mine.find(m[1]) && 'ohl'.includes(m[0])).map(m => m.join(':')).join(','); const st = store.get(), o = {}, [kind, what] = raw('vs').split(':'), okVs = !raw('vs') || (kind === 'l' && what !== layerNow() && (what === 'whole' || map.layers.includes(what))) || (kind === 'p' && ['refit', 'fixed', 'umap'].includes(what) && what !== picNow()) || (kind === 'y' && +what > 1900 && +what < 2100);
    for (const [k] of SCORES) if (raw(k) && !(more_[k] && /^\d+$/.test(raw(k)) && +raw(k) <= 100)) o[k] = null;
    if (raw('size') && more_[raw('size')]?.kind !== 'scale') o.size = null;
    if (raw('blend') && (raw('pic') === 'umap' || !/^[1-9]\d?$/.test(raw('blend')))) o.blend = null;
    if (!okVs) o.vs = null; if (raw('by') && !menu(CHOICES, more_).some(g => g[1].some(x => x[0] === raw('by')))) { o.by = null; o.only = null; }
    if (raw('theme') === 'night') { o.theme = null; o.night = 'on'; } else if (raw('theme') && !['density', 'islands'].includes(raw('theme'))) o.theme = null; if (raw('svm') && raw('theme')) o.theme = null; if (raw('svm') && !['by', 'filter', 'liked'].includes(raw('svm'))) o.svm = null; if (kept !== raw('my')) o.my = kept || null; { const w = mine.write(used()); unsent = w.left; if (w.text !== raw('sets')) o.sets = w.text || null; } if (raw('in').startsWith('m:') && !setOf(raw('in'))) o.in = null; if (raw('myall') && !kept) o.myall = null; if (raw('in') && !/^[gctrm]:/.test(raw('in'))) o.in = null; if (raw('pic') && !['pca24', 'umap'].includes(raw('pic'))) o.pic = null;
    if (raw('b1') && !bigNets().some(x => x[0] === raw('b1'))) Object.assign(o, { b1: null, b2: null, b3: null }); if (bent && !raw('svm') && st.flat) { bent = false; store.set({ flat: false }); return true; }      // borders had flattened the map
    const flat = raw('svm') && o.svm !== null && !st.flat; if (flat) bent = true; if (!Object.keys(o).length && !flat) return false; store.set({ ...(flat ? { flat: true } : {}), filters: Object.fromEntries(Object.entries(o).map(([k, v]) => [`wide.${k}`, v])) }); return true;
  }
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
  const why = i => { const t = textOf(i); return t ? h('div', { class: 'words' }, t) : null; };
  const gainNow = () => (f('gain') === '' ? 0.4 : +f('gain') / 100);
  const layerNow = () => (map.layers.includes(store.get().layer) ? store.get().layer : 'whole'), layerName = l => NAMES[l];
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

  const byPick = () => raw('by') || (raw('theme') === 'islands' || raw('vs') ? 'cluster' : 'net'), byNow = () => (byPick() === 'net' ? '' : byPick());      // groups are easier to follow in their own colours
  // A set of shows as a word in the address: g:<layer>:<step>:<n> a group; c:<colour>:<n> a class of a colouring; t:<colour>:<0 or 1> the fifty furthest at an end of
  // a scale; r:<n> the shows nearest to a region of myth. `in` holds one, `out` several.
  const sets_ = {};
  function setOf(token) {
    const key = `${token}/${layerNow()}/${axed}/${mine?.version()}`; if (sets_[key]) return sets_[key]; const parts = token.split(':'); let rows = null, title = '';
    if (parts[0] === 'g') { const at = places[parts[1]]; if (!at) { if (map.layers.includes(parts[1]) || parts[1] === 'whole') place(parts[1]).then(() => !dead && draw()); return null; } const c = at.clusters[parts[2]], n = +parts[3]; if (!c) return null; rows = c.flatMap((x, i) => (x === n ? [i] : [])); title = at.clusters.names[parts[2]][n]; }
    else if (parts[0] === 'c' || parts[0] === 't') { const by = parts.slice(1, -1).join(':'), n = +parts.at(-1), at = places[layerNow()]; if (!at) return null; if (parts[0] === 'c') { const k = classesOf(by === 'net' ? '' : by, { p, map, at, liked: [], slateOf, more: more_ }); if (!k) return null; rows = p.shows.flatMap((_, i) => (k.of(i) === n ? [i] : [])); title = k.classes[n]?.name || (by === 'net' ? 'other networks' : 'the rest'); } else { const x = layerOf(by, more_); if (x?.kind !== 'scale') return null; rows = p.shows.map((_, i) => i).filter(i => x.values[i] != null).sort((i, j) => (x.values[i] - x.values[j]) * (n ? -1 : 1)).slice(0, 50); title = `the fifty most “${x.ends[n]}”`; } }
    else if (parts[0] === 'r') { const q = extra.regions[+parts[1]]; if (!q) return null; rows = extra.region.flatMap((x, i) => (x === +parts[1] ? [i] : [])); title = `near “${q.name}”`; }
    if (parts[0] === 'm') { const g = mine?.find(parts[1]); return g ? { rows: mine.rows(g), title: g.name } : null; }
    return rows?.length ? (sets_[key] = { rows: new Set(rows), title }) : null;
  }
  // Colours for the named axes of the picture shown: how far along each show lies. They stand in the menu like any other scale.
  let axed = '';
  function axisColours() {
    const l = layerNow(), at = places[l], ax = picNow() + (store.get().flat ? 2 : 3), id = `${l}/${ax}`; if (!at || axed === id) return; axed = id; for (const k of [0, 1, 2]) delete more_[`axis${k}`]; const d = +ax.slice(-1);
    (at.axes?.[ax] || []).forEach((a, k) => { if (a.clear) more_[`axis${k}`] = { group: 'Axes', name: `${a.low.word} – ${a.high.word}`, kind: 'scale', values: p.shows.map((_, i) => (at.gone.has(i) ? null : Math.round(at[ax][i * d + k] / at.radius[ax]) / 10)), ends: [a.low.word, a.high.word], have: p.shows.length - at.gone.size, note: 'where a show lies along this axis of the picture', evidence: { tag: 'calculated', method: 'Place on the axis; 100 is the edge of the map. The words name the ends, not each show on the way.' } }; });
  }
  // From an arrangement by differences (0) to the neighbourhoods (100). pulled: where the slider stands while it is dragged; the renderer then mixes the two pictures.
  let pulled = null, landed = false, from24 = false;
  const baseNow = () => (raw('pic') === 'pca24' || (raw('pic') === 'umap' && from24) ? 'fixed' : 'refit'), blendNow = () => pulled ?? (comparing() ? 0 : +f('blend') || 0), NO_AXES = 60;
  function lean(layer, base, dim) {      // the neighbourhoods, turned and mirrored so that the shows travel as little as they can from that picture
    const at = places[layer], key = `${base}${dim}`; if ((at.lean ||= {})[key]) return at.lean[key]; const a = unit(layer, base + dim), b = unit(layer, `umap${dim}`), rows = p.shows.flatMap((_, i) => (at.gone.has(i) ? [] : [i])), o = align(a, b, rows, dim);
    const mid = v => [0, 1, 2].map(k => rows.reduce((t, i) => t + v[3 * i + k], 0) / rows.length), m = mid(o), wide = (v, c) => Math.sqrt(rows.reduce((t, i) => t + [0, 1, 2].reduce((q, k) => q + (v[3 * i + k] - c[k]) ** 2, 0), 0)), s = wide(b, mid(b)) / wide(o, m); for (let i = 0; i < o.length; i++) o[i] = (o[i] - m[i % 3]) * s;
    return at.lean[key] = o;
  }
  function turnUmap(l) {      // once per layer: the neighbourhoods lie on the main differences from the start; their shape and size stay
    const at = places[l]; if (at.turned) return; at.turned = true; for (const d of [2, 3]) { const o = lean(l, 'refit', d), out = new Float32Array(d * p.shows.length); for (let i = 0; i < p.shows.length; i++) for (let k = 0; k < d; k++) out[d * i + k] = o[3 * i + k]; at[`umap${d}`] = out; at.radius[`umap${d}`] = .001; delete units[`${l}/umap${d}`]; }
  }
  function blended(layer, base, dim, w) {      // the places of a mix, kept as one more picture of the layer
    const at = places[layer], ax = `mix${dim}`, key = `${base}/${w}`; if (at.mixed?.[ax] === key) return ax; const a = unit(layer, base + dim), b = lean(layer, base, dim), out = new Float32Array(dim * p.shows.length), t = w / 100;
    for (let i = 0; i < p.shows.length; i++) for (let k = 0; k < dim; k++) out[dim * i + k] = a[3 * i + k] + (b[3 * i + k] - a[3 * i + k]) * t; at[ax] = out; at.radius[ax] = .001; (at.mixed ||= {})[ax] = key; return ax;
  }
  const picNow = () => ({ umap: 'umap', pca24: 'fixed' }[f('pic')] || 'refit');

  function passes() {
    const least = SCORES.filter(([k]) => f(k) && more_[k]).map(([k]) => [more_[k].values, +f(k)]);      // a show without the score is not among them
    const net = f('net'), dec = +f('decade') || 0, fam = map.families.indexOf(f('genre')), of = f('of'), k = f('only') === '' ? null : klass(), one = +f('only'), exact = k && (k.exact || k.of), only = f('in') && setOf(f('in'))?.rows, not = f('out').split(',').filter(Boolean).map(t => setOf(t)?.rows).filter(Boolean), my = f('my') && mine ? modes().map(([m, id]) => [m, mine.find(id)]).filter(x => x[1]).map(([m, g]) => [m, mine.rows(g)]) : [], ins = my.filter(x => x[0] === 'o').map(x => x[1]), outs = my.filter(x => x[0] === 'h').map(x => x[1]), every = f('myall') === 'on';
    return i => { const x = p.shows[i]; return least.every(([v, n]) => v[i] != null && v[i] >= n) && (!of || map.tier[i] <= (of === '24' ? 0 : 1)) && (!net || x.network === net) && (!dec || Math.floor(x.year / 10) * 10 === dec) && (fam < 0 || (map.family[i] >> fam) & 1) && (!exact || exact(i) === one) && (!only || only.has(i)) && !not.some(q => q.has(i)) && (!ins.length || (every ? ins.every(q => q.has(i)) : ins.some(q => q.has(i)))) && !outs.some(q => q.has(i)); };
  }

  const klass = () => { const at = places[layerNow()]; return at && layerOf(byNow(), more_)?.kind !== 'scale' ? classesOf(byNow(), { p, map, at, liked: [], slateOf, more: more_ }) : null; };
  let closeCard = null, nearFor = null;
  const makeAround = () => createAround({ pool, count: () => +raw('near') || null, put: v => put('near', v && String(v)), changed: () => !dead && draw(), again: () => sky.again(), focus: () => store.get().filters['space.focus'] || '', setFocus: v => store.set({ filters: { 'space.focus': v } }), tint: () => raw('knots') === 'on', on: () => raw('nb') !== 'off', off: () => put('nb', 'off') });
  // The slow turn: as the reader chose on this device (shared with Space), else while a show is pinned.
  let chose = null; try { chose = localStorage.getItem('slate-explorer.idle'); } catch { /* a sandboxed page has no storage */ }
  const idleNow = () => (chose ? chose === 'on' : store.get().sel.length > 0);
  const shut = () => { outer = false; wiping = null; node = end = region = tale = null; atlas = false; };
  let byRank = null, born = null, filed = '';
  function start() {
    born = Float32Array.from(p.shows, x => x.year || 9999);
    mine = createGroups({ shows: p.shows, index: p.index, changed: () => !dead && draw() }); stops.push(mine.stop);
    byRank = p.shows.map((_, i) => i).sort((a, b) => map.rank[a] - map.rank[b]);
    sky = createStars(stage, { label: 'Map of shows by meaning. Search and the lists below say the same in words.',
      onpick: (q, deep) => {      // the view then turns so that the show just stays in the frame; a double tap turns around the show itself
        if (q.i != null) { shut(); if (!deep || !store.get().sel.includes(idOf(q.i))) tooltip.pin('show', idOf(q.i)); return setTimeout(() => (store.get().sel.includes(idOf(q.i)) ? sky.centre(q.i, deep) : sky.release()), 80); }
        if (q.node?.[0] === 'knot') { around.press(q.node[1]); sky.again(); return; } if (q.node) { const same = String(node) === String(q.node); shut(); node = same ? null : q.node; draw(); return; }
        if (q.pole) { const same = String(end) === String(q.pole); shut(); end = same ? null : q.pole; draw(); return; }
        node = end = null;
        const large = f('motif') !== '' || f('lens') ? 0 : myths.regions.length;
        if (q.shape < large) { region = region === q.shape ? null : q.shape; tale = null; } else [region, tale] = singles[q.shape - large];
        draw();
      },
      // An empty place inside a region stands for the region.
      onmenu: (kind, id, x, y) => { const k = kind === 'map' ? regionAt(x, y) : -1; if (k >= 0) ctx.menu.at('region', ['region', k, 'place'], x, y); else ctx.menu.at(kind, kind === 'show' ? idOf(id) : id, x, y); },
      onhover: q => (q?.i != null ? tooltip.show('show', idOf(q.i), sky.where(q.i)) : tooltip.hide()) });

    stage.append(empty); const tally = fn => { const m = new Map(); p.shows.forEach((x, i) => { for (const v of fn(x, i)) m.set(v, (m.get(v) || 0) + 1); }); return [...m].sort((a, b) => b[1] - a[1]); };
    const lists = { nets: tally(x => (x.network ? [x.network] : [])).map(([n, c]) => [n, `${networkName(n)} (${c})`]), decs: tally(x => (x.year ? [Math.floor(x.year / 10) * 10] : [])).sort((a, b) => b[0] - a[0]).map(([d, c]) => [d, `${d}s (${c})`]), fams: tally((_, i) => map.families.filter((_, k) => (map.family[i] >> k) & 1)).map(([g, c]) => [g, `${g} (${c})`]) };
    const text = (l, v) => (l.find(x => String(x[0]) === v)?.[1] || v).replace(/ \(\d+\)$/, ''), kinds = () => { const k = klass(); if (!k) return null; const all = k.each || k.classes.map(c => c.name), n = all.map(() => 0); p.shows.forEach((_, i) => { const c = (k.exact || k.of)(i); if (c >= 0) n[c]++; }); return { name: k.name, options: all.map((t, i) => [i, `${t} (${n[i]})`]).filter((_, i) => n[i]) }; };
    for (const [k, t] of SCORES) if (more_[k]) (lists.scores ||= []).push([k, t, n => more_[k].values.filter(v => v != null && v >= n).length]);
    // How many shows a colour covers stands in the menu, and those that cover few come last.
    const few = v => { const x = layerOf(v, more_); return x ? x.have : READ.includes(v) ? map.tone[v].filter(Boolean).length : CHOICES.some(c => c[0] === v && v) ? 24 : null; };
    const colours = menu(CHOICES, more_).map(([g, l]) => [g, l.map(([v, t]) => [v, few(v) != null && few(v) < p.shows.length * .8 ? `${t} (${few(v).toLocaleString('en')})` : t, few(v) ?? 1e9]).sort((a, b) => (a[2] < 250) - (b[2] < 250)).map(x => x.slice(0, 2))]).sort((a, b) => (a[0] === 'Feeling') - (b[0] === 'Feeling'));
    const SLATE = { 'wide.b1': null, 'wide.b2': null, 'wide.b3': null };
    // What a dot's size can stand for: any number of map-layers.json. The axes are not among them: they change with the layer.
    const amounts = menu([], more_).flatMap(([g, l]) => (g === 'Axes' || g === 'My groups' ? [] : l.map(([v]) => v.slice(2)).filter(k => more_[k]?.kind === 'scale'))).map(k => [k, more_[k].have < p.shows.length * .8 ? `${more_[k].name} (${more_[k].have.toLocaleString('en')})` : more_[k].name]);
    const api = { raw, amounts, put, comparing, lists, kinds, layer: layerNow, layers: () => Object.keys(NAMES).filter(l => l === 'whole' || map.layers.includes(l)), by: byPick, colours: () => [...colours, ...menu([], more_).filter(g => g[0] === 'Axes' || g[0] === 'My groups')], flat: () => store.get().flat, share: () => { const x = places[layerNow()]?.share[picNow() + (store.get().flat ? 2 : 3)]; return x && x < 1 ? pct(x) : ''; },
      setLayer: l => store.set({ layer: l }), setBy: v => many_({ by: v, only: null }), setPic(v) { from24 = v === 'umap' && baseNow() === 'fixed'; many_({ pic: v, blend: null }); },
      blend: () => ({ w: raw('pic') === 'umap' ? 100 : +raw('blend') || 0, start: baseNow() === 'fixed' ? 'the 24’s differences' : 'main differences', wait: comparing() ? 'Waits while you compare two maps.' : '' }),
      pull(w) { const first = pulled == null; pulled = w; if (first) draw(); else sky.mix(w / 100); },
      setBlend(w) { const base = baseNow(); pulled = null; sky.mix(0); landed = w < 100 || base === 'refit'; from24 = base === 'fixed'; const was = store.get(); many_(w >= 100 ? { pic: 'umap', blend: null } : { pic: base === 'fixed' ? 'pca24' : null, blend: w > 0 ? w : null }); if (store.get() === was) draw(); landed = false; }, setFlat: flat => { bent = false; store.set({ flat, filters: flat ? {} : { 'wide.svm': null } }); },
      behind: () => (raw('svm') ? 'borders' : raw('theme')), setBehind(v) {      // borders start between classes that do lie apart: a filter against the rest, the colours, or else less and more dread
        const filtered = FILTERS.some(k => filtering(k)), kind = filtered ? 'filter' : 'by', dread = v === 'borders' && !filtered && (byPick() === 'net' || !classesOf(byNow(), { p, map, at: places[layerNow()], liked: [], slateOf, more: more_ })); if (v === 'borders' && !store.get().flat) bent = true; store.set({ ...(v === 'borders' ? { flat: true } : {}), filters: { 'wide.svm': v === 'borders' ? kind : null, 'wide.theme': v === 'borders' ? null : v || null, ...(dread ? { 'wide.by': 'dread', 'wide.only': null } : {}) } });
      },
      others: () => [['Another story layer', Object.keys(NAMES).filter(l => l !== layerNow() && (l === 'whole' || map.layers.includes(l))).map(l => [`l:${l}`, NAMES[l]])], ['Another arrangement', [['refit', 'main differences'], ['fixed', 'differences among the 24'], ['umap', 'neighbourhoods']].filter(([k]) => k !== picNow()).map(([k, t]) => [`p:${k}`, t])], ['Older and newer shows', [1980, 2000, 2010, 2020].map(y => [`y:${y}`, `up to ${y}, and since`])]],
      setCompare: v => { mixed = 0; shut(); put('vs', v); }, setYears: on => many_({ time: on ? 'on' : null, ...(on ? { year: raw('year') || '1990' } : { b1: null, b2: null, b3: null }) }),
      idle: on => { if (on != null) { chose = on ? 'on' : 'off'; try { localStorage.setItem('slate-explorer.idle', chose); } catch { /* kept for this visit only */ } draw(); } return idleNow(); }, near: () => raw('nb') !== 'off', tinted: () => raw('knots') === 'on', pinned: () => !!store.get().sel.length, slot: () => (fading ? around?.slot : null),
      slates: () => ({ on: !!raw('b1'), pickers: slatePickers() }), setSlate: (k, v) => { if (k === 'b1' && v && !raw('b1')) lent = !raw('time'); store.set({ filters: { [`wide.${k}`]: v || null, ...(k === 'b1' ? (v ? { 'wide.time': 'on', 'wide.year': raw('time') ? raw('year') || null : String(span()[1]) } : { ...SLATE, ...(lent ? { 'wide.time': null, 'wide.year': null } : {}) }) : {}), ...(k === 'b2' && !v ? { 'wide.b3': null } : {}) } }); },
      gain: () => { const e = h('input', { type: 'range', min: 0, max: 100, 'data-k': 'gain', 'aria-label': 'How many links', oninput: x => sky.gain(x.target.value / 100), onchange: x => put('gain', x.target.value) }); e.value = gainNow() * 100; return e; },
      myths: () => myths && { motifs: myths.families.map((x, k) => [k, x.name, Object.values(myths.of).filter(m => m.motifs[k]).length]).sort((a, b) => b[2] - a[2]).map(([k, n, c]) => [k, `${n} (${c})`]), lenses: myths.lenses.map(l => [l.id, l.name]) }, mineList: () => mine.all().map(g => ({ id: g.id, name: g.name, n: mine.rows(g).size, color: g.color, mode: modeOf(g.id), guest: g.guest })), setMode, openMine: id => { bar.close(); shown_(id); }, likes: () => taste.list().length, keepLiked: () => { const id = keepSet('liked shows', 'my liked shows', { t: 'liked' }); if (id) { bar.close(); shown_(id); } }, keepShown: () => { const id = keepSet('filter', bar.filterName() || 'everything shown', { t: 'shown' }); if (id) { bar.close(); shown_(id); } }, lostSets: () => lostSets,
      setMotif: v => { shut(); hush = false; put('motif', v); }, filterName: () => api.chips().filter(c => FILTERS.includes(c.k.split(':')[0]) && modeOf(c.mine) !== 'l').map(c => c.text).join(' and '), picture: () => (blendNow() ? `Each dot lies ${blendNow()}% of the way from the ${baseNow() === 'fixed' ? '24’s' : 'main'} differences (PCA) to the neighbourhoods (UMAP). ${blendNow() < NO_AXES ? 'The axes mean less the further you go' : 'The axes no longer hold'}.` : PICTURES[raw('pic')](api.share())), regions: () => { shut(); atlas = true; draw(); },
      // Said beside the minimums: how many shows have no score, and so are hidden by one.
      unscored() { const have = SCORES.filter(([k]) => more_[k]), set = have.filter(([k]) => raw(k)), n = l => p.shows.filter((_, i) => l.some(([k]) => more_[k].values[i] == null)).length.toLocaleString('en'); return !have.length ? '' : set.length ? `${n(set)} of all ${p.shows.length.toLocaleString('en')} shows have no ${set.map(q => q[1].toLowerCase()).join(' or no ')} score and are hidden.` : `A minimum hides shows without a score: ${have.map(q => `${n([q])} have none from ${q[0] === 'critics' ? 'critics' : 'the audience'}`).join(', ')}.`; },
      filters: () => FILTERS.filter(k => filtering(k)).length, count: () => [now ? now.total ?? p.shows.length : p.shows.length, p.shows.length],
      chips() {
        const c = [], add = (k, t, ...keys) => c.push({ k, text: t, waits: WAIT.includes(k) && comparing(), off: () => many_(Object.fromEntries([k, ...keys].map(x => [x, null]))) }), k = raw('only') !== '' && kinds();
        if (raw('of')) add('of', raw('of') === '24' ? 'only the 24' : 'Apple and HBO'); if (raw('net')) add('net', text(lists.nets, raw('net'))); if (raw('decade')) add('decade', text(lists.decs, raw('decade'))); if (raw('genre')) add('genre', raw('genre')); for (const [n, t] of SCORES) if (raw(n)) add(n, `${t.toLowerCase()} ${raw(n)}+`), c.at(-1).note = api.unscored(); if (k) add('only', text(k.options, raw('only'))); if (raw('in')) add('in', setOf(raw('in'))?.title || 'a group'); raw('out').split(',').filter(Boolean).forEach((t, n, l) => c.push({ k: `out:${t}`, text: `without ${setOf(t)?.title || 'a group'}`, off: () => put('out', l.filter(x => x !== t).join(',')) }));
        for (const [m, id] of modes()) { const g = mine.find(id); if (g) c.push({ k: `my:${id}`, mine: id, text: { o: `${g.name} (${g.made?.from || 'group'})`, h: `without ${g.name}`, l: `outline: ${g.name}` }[m], note: unsent.includes(id) ? 'Too many groups for the address: this one stays on your device' : null, off: () => setMode(id, '') }); } if (raw('myall') === 'on' && modes().filter(m => m[0] === 'o').length > 1) add('myall', 'in all of them');
        if (raw('size')) add('size', `size: ${more_[raw('size')]?.name}`); if (raw('theme')) add('theme', raw('theme') === 'density' ? 'crowding' : 'groups'); if (raw('svm')) add('svm', 'borders'); if (raw('vs')) add('vs', `compared: ${raw('vs').startsWith('l:') ? SHORT[raw('vs').slice(2)] : api.others().flatMap(g => g[1]).find(x => x[0] === raw('vs'))?.[1] || ''}`);
        if (raw('time') && !raw('b1')) add('time', 'years'); if (raw('b1')) c.push({ k: 'b1', text: `slate: ${picked(raw).map(networkName).join(', ')}`, waits: comparing(), off: () => many_({ b1: null, b2: null, b3: null, ...(lent ? { time: null, year: null } : {}) }) }); if (raw('links')) add('links', 'links'); if (raw('myths')) add('myths', 'myths', 'motif', 'lens', 'ties');
        if (raw('blend')) add('blend', `${raw('blend')}% neighbourhoods`); if (raw('pic')) add('pic', raw('pic') === 'umap' ? 'neighbourhoods' : 'the 24’s differences'); if (raw('night')) add('night', 'night'); if (store.get().flat && !raw('svm')) c.push({ k: 'flat', text: 'flat', off: () => api.setFlat(false) }); return c;
      },
      clear: () => { shut(); store.set({ flat: false, filters: Object.fromEntries(Object.keys(store.get().filters).filter(k => k.startsWith('wide.') && !['wide.by', 'wide.gain'].includes(k)).map(k => [k, null])) }); },
      fit: () => sky.fit(p.shows.flatMap((_, i) => (now?.keep(i) ? [i] : []))), open: i => { shut(); if (!store.get().sel.includes(idOf(i))) tooltip.pin('show', idOf(i)); if (!places[layerNow()]?.gone.has(i)) setTimeout(() => sky.goto(i), 80); },
      find(word) { const q = plain(word), parts = q.split(' '); if (q.length < 2) return null; const rank = i => { const t = plain(name(i)); return t === q ? 0 : t.startsWith(q) ? 1 : t.includes(q) ? 2 : 3; }; return p.shows.flatMap((x, i) => (parts.every(w => plain(x.title).includes(w)) ? [i] : [])).sort((a, b) => rank(a) - rank(b) || name(a).length - name(b).length).slice(0, 8).map(i => [`${name(i)}${p.shows[i].year ? ` (${p.shows[i].year})` : ''}`, i]); },
    };
    const act = { ...api, row, show: i => p.shows[i], pinned: i => store.get().sel.includes(idOf(i)), placed: i => !places[layerNow()]?.gone.has(i), centre: i => sky.centre(i, true), near: () => raw('nb') !== 'off', wider: d => around?.step(d), netName: networkName, genreOf: i => map.families.find((_, k) => (map.family[i] >> k) & 1),
      neighbours(i, on) { if (on && !store.get().sel.includes(idOf(i))) tooltip.pin('show', idOf(i)); put('nb', on ? null : 'off'); }, set: o => many_(o), tokenName: t => setOf(t)?.title || 'Group', groupToken: id => `g:${layerNow()}:${id[0]}:${id[1]}`, byGroup: () => byPick() === 'cluster', hide: t => put('out', [...new Set([...raw('out').split(',').filter(Boolean), t])].slice(-6).join(',')),
      zoomTo: t => sky.fit([...setOf(t).rows].filter(i => now.keep(i))), list: id => { shut(); node = id; draw(); }, fence: fenceOff, mode: modeOf, setMode, mineOf: id => mine.find(id), wipe: id => { wiping = id; shown_(id); }, openMine: shown_,
      keepToken: (t, from) => { const id = keepSet(from, setOf(t)?.title || 'Group', { t: 'token', token: t }); if (id) shown_(id); }, keepNear: () => { const nb = now.nb, id = nb && keepSet('neighbours', `near ${name(nb.i)}`, { t: 'near' }, [`${nb.members.length} shows within ${nb.R.toFixed(2)} of it in the full texts, and the show itself.`]); if (id) shown_(id); }, keepKnot: n => { const G = around?.knot(n), id = G && keepSet('knot', G.text, { t: 'knot', shows: G.rows.map(i => p.shows[i].id) }, [`A knot among the neighbours of ${name(now.nb.i)}.`]); if (id) shown_(id); },
      keepSlate: q => { const id = keepSet('slate', `${q.title} ${yearNow()}`, { t: 'slate', n: q.n }, [territory.all ? `Everything released by ${yearNow()}.` : `On air in ${yearNow()}.`]); if (id) shown_(id); }, keepRegion: k => { const id = keepRegion(k); if (id) shown_(id); }, regionOf(i) { const w = now.wall; if (!w?.ready || now.at.gone.has(i)) return null; const { at, ax } = now, k = w.side(at[ax][2 * i] / (1000 * at.radius[ax]), at[ax][2 * i + 1] / (1000 * at.radius[ax])); return k < 0 ? null : { k, name: w.classes[k].name }; }, keepWrong: k => { const w = now.wall, c = w.classes[k], id = keepSet('wrong side', `${c.name} on the wrong side`, { t: 'wrong', c: c.name }, [scoreLine(w)]); if (id) shown_(id); }, axis: k => namesOf(now)?.[k], pole: (id, far) => { shut(); end = [id[0], +!!id[1]]; outer = far; draw(); }, parallels: () => raw('ties') === 'on', menu: m => bar.openMenu(narrow() ? 'more' : m),
      myth(j) { if (!myths || j == null) return null; const large = f('motif') !== '' || f('lens') ? 0 : myths.regions.length, [r, t] = j < large ? [j, null] : singles[j - large] || []; if (r == null) return null; const q = myths.regions[r], m = t == null ? null : q.myths[t]; return { title: m?.title || q.name, story: !!m, url: m?.url, token: `r:${r}`, open: () => { shut(); [region, tale] = [r, t]; draw(); } }; },
      slate(id) { const s = territory?.slates[id[1]]; return s && { title: s.title, n: s.n, more: territory.slates.length < 3, remove: () => { const left = picked(raw).filter(x => x !== s.n); many_({ b1: left[0], b2: left[1], b3: left[2], ...(left.length || !lent ? {} : { time: null, year: null }) }); } }; }, play: () => { if (!timer) years.querySelector('button')?.click(); },
      entry(kind, id) { const by = byPick(), w = now.wall?.classes ? now.wall : null; if (String(id).startsWith('end')) { const x = layerOf(byNow(), more_); return x && { name: x.ends[+id.slice(3)], end: true, token: `t:${by}:${id.slice(3)}` }; } const n = kind === 'region' ? id[1] : id, k = w || classesOf(byNow(), { p, map, at: now.at, liked: [], slateOf, more: more_ }); if (!k) return null; const c = k.classes[n]; if (w && f('svm') !== 'by') return kind === 'region' && c ? { name: c.name, region: n, wrong: () => act.list(['region', n]), away: w.off.some(x => x[1] === n) } : null; return { name: c?.name || 'other networks', token: `c:${by}:${c ? n : -1}`, wrong: kind === 'region' ? () => act.list(['region', n]) : null, region: kind === 'region' ? n : null, away: kind === 'region' && w?.off.some(x => x[1] === n) }; }, focusFind: () => bar.focus(),
      knot(id) { const G = around?.knot(id); return G && { text: G.text, typical: name(G.middle), open: () => around.press(id), pin: () => tooltip.pin('show', idOf(G.middle)), zoom: () => sky.fit(G.rows) }; } };
    sky.avoid(key);
    stops.push(ctx.menu.provide(labelActions(act))); api.label = ctx.menu.label;
    bar = createBar(head, api); head.replaceChildren(bar.top, bar.chips, board, bar.foot, bar.pop); controls = bar.draw; bar.filterName = api.filterName; bar.picture = api.picture; stops.push(bar.destroy);
    const esc = e => { if (e.key !== 'Escape') return; if (bar.isOpen()) bar.close(true); }; document.addEventListener('keydown', esc); const card = () => bar.close(); addEventListener('slate:card', card); stops.push(() => removeEventListener('slate:card', card), () => document.removeEventListener('keydown', esc));
    stops.push(store.subscribe((st, ch) => {
      // Only the year moved: the picture stays, the dots fade by themselves.
      const rest = JSON.stringify({ ...st.filters, 'wide.year': 0 }); if (ch.length === 1 && ch[0] === 'filters' && rest === filed && f('time') === 'on' && now) { const y = yearNow(); yearBar(y); landNow(y); if (node?.[0] === 'slate') draw(); return sky.year(y); }
      filed = rest; if (ch.some(k => ['sel', 'flat', 'filters', 'layer', 'year'].includes(k))) draw(); }), taste.subscribe(draw));
    stops.push(tooltip.extend(id => cardFor(row(id))), tooltip.extend(id => scoresFor(row(id)), { at: 'top', without: [] }), tooltip.extend(id => wordsFor(row(id)), { at: 'top', without: [] }));
    if (import.meta.env?.DEV) Object.assign(window, { __sky: sky, __menu: (kind, id, x, y) => ctx.menu.at(kind, kind === 'show' ? idOf(id) : id, x, y) });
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
        if (yearNow() >= hi) put('year', territory ? Math.min(...territory.slates.map(s => s.past.find(q => q.n >= LEAST)?.year ?? hi)) : Math.max(lo, 1990)); e.target.textContent = 'Pause'; timer = setInterval(() => (yearNow() >= hi ? pause() : put('year', yearNow() + 1)), 700);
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
    const st = store.get(), layer = layerNow(), at = places[layer], pic0 = picNow(), dim = st.flat ? 2 : 3;
    if (!at || (layer !== 'whole' && !pools[layer])) return null;
    turnUmap(layer); const ok = passes(), keep = i => ok(i) && !at.gone.has(i), lp = pools[layer] || p, alone = layer === 'whole' ? {} : { genre: 0 };
    const nearest = (ids, n, skip = []) => near(lp, ids.map(i => p.shows[i].id), { limit: n, skip, keep: x => keep(p.index.get(x.id)), ...alone }).map(x => p.index.get(x.id));
    const ev = { tag: 'calculated', method: `Closeness between ${layer === 'whole' ? 'the five layer texts, plus shared genres' : 'the texts of this layer'}, compared in full (${lp.dims} numbers per show), never on the picture. ${p.evidence?.method || ''}` };
    // pic: how it is to be read; axb: the picture whose axes hold; ax: the places drawn
    const w = blendNow(), pic = w >= NO_AXES ? 'umap' : pic0; return { st, layer, at, pic, dim, w, arr: `${pic0}:${w}`, axb: pic === 'umap' ? 'none' : pic0 + dim, ax: pulled != null || !w ? (pulled != null ? baseNow() : pic0) + dim : blended(layer, pic0, dim, w), keep, nearest, ev };
  }
  // ---- the axes: words for their ends, from the shows furthest out there (scripts/map/axes.py). UMAP has none. ----
  const namesOf = ({ at, axb }) => (f('axes') === 'off' || !at.axes?.[axb] ? null : at.axes[axb].map(a => ({ ...a, low: a.clear ? a.low.word : null, high: a.clear ? a.high.word : null, shows: a.low && [a.low.shows, a.high.shows] })));
  const spread = {}; function place3(i) {      // how far a show lies from the average show on each axis, in standard deviations
    const { at, axb: ax, dim, layer } = now, k0 = `${layer}/${ax}`; spread[k0] ||= Array.from({ length: dim }, (_, k) => { const x = p.shows.flatMap((_, j) => (at.gone.has(j) ? [] : [at[ax][j * dim + k]])), m = x.reduce((a, b) => a + b, 0) / x.length; return [m, Math.sqrt(x.reduce((a, b) => a + (b - m) ** 2, 0) / x.length)]; });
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
  const furthest = (k, high) => { const { at, axb: ax, dim, keep } = now; return p.shows.map((_, i) => i).filter(keep).sort((i, j) => (at[ax][i * dim + k] - at[ax][j * dim + k]) * (high ? -1 : 1)).slice(0, 25); };
  function poleCard(axes) {
    const a = end && axes?.[end[0]]; if (!a?.low) return null; const [k, high] = end;
    return [h('h2', {}, pole(k, high, high ? a.high : a.low)), h('p', {}, `Named from these shows, far out at this end. The other end is “${high ? a.low : a.high}”. Told only the two words, a second model put ${a.right} of ${a.of} other shows from the outer tenths on the right side. `, tag({ tag: 'judged', by: 'a language model', reason: 'Words proposed from the shows at each end of the axis; the axis itself is calculated.' })), outer ? list(furthest(k, high), true) : list(a.shows[high], true), h('button', { type: 'button', onclick: () => { outer = !outer; draw(); } }, outer ? 'Shows that named it' : 'Shows furthest out this way')];
  }

  // ---- slates: the bubble of a network's shows in a year, and its numbers over time (lib3d/bubble.js, slates.js) ----
  const HUES = ['#00b894', '#6a4ce2', '#ec4647'], picked = (g = f) => [...new Set(['b1', 'b2', 'b3'].map(g).filter(Boolean))];
  let many = null; const bigNets = () => (many ||= [...p.shows.reduce((m, x) => m.set(x.network, (m.get(x.network) || 0) + 1), new Map())].filter(([n, c]) => n && c >= 15 && !n.startsWith('_')).sort((a, b) => b[1] - a[1]));
  function slatePickers() {
    const opts = none => [['', none], ...bigNets().map(([n, c]) => [n, `${networkName(n)} (${c})`])];
    return [['b1', 'Slate', opts('none'), raw('b1')], ...(raw('b1') ? [['b2', 'against', opts('nobody'), raw('b2')]] : []), ...(raw('b2') ? [['b3', 'and', opts('nobody'), raw('b3')]] : [])];
  }
  let territory = null, work = 0;
  function slatesNow() {
    const chosen = picked(); if (!chosen.length) { territory = null; clearTimeout(work); return null; }
    const { layer, at, keep } = now, all = f('bin') === 'all', id = [layer, chosen, f('bin'), ...['of', 'decade', 'genre', 'critics', 'audience', 'only', 'net'].map(f)].join('|'); if (territory?.id === id) return territory;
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
  // On a phone the numbers are folded, so that the bubble keeps its room.
  const opened = new Set(), fold = (n, kids) => (narrow() ? h('details', { open: opened.has(n), ontoggle: e => (e.target.open ? opened.add(n) : opened.delete(n)) }, h('summary', {}, 'Numbers'), h('div', { class: 'stats' }, kids)) : h('div', { class: 'stats' }, kids));
  function landNow(y) {
    const t = territory; if (!t || y == null) return land.replaceChildren(); const pic = now.pic;
    land.replaceChildren(h('div', { class: 'land' }, t.slates.map(s => {
      const q = s.past.find(x => x.year === y) || { n: 0 }, cell = (label, values, text) => h('div', { class: 'stat' }, h('span', { class: 'muted' }, label), spark(values, s.years, y, s.color), h('span', {}, text));
      return h('div', { class: 'slate' }, h('h3', {}, h('button', { type: 'button', style: `${small};border-color:${s.color}`, onclick: () => { shut(); node = ['slate', t.slates.indexOf(s)]; draw(); } }, swatch(s.color), `${s.title}, ${y}: ${q.n}`)), fold(s.n, 
        [cell('shows', s.past.map(x => x.n), String(q.n)), cell('spread', s.past.map(x => x.spread), by2(q.spread)), cell(`moved since ${s.past.find(x => x.first)?.first ?? '–'}`, s.past.map(x => x.since), `${by2(q.since)}; last year ${by2(q.moved)}`),
        t.slates.filter(o => o !== s).map(o => { const m = s.mixed[o.n] || {}; return cell(`mixed with ${o.title}`, s.years.map(x => m[x]?.share), m[y] ? `${pct(m[y].share)}; evenly mixed ${pct(m[y].even)}` : q.n < LEAST ? '–' : '…'); })]), q.n < LEAST ? h('p', { class: 'muted' }, 'Too few shows for a bubble.') : pic === 'umap' ? null : h('p', { class: 'muted' }, drift(s, y))); })),
      h('p', { class: 'muted', style: 'font-size:13px;max-width:none' }, `Bubble: nine in ten of the shows ${t.all ? 'released so far' : 'on air that year'}; the others hang on a hair line. `, pic === 'umap' ? 'On UMAP its size and place mean little. ' : null, 'Numbers: from the full texts, not the picture; 1 is the usual distance between two shows. Moves have the wander of small numbers taken off. ', tag({ tag: 'calculated', method: 'Years from Wikipedia. A show with no known end counts in its first year only. “Mixed with”: of the five nearest shows in both slates together, the share that belongs to the other.' })));
  }

  // ---- groups and what changes between two states of the map (lib3d/pyramid.js) ----
  const units = {}, unit = (layer, ax) => (units[`${layer}/${ax}`] ||= (() => { const at = places[layer], d = +ax.slice(-1), s = 1 / (1000 * at.radius[ax]), out = new Float32Array(3 * p.shows.length); for (let i = 0; i < p.shows.length; i++) for (let k = 0; k < d; k++) out[3 * i + k] = at[ax][i * d + k] * s; return out; })());
  let turned = {};
  function versus() {
    const [kind, what] = f('vs').split(':'), { at, ax, dim, layer, pic, keep } = now; if (!what || (kind === 'l' && what === layer) || (kind === 'p' && what === pic)) return null;
    const l2 = kind === 'l' ? what : layer, ax2 = kind === 'p' ? what + dim : ax; if (!places[l2]) { place(l2).then(() => !dead && draw()); return null; }
    turnUmap(l2); const there = places[l2], a = unit(layer, ax), both = i => !at.gone.has(i) && !there.gone.has(i), all = p.shows.map((_, i) => i).filter(both), rows = all.filter(keep), y = +what;
    let b = a; if (kind !== 'y') { const id = [layer, ax, l2, ax2].join(); if (turned.id !== id) turned = { id, b: align(a, unit(l2, ax2), all, dim) }; b = turned.b; }
    const before = kind === 'y' ? rows.filter(i => born[i] <= y) : rows, after = kind === 'y' ? rows.filter(i => born[i] > y && born[i] < 9999) : rows, made = {}, had = s => { const m = new Map(); p.shows.forEach((_, i) => { if (keep(i)) m.set(at.clusters[s][i], (m.get(at.clusters[s][i]) || 0) + 1); }); return m; };
    const of = s => (made[s] ||= (() => { const m = had(s), l = moves(at.clusters[s], a, b, before, after); return kind === 'y' ? l : l.filter(x => x.n >= .4 * m.get(x.c)); })());      // a group of which few have the other text says nothing
    const title = (l, x) => (kind === 'p' ? { refit: 'main differences', fixed: 'the 24’s differences', umap: 'neighbourhoods' }[x.slice(0, -1)] : layerName(l));
    return { kind, l2, there, b, of, rows, names: kind === 'y' ? [`up to ${y}`, `since ${y + 1}`] : [title(layer, ax), title(l2, ax2)], lost: p.shows.filter((_, i) => keep(i) && there.gone.has(i)).length,
      arrows: zoom => { const s = step(zoom), list = of(s).slice(0, 60), top = Math.max(...list.map(m => m.n), 1); return list.map(m => { const me = String(node) === String([s, m.c]); return { ...m, node: [s, m.c], text: at.clusters.names[s][m.c], wide: 1 + 3 * Math.sqrt(m.n / top), on: me || (node?.[0] === s ? false : undefined) }; }); } };
  }
  function halt() { cancelAnimationFrame(playing); playing = 0; const b = duel.querySelector('button'); if (b) b.textContent = 'Play'; }
  function duelBar(vs) {
    if (!vs) { halt(); if (mixed) sky.mix(mixed = 0); return duel.replaceChildren(); }
    const far = vs.of('small').slice(0, 3).map(m => now.at.clusters.names.small[m.c]), set = t => { sky.mix(mixed = t); bar.value = t * 100; };
    const bar = h('input', { type: 'range', min: 0, max: 100, 'aria-label': `From ${vs.names[0]} to ${vs.names[1]}`, style: 'flex:1;min-width:110px;height:36px', oninput: e => { halt(); sky.mix(mixed = e.target.value / 100); } }); bar.value = mixed * 100;
    const play = h('button', { type: 'button', onclick: () => { if (playing) return halt(); const back = mixed > .5, from = mixed, to = back ? 0 : 1, t0 = performance.now(); play.textContent = 'Stop'; const go = t => { const k = Math.min(1, (t - t0) / 2200), e = k * k * (3 - 2 * k); set(from + (to - from) * e); if (k < 1) playing = requestAnimationFrame(go); else halt(); }; playing = requestAnimationFrame(go); } }, playing ? 'Stop' : 'Play');
    duel.replaceChildren(vs.kind === 'y' ? '' : h('div', { class: 'duel' }, play, h('div', {}, h('div', { class: 'ends' }, h('span', {}, vs.names[0]), h('span', {}, vs.names[1])), bar)),
      h('p', { style: 'margin:4px 0;font-size:13px;max-width:none' }, vs.kind === 'y' ? 'Arrows run from a group’s older shows to its newer ones. ' : 'Arrows show which groups move. ', far.length ? [h('strong', {}, 'Moved most: '), far.join('; '), '. '] : 'No group has four shows on both sides. ', tag({ tag: 'calculated', method: `Of the 40 middle-sized groups. ${vs.kind === 'y' ? '' : `The second map is turned to fit the first, so an arrow is a change of neighbours, not a rotated picture. ${vs.lost ? `${vs.lost} shows have no text for the second map; groups that mostly lack one have no arrow.` : ''}`}` })));
  }
  // ---- groups the reader keeps ----
  // take: how a set was come by, so that it can be computed again. -> rows, or null while the view is not ready for it.
  function take(t) {
    const w = now.wall; if (t.t === 'region' || t.t === 'wrong') { if (!w?.ready) return null; const k = w.classes.findIndex(c => c.name === t.c); return k < 0 ? [] : t.t === 'region' ? w.inside(k) : w.off.filter(x => x[1] === k).map(x => x[0]); }
    if (t.t === 'token') return setOf(t.token) ? [...setOf(t.token).rows] : null; if (t.t === 'liked') return taste.list().map(id => p.index.get(id)).filter(i => i != null); if (t.t === 'shown') return p.shows.flatMap((_, i) => (now.keep(i) ? [i] : []));
    if (t.t === 'slate') { const q = territory?.slates.find(x => x.n === t.n); return q ? q.inside(yearNow()) : null; }
    const nb = now.nb; if (!nb) return null; if (t.t === 'near') return [nb.i, ...nb.members.map(m => m.i)]; if (t.t === 'knot') { const old = new Set(t.shows.map(id => p.index.get(id))); return nb.groups.map(G => G.rows).sort((a, b) => b.filter(i => old.has(i)).length - a.filter(i => old.has(i)).length)[0] || []; } return null;
  }
  const VIEW = ['pic', 'blend', 'by', 'size', 'of', 'net', 'decade', 'genre', 'critics', 'audience', 'only', 'in', 'out', 'my', 'myall', 'svm', 'how', 'b1', 'b2', 'b3', 'bin', 'time', 'year', 'near', 'nb', 'vs', 'sets'], snap = keys => { const st = store.get(); return { layer: st.layer, flat: st.flat, sel: st.sel, filters: Object.fromEntries(keys.map(k => [k, raw(k)]).filter(x => x[1])) }; };
  function keepSet(from, name_, t, more = []) {
    const rows = take(t); if (!rows?.length) return null; const view = snap(VIEW), only = bar.filterName(), set = new Set(rows), twin = mine.all().find(g => g.made?.from === from && mine.rows(g).size === set.size && [...mine.rows(g)].every(i => set.has(i))); if (twin) { news = [twin.id, 'You had kept this one already.']; return twin.id; }
    const g = mine.keep(name_, rows, { from, take: t, view, lines: [...more, `Placed by ${NAMES[layerNow()]}, arranged by ${{ refit: 'main differences', fixed: 'differences among the 24', umap: 'neighbourhoods' }[picNow()]}${blendNow() ? `, ${blendNow()}% of the way to the neighbourhoods` : ''}, ${store.get().flat ? 'flat' : '3D'}.`, only ? `Filter in force: ${only}.` : 'No filter in force.'] });
    news = null; return g.id;
  }
  const scoreLine = w => `Border between ${w.classes.map(c => c.name).join(' and ')}, found by ${w.by}. ${Math.round(100 * w.score[0])} of 100 shows fall on their own side; a guess gets ${Math.round(100 * w.score[1])}.`;
  const keepRegion = k => { const w = now.wall, c = w.classes[k], bare = w.inside(k).filter(i => w.of(i) < 0).length; return keepSet('saved region', `${c.name} side, ${NAMES[layerNow()]}`, { t: 'region', c: c.name }, [scoreLine(w), ...(bare ? [`${bare} of its shows have no such class of their own; they only lie there.`] : [])]); };
  const shown_ = id => { shut(); node = ['mine', id]; draw(); };
  // Computing again opens the view the group was made in, takes the set there, and comes back.
  function again_(g) { if (!g.made?.take || pending) return; const back = snap([...VIEW, 'theme', 'myths', 'motif', 'lens', 'ties', 'links']); pending = { id: g.id, back, until: performance.now() + 20000 }; const v = g.made.view; news = null; go_(v); setTimeout(() => { if (pending?.id === g.id && !dead) settle(true); }, 20500); draw(); }
  const go_ = v => store.set({ layer: v.layer, flat: v.flat, sel: v.sel || [], filters: { ...Object.fromEntries([...VIEW, 'theme', 'myths', 'motif', 'lens', 'ties', 'links'].map(k => [`wide.${k}`, null])), ...Object.fromEntries(Object.entries(v.filters).map(([k, x]) => [`wide.${k}`, x])) } }, { quiet: true });
  function settle(late = false) {
    if (!pending) return false; const { id, back } = pending, g = mine.find(id), v = g?.made.view, same = g && Object.entries(v.filters).every(([k, x]) => k === 'sets' || raw(k) === x), rows = same ? take(g.made.take) : []; if (rows == null && !late) return false; pending = null;
    if (!rows?.length) news = [id, same ? 'It could not be computed again.' : 'It cannot be computed again: something it was made with is gone.']; else { const old = mine.rows(g), next = new Set(rows), plus = rows.filter(i => !old.has(i)).length, minus = [...old].filter(i => !next.has(i)).length; mine.change(id, rows, { ...g.made, at: new Date().toISOString() }); news = [id, plus || minus ? `Computed again: ${old.size} shows before, ${rows.length} now (${plus} new, ${minus} gone).` : 'Computed again: the same shows.']; }
    shut(); node = ['mine', id]; go_(back); draw(); return true;
  }
  function groupCard(id) {
    const g = mine.find(id); if (!g) return null; const q = mine.rows(g), all = byRank.filter(i => q.has(i)), pass = all.filter(now.keep), m = modeOf(id), lostOnes = g.shows.length - q.size, token = `m:${id}`, press = (text, on, run) => h('button', { type: 'button', 'data-k': `mine:${text}`, 'aria-pressed': on == null ? null : String(on), onclick: run }, text);
    const field = h('input', { type: 'text', value: g.name, maxlength: 80, 'aria-label': 'Name of the group', 'data-k': 'mine:name', onchange: e => { mine.rename(id, e.target.value); draw(); } });
    return [h('h2', {}, g.name), h('label', { class: 'pick' }, h('span', {}, 'Name'), field), news?.[0] === id ? h('p', { role: 'status' }, h('strong', {}, news[1])) : null, h('p', {}, h('strong', {}, `${all.length.toLocaleString('en')} shows`), `; ${pass.length.toLocaleString('en')} pass the filters now.`, lostOnes ? ` ${lostOnes} more are no longer on the map.` : ''),
      h('div', { class: 'seg' }, press('Only these', m === 'o', () => setMode(id, m === 'o' ? '' : 'o')), press('Hide these', m === 'h', () => setMode(id, m === 'h' ? '' : 'h')), press('Outline', m === 'l', () => setMode(id, m === 'l' ? '' : 'l')), press('Colour', raw('by') === `x:my_${id}`, () => many_({ by: raw('by') === `x:my_${id}` ? null : `x:my_${id}`, only: null })), press('Border against the rest', null, () => fenceOff(token)), press('Zoom to it', null, () => sky.fit(all.filter(i => !now.at.gone.has(i))))),
      h('p', { class: 'muted' }, `How it was made: ${g.made?.from || 'group'}${g.made?.at ? `, ${g.made.at.slice(0, 10)}` : ''}. `, (g.made?.lines || []).join(' ')), h('p', { class: 'muted' }, 'Its shows were fixed then, so it stays the same in every layer and picture.', !mine.stored() ? ' This page may not store anything: export your notes, or keep the address, to have it again.' : ''),
      h('div', { class: 'seg' }, g.guest ? press('Keep on this device', null, () => { mine.adopt(id); draw(); }) : null, press(`Open ${name(typical(q))} in Space`, null, () => ctx.open('space', idOf(typical(q)))), g.made?.take && !g.guest ? (pending?.id === id ? h('span', {}, 'Computing …') : press('Compute again', null, () => again_(g))) : null, wiping === id ? press('Really delete it', null, () => { wiping = null; shut(); mine.drop(id); draw(); }) : press('Delete', null, () => { wiping = id; draw(); })),
      h('h3', {}, 'Best known'), list(pass.slice(0, 25)), pass.length > 25 ? h('p', { class: 'muted' }, `and ${pass.length - 25} more`) : null];
  }
  const typicals = new WeakMap(), typical = q => { if (!typicals.has(q)) { const D = p.dims, m = new Float64Array(D); for (const i of q) for (let k = 0; k < D; k++) m[k] += p.vectors[i * D + k]; let best = null, top = -1e9; for (const i of q) { let t = 0; for (let k = 0; k < D; k++) t += p.vectors[i * D + k] * m[k]; if (t > top) { top = t; best = i; } } typicals.set(q, best); } return typicals.get(q); };      // nearest to the middle of the full vectors
  const fenceOff = t => { if (!store.get().flat) bent = true; store.set({ flat: true, filters: { 'wide.in': t, 'wide.svm': 'filter', 'wide.theme': null } }); };
  function nodeCard(vs) {
    if (!node) return null; if (node[0] === 'slate') {
      const q = territory?.slates[node[1]], y = yearNow(); if (!q || y == null) return null; const rows = q.inside(y).sort((a, b) => p.shows[b].year - p.shows[a].year || map.rank[a] - map.rank[b]);
      return [h('h2', {}, `${q.title}, ${territory.all ? 'released by' : 'on air in'} ${y}: ${rows.length} shows, newest first`), list(rows.slice(0, 40)), rows.length > 40 ? h('p', { class: 'muted' }, `and ${rows.length - 40} older ones`) : null, h('button', { type: 'button', onclick: () => { node = null; draw(); } }, 'Close')];
    }
    if (node[0] === 'mine') return groupCard(node[1]);
    if (node[0] === 'region') { const w = now.wall, q = w?.classes?.[node[1]]; if (!q) return null; const off = w.off.filter(x => x[1] === node[1]).map(x => x[0]).sort((i, j) => map.rank[i] - map.rank[j]); return [h('h2', {}, `${q.name}: on the wrong side`), h('p', {}, `${off.length} shows of this kind lie on the other side of the border, the best known first.`), list(off.slice(0, 30), true)]; }
    const [s, c] = node, C = now.at.clusters, all = byRank.filter(i => C[s][i] === c && now.keep(i)); if (!all.length || !C.names[s][c]) return null;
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

  // ---- borders between classes on the flat picture, by an SVM (lib3d/svm.js) or a small neural net (lib3d/net.js); trained again when classes or filters change ----
  let trained = {}, learner = 0;
  // The net learns over about a second, a little per frame, and its shapes are drawn as they form.
  function learn(t) { cancelAnimationFrame(learner); const go = () => { if (dead || trained !== t) return; t.net.train(9); sky.again(); if (t.net.done()) { t.right = t.net.right(); t.placed = t.net.placed(); draw(); } else learner = requestAnimationFrame(go); }; learner = requestAnimationFrame(go); }
  function verdict(t, net, failed) {
    if (net && t.right == null) return ['Learning the borders …']; const right = net ? t.right : t.got.right, q = (right - t.got.chance) / (1 - t.got.chance), n = x => Math.round(100 * x);
    return [h('span', { class: 'verdict' }, q > .6 ? 'Clear borders' : q > .3 ? 'Loose borders' : q > .12 ? 'Weak borders' : 'Hardly a border: barely better than a guess'), `: ${n(right)} of 100 shows fall on their own side; a guess gets ${n(t.got.chance)}. `, net ? (right <= t.got.right + .02 ? `The straight method does as well (${n(t.got.right)}). ` : `The straight method gets ${n(t.got.right)}. `) : null, failed ? 'The neural net could not run here, so this is the straight method. ' : null,
      tag({ tag: 'calculated', method: `${net ? 'A neural net with two layers of 24 units' : 'Support vector machines (SVM)'}, trained here on the places on this picture; the number is for shows held back from training, each class counted equally.` })];
  }
  // -> null, or { say, and if there are borders: classes, of, all: every show is drawn, under }
  function fence(liked) {
    const kind = f('svm'), { st, at, ax, keep, layer } = now; if (!kind || !st.flat || pulled != null) return null; const ok = passes(), by = byNow(), all = kind === 'filter', env = { p, map, at, liked, slateOf, more: more_ }, dread_ = ['Show more and less dread', () => many_({ by: 'dread', only: null, svm: 'by' })];      // stop: why nothing can be drawn, and a button that helps
    if (all && !FILTERS.some(k => filtering(k, f))) return { say: ['No borders yet.'], stop: ['Choose a filter: the borders then show where its shows end.', 'Choose a filter', () => bar.openMenu('filters')] }; if (kind === 'liked' && liked.length < 4) return { say: ['No borders yet.'], stop: [`Like ${4 - liked.length} more show${liked.length === 3 ? '' : 's'} to see this (♡ on a show’s card).`, ...dread_] };
    const c = kind === 'liked' ? classesOf('liked', env) : all ? { name: 'filter', classes: [{ name: bar.filterName(), color: '#0f766e' }, { name: 'the rest', color: '#7a7a7a' }], of: i => (ok(i) ? 0 : 1) } : classesOf(by, env); if (!c) return { say: ['No borders yet.'], stop: ['Only 24 shows have this colour, too few for borders.', ...dread_] };
    const rows = [], y = [], xy = [], tiny = []; p.shows.forEach((_, i) => { if (all ? at.gone.has(i) : !keep(i)) return; const q = c.of(i); if (q < 0) return; rows.push(i); y.push(q); tiny.push(at.clusters.tiny[i]); xy.push(at[ax][2 * i] / (1000 * at.radius[ax]), at[ax][2 * i + 1] / (1000 * at.radius[ax])); });
    const id = [layer, ax, now.arr, kind, kind === 'by' ? by : '', ...FILTERS.map(f), kind === 'liked' ? liked.join() : '', raw('how')].join('|'); if (trained.id !== id) { const got = boundaries(xy, y, c.classes.length); trained = { id, got, placed: got?.placed }; }
    const t = trained, tone = f('night') ? night.tone : x => x, colors = c.classes.map(x => x.color); if (!t.got) return { say: ['No borders yet.'], stop: ['Too few shows for borders: at least four are needed in each of two kinds.', ...(FILTERS.some(k => filtering(k, f)) && !all ? ['Clear the filters', () => many_(unfiltered())] : dread_)] };
    let net = raw('how') === 'net'; if (net && !t.net && !t.failed) { try { t.net = neural(xy, y, c.classes.length, tiny); t.placed = null; learn(t); } catch (e) { console.error(e); t.failed = true; t.placed = t.got.placed; } } if (t.failed) net = false;
    const wrong = t.placed ? rows.filter((_, k) => t.placed[k] !== y[k]) : [];
    // The name of a class stands at the show nearest to the middle of those on their own side.
    const seats = t.placed ? c.classes.map((q, k) => { const own = rows.flatMap((_, n) => (y[n] === k && t.placed[n] === k ? [n] : [])); if (own.length < 4) return null; const mx = own.reduce((a, n) => a + xy[2 * n], 0) / own.length, my = own.reduce((a, n) => a + xy[2 * n + 1], 0) / own.length, best = own.reduce((a, n) => (Math.hypot(xy[2 * n] - mx, xy[2 * n + 1] - my) < Math.hypot(xy[2 * a] - mx, xy[2 * a + 1] - my) ? n : a)); return { text: q.name, color: q.color, node: ['region', k], at: [xy[2 * best], xy[2 * best + 1]] }; }).filter(Boolean) : [];
    const self = all && raw('in').startsWith('m:') && mine.find(raw('in').slice(2)), own_ = self?.made?.from === 'saved region' && self.made.view?.layer === layer && (self.made.view.filters.pic || '') === raw('pic') && (self.made.view.filters.blend || '') === raw('blend');      // a region tested on the picture it comes from
    const frame = {}, drawn = net ? hulls(t.net, colors, tone) : regions(t.got.score, colors, tone), marks = (g, w) => { const o = w.project(0, 0), e = w.project(1, 1); Object.assign(frame, { o, sx: e[0] - o[0], sy: e[1] - o[1] }); drawn(g, w); if (wrong.length < 500 || w.zoom > 1.8) { g.strokeStyle = tone('#191919'); g.lineWidth = 1; g.globalAlpha = .5; for (const i of wrong) if (w.visible(i)) { g.beginPath(); g.arc(w.X[i], w.Y[i], 4.6 * Math.min(2.2, w.zoom ** .45), 0, 7); g.stroke(); } g.globalAlpha = 1; } return seats.map(q => { const [x, y_] = w.project(...q.at); return { text: q.text, x, y: y_, color: q.color, px: 17, node: q.node }; }); };
    return { ...c, all, settle: net, under: marks, say: [...(own_ ? ['This region was cut out on this very picture, so the border only finds itself again: it proves nothing. '] : []), ...(own_ && t.placed ? [] : verdict(t, net, t.failed))], wrong: wrong.length, off: wrong.map(i => [i, c.of(i)]), ready: !!t.placed, by: net ? 'a small neural net' : 'a straight method (SVM)', score: t.placed ? [net ? t.right : t.got.right, t.got.chance] : null,
      // The region at a place of the picture, and at a point of the canvas (-1: outside).
      side(x, y_) { const M = Math.round(Math.sqrt(t.got.score.find(Boolean).length)); if (net) { const o = t.net.run(x, y_); return o.reduce((b, v, n) => (v > o[b] ? n : b), 0); } const u = Math.max(0, Math.min(M - 1, Math.round((x / SIDE + 1) / 2 * (M - 1)))), v = Math.max(0, Math.min(M - 1, Math.round((1 - y_ / SIDE) / 2 * (M - 1)))); let b = -1; t.got.score.forEach((q, n) => { if (q && (b < 0 || q[v * M + u] > t.got.score[b][v * M + u])) b = n; }); return b; },
      at(px, py) { if (!frame.sx || !t.placed) return -1; const x = (px - frame.o[0]) / frame.sx, y_ = (py - frame.o[1]) / frame.sy; return (net ? t.net.crowd(x, y_) > .01 : Math.hypot(x, y_) < SIDE) ? this.side(x, y_) : -1; },
      // Every show drawn, by the region it lies in, also those that have no class of their own.
      inside(k) { const had = new Map(rows.map((i, n) => [i, t.placed[n]])), side = i => this.side(at[ax][2 * i] / (1000 * at.radius[ax]), at[ax][2 * i + 1] / (1000 * at.radius[ax])); return p.shows.flatMap((_, i) => (!at.gone.has(i) && (all || keep(i)) && (had.get(i) ?? side(i)) === k ? [i] : [])); } };
  }

  // The words that place a show on the layer, at the very top of its card.
  const wordsFor = i => (i == null || !now || now.at.gone.has(i) || !textOf(i) ? null : [h('span', { class: 'label' }, now.layer === 'whole' ? 'How it starts and its theme (all five texts place it here)' : `Placed by ${NAMES[now.layer]}`), textOf(i), ' ', tag(JUDGED)]);
  const scoresFor = i => { const l = i == null ? [] : SCORES.flatMap(([k, t]) => (more_[k] ? [[t, more_[k].values[i], more_[k], Object.entries(more_[k].parts || {}).filter(q => q[1][i] != null).map(q => [q[0], q[1][i]])]] : [])); return l.length ? twoScores(l) : null; };
  const regionAt = (x, y) => { const w = now?.wall, q = stage.querySelector('canvas').getBoundingClientRect(); return w?.ready ? w.at(x - q.left, y - q.top) : -1; };
  function cardFor(i) {
    if (i == null || !now) return null;
    const lost = now.at.gone.has(i);
    const nearby = lost ? [] : now.nearest([i], 8);
    return card(ctx, { i, because: nearby.length && textOf(nearby[0]) ? h('details', {}, h('summary', {}, 'Read why they are near'), h('ul', {}, nearby.map(j => h('li', {}, h('strong', {}, name(j)), why(j))))) : null, centre: lost ? null : () => sky.centre(i, true), sits: lost ? null : signature(i), slug: p.shows[i].slug, extra, tone: map.tone, btn, evidence: now.ev, near: nearby, kin: map.edges.filter(e => e[0] === i || e[1] === i), region: extra.regions[extra.region[i]], motifs: extra.motif[i].map(k => extra.motifs[k]) });
  }

  const scaleBar = x => { const r = ramp(x); return h('span', {}, `${x.ends[0]} (${r.at(.05)})`, h('span', { 'aria-hidden': 'true', style: `display:inline-block;width:110px;height:9px;border-radius:5px;margin:0 7px;background:linear-gradient(90deg,${r.color(0)},${r.color(1)})` }), `${x.ends[1]} (${r.at(.95)}); half lie above ${r.at(.5)}`); };

  const sizeKey = (x, z, k) => { const dot = (r, hollow) => h('span', { class: `size-dot${hollow ? ' hollow' : ''}`, 'aria-hidden': 'true', style: `width:${2 * r}px;height:${2 * r}px` }), end = { least: ' or less', most: ' or more', '': '' };
    return h('div', { class: 'items size-key' }, h('strong', {}, `Size: ${x.name}`), z.samples.map(q => h('span', {}, dot(q.radius * k), `${brief(q.value)}${end[q.end]}`)), z.none ? h('span', {}, dot(2, true), `not known: ${z.none.toLocaleString('en')} shows`) : null, full ? h('p', {}, `The area of a dot follows the number. ${x.note} `, tag(x.evidence)) : null); };

  function draw() {
    axisColours(); if (raw('sets') !== readFrom) { readFrom = raw('sets'); lostSets = mine.read(readFrom) || lostSets; } groupColours(); if (mend()) return; if (sky.idle() !== idleNow()) sky.idle(idleNow());
    now = look();
    if (!now) { controls(); const l = layerNow(); return place(l).then(() => { if (!dead && layerNow() === l) draw(); }); }      // drawn when the layer's file is here
    const { st, layer, at, pic, dim, ax, keep, nearest, ev } = now, theme = f('svm') ? '' : f('theme'), dark = !!f('night'), by = byNow(), own_ = layerOf(by, more_), sized = own_?.kind === 'scale', sorted = EXTRA.some(x => x[0] === by) || (!!own_ && !sized), felt = !!by && !sorted && !sized, y = yearNow(); yearBar(y);
    const sel = st.sel.map(row).filter(i => i != null), cur = sel.at(-1), lost = cur != null && at.gone.has(cur), liked = taste.list().map(id => p.index.get(id)).filter(i => i != null);
    if (cur == null || lost) sky.release();
    const wall = now.wall = fence(liked);
    const nbs = cur == null || lost ? [] : nearest([cur], 12), recs = liked.length ? nearest(liked, 20, taste.seen.list()) : [], kin = cur == null || lost ? [] : map.edges.filter(e => (e[0] === cur || e[1] === cur) && !at.gone.has(e[0]) && !at.gone.has(e[1]));
    let total = 0; for (let i = 0; i < p.shows.length; i++) if (keep(i)) total++; now.total = total; const shown = Uint8Array.from(p.shows, (_, i) => ((wall?.all ? !at.gone.has(i) : keep(i)) ? 1 : 0)), pass = shown.slice();
    for (const i of [...sel, ...kin.flatMap(e => e.slice(0, 2))]) if (!at.gone.has(i)) shown[i] = 1;
    const my = wantMyths(), motif = my && f('motif') !== '' ? my.families[+f('motif')] : null, lit = motif ? motif.near.filter(i => shown[i]) : my && region != null ? my.regions[region].near.filter(i => shown[i]) : [];
    const middleOf = nearby => { const q = middle(nearby); return [q[0], q[1], q[2] || 0]; }, middle = nearby => { const n = nearby.slice(0, 20).filter(i => !at.gone.has(i)); return Array.from({ length: dim }, (_, k) => n.reduce((a, i) => a + at[ax][i * dim + k], 0) / (1000 * at.radius[ax] * (n.length || 1))); };

    let base;
    const sort = wall?.classes ? wall : sorted ? classesOf(by, { p, map, at, liked, slateOf, more: more_ }) : null;
    if (sized && !(wall?.classes && f('svm') !== 'by')) { const r = ramp(own_), all = p.shows.map((_, i) => i); base = [{ color: '#b4b4b4', size: 1.5, alpha: .4, points: all.filter(i => r.t[i] == null) }, { colors: i => r.color(r.t[i]), size: own_.have < 600 ? 4.2 : 2.6, alpha: .9, points: all.filter(i => r.t[i] != null) }]; }
    else if (felt && !wall?.classes) base = dots(ctx, p, map, by);
    else if (sort) {
      const sets = [-1, ...sort.classes.keys()].map(c => [c, []]), of = new Map(sets); p.shows.forEach((_, i) => of.get(sort.of(i))?.push(i));
      base = sets.flatMap(([c, all]) => { const rest = c < 0 || (wall?.all && c === 1), color = rest ? POOL : sort.classes[c].color, a = rest ? .35 : .8; return [{ color, size: rest ? 1.7 : own_?.have < 600 ? 3.4 : 2.3, alpha: a, points: all.filter(i => map.tier[i]) }, { color, size: rest ? 4 : 5.5, alpha: rest ? .45 : 1, points: all.filter(i => !map.tier[i]) }]; });
    }
    else {
      const of = (t, r) => p.shows.flatMap((x, i) => (map.tier[i] === t && (!r || slateOf(x) === r) ? [i] : []));
      base = [{ color: POOL, size: 1.7, alpha: .5, points: of(2) }, ...slates.map(r => ({ color: r.color, size: 3, alpha: .75, points: of(1, r) })), ...slates.map(r => ({ color: r.color, size: 5.5, alpha: 1, points: of(0, r) }))];
    }
    const more = total < 350 ? 1.6 : total < 1000 ? 1.25 : 1;      // fewer shows, larger and stronger dots
    if (more > 1) base = base.map(q => (q.size < 3 ? { ...q, size: q.size * more, alpha: Math.min(1, q.alpha * more) } : q));
    if (f('rest') === 'on' && total < p.shows.length && !wall?.all) {      // what the filters leave out, still there but faint
      const rest = p.shows.flatMap((_, i) => (pass[i] || at.gone.has(i) ? [] : [i])); base = [{ color: POOL, size: 1.4, alpha: .12, points: rest }, ...base.map(q => ({ ...q, points: q.points.filter(i => pass[i]) }))]; for (const i of rest) shown[i] = 1;
    }
    const big = more_[raw('size')] ? sizes(more_[raw('size')]) : null, squeeze = big ? crowding(stage.clientWidth * stage.clientHeight, total) : 1, grown = l => (big ? bySize(l, big, squeeze) : l);      // a number as the size of the dots; what the filters leave out keeps its own
    if (big) { const faint = base.filter(q => q.alpha === .12), rest = base.filter(q => q.alpha !== .12); base = [...faint, ...grown(rest)]; }
    const paths = y == null || pulled != null || picked().length ? [] : cur != null && p.shows[cur].network ? [trail(p.shows.flatMap((x, i) => (x.network === p.shows[cur].network ? [i] : [])), at, ax, dim, slateOf(p.shows[cur])?.color || LINE)]
      : slates.map(r => trail(p.shows.flatMap((x, i) => (map.tier[i] < 2 && slateOf(x) === r ? [i] : [])), at, ax, dim, r.color));

    const meets = ['engine', 'character_question', 'theme', 'story'].includes(layer) ? layer : motif || f('lens') || f('ties') || region != null ? 'story' : null;      // the layers on which single myths sit among shows; elsewhere they show when asked for, placed by what drives them
    const lens = my && lensOf(my), twin = my && tale != null ? my.links.filter(l => [l.a, l.b].includes(my.regions[region].myths[tale].id)).flatMap(l => [l.a, l.b]) : [];
    const allTies = f('ties') === 'on', paired = new Set(my && allTies ? my.links.flatMap(l => [l.a, l.b]) : []);
    singles = my && meets && (allTies || motif || lens || region != null) ? my.regions.flatMap((r, k) => r.myths.flatMap((m, j) => (m.near[meets] && (twin.includes(m.id) || (motif ? m.motifs[f('motif')] : lens ? lens.of(m) : region != null ? region === k : paired.has(m.id))) ? [[k, j]] : []))) : [];
    const large_ = new Set(my ? my.regions.map((r, j) => [r.myths.length, j]).sort((a, b) => b[0] - a[0]).slice(0, narrow() ? 4 : 6).map(x => x[1]) : []);      // twelve names would lie on each other: the largest regions have theirs, the others when tapped
    const spots = {}; for (const [k, j] of singles) spots[my.regions[k].myths[j].id] = middleOf(my.regions[k].myths[j].near[meets]); const chosen = tale != null ? my.regions[region].myths[tale].id : null;
    const ties = my && (allTies || motif || region != null) ? my.links.filter(l => spots[l.a] && spots[l.b]).map(l => { const on = l.a === chosen || l.b === chosen; return { a: spots[l.a], b: spots[l.b], color: MYTH, width: on ? 2.4 : l.stated ? 1.1 : .9, dash: l.stated ? null : [3, 5], alpha: on ? .95 : (l.stated ? .4 : .22) * (chosen ? .5 : 1) }; }) : [];
    const first = [...sel, ...kin.flatMap(e => e.slice(0, 2)), ...nbs, ...lit.slice(0, 12), ...liked, ...recs], had = new Set();      // whose name comes first; then by how well known
    const order = [...first, ...(my && region == null ? byRank.slice(24) : byRank)].filter(i => (pass[i] || first.includes(i)) && shown[i] && !had.has(i) && had.add(i));
    if (big) order.splice(0, order.length, ...order.filter(i => first.includes(i)), ...order.filter(i => !first.includes(i)).sort((a, b) => (big.t[b] ?? -1) - (big.t[a] ?? -1) || map.rank[a] - map.rank[b]));      // the larger dots are named first
    const short = innerWidth < 760 ? 26 : 60, cut = t => (t.length > short ? `${t.slice(0, short).replace(/ \S*$/, '')} …` : t);
    const rows = p.shows.flatMap((_, i) => (pass[i] ? [i] : [])); if (theme === 'density') base = base.map(q => ({ ...q, alpha: q.alpha * .6 }));
    const nb = now.nb = cur != null && !lost && raw('nb') !== 'off' && !picked().length && !comparing() ? (around ||= makeAround()).around(layer, cur, sel.length > 1 && !at.gone.has(sel[0]) ? sel[0] : null) : null; if (nb) for (const m of [...nb.members, ...(nb.second?.members || [])]) shown[m.i] = 1;
    // The other dots grow quieter the further they truly are from the pinned show. The renderer has one strength per set of dots, so each set is cut into steps.
    const rankFade = cur != null && !lost && !picked().length && !comparing() && !wall?.classes ? (around ||= makeAround()).fade(layer, cur) : null;
    if (rankFade) base = base.flatMap(q => { const steps = new Map(); for (const i of q.points) { const k = Math.round(rankFade[i] * 12); if (!steps.has(k)) steps.set(k, []); steps.get(k).push(i); } return [...steps].sort((a, b) => a[0] - b[0]).map(([k, points]) => ({ ...q, points, alpha: q.alpha * k / 12, size: q.fixed ? q.size : q.size * (.72 + .4 * k / 12) })); });
    fading = !!rankFade; const net = wantLinks(layer), tints = sort ? (a, b) => { const c = sort.of(a); return c >= 0 && c === sort.of(b) ? sort.classes[c].color : '#64748b'; } : null;      // a link inside one class has its colour
    const own = []; if (net && sel.length) net.strength.forEach((t, k) => { const a = net.pairs[2 * k], b = net.pairs[2 * k + 1]; if ((sel.includes(a) || sel.includes(b)) && shown[a] && shown[b]) own.push({ from: a, to: b, color: '#0f766e', width: 1.2 + 2 * t, alpha: .45 + .5 * t }); });
    const land_ = pulled != null ? null : slatesNow(); landNow(y); if (land_) { const grey = p.shows.map((_, i) => i); base = [{ color: POOL, size: 1.5, alpha: .2, points: grey }]; const S = new Set(land_.slates.flatMap(s => s.rows)), top = i => (!map.tier[i] ? 0 : liked.includes(i) ? 1 : 2); order.splice(0, order.length, ...first.filter(i => order.includes(i)), ...order.filter(i => S.has(i) && !first.includes(i)).sort((a, b) => top(a) - top(b) || map.rank[a] - map.rank[b])); }
    if (nb) { const inside = new Set(nb.members.map(m => m.i)); order.splice(0, order.length, ...order.filter(i => !inside.has(i) || sel.includes(i))); circle.replaceChildren(h('strong', {}, 'Lines run to its true neighbours.'), ' What only looks near is not joined. The knots are slices, not islands.'); } circle.hidden = !nb;
    const vs = versus(), axes = vs && vs.kind !== 'y' ? null : namesOf(now), far = theme === 'islands', toned = dark ? night.tone : c => c; duelBar(vs); if (!axes?.[end?.[0]]?.low) end = null;
    const was = drawnFor, view = drawnFor = { layer, arr: now.arr, flat: st.flat, vs: !!vs, only: FILTERS.map(f).join('|') }, moved = was && !vs && !was.vs && (was.layer !== layer || (was.arr !== now.arr && !landed && pulled == null) || was.flat !== st.flat);
    sky.draw({ axes, other: pulled != null ? lean(layer, baseNow(), dim) : vs && vs.kind !== 'y' ? vs.b : null, axesFade: t => Math.max(0, 1 - (pulled != null ? 100 * t : now.w) / NO_AXES), arrows: vs?.arrows, bundled: net && cur == null ? bundled : null, fade: far || vs ? z => Math.min(1, Math.max(far ? .3 : .45, .3 + .35 * Math.log2(Math.max(1, z)))) : null, quick: theme !== 'density', settle: wall?.settle,
      flat: st.flat, pos: at[ax], radius: at.radius[ax], shown, years: born, paths, gain: gainNow(), links: net && { ...net, quiet: cur != null, color: (a, b) => (tints ? tints(a, b) : '#64748b') }, theme: dark ? night : null, live: !!land_, over: nb ? [around.over] : null, under: [modes().some(m => m[0] === 'l') ? outlines(modes().filter(m => m[0] === 'l').map(m => mine.find(m[1])).filter(Boolean).map(g => ({ id: g.id, name: g.name, color: g.color, rows: mine.rows(g) })), toned) : null, nb ? around.under : null, wall?.under, land_ ? bubbles(land_.slates, { circles: pic !== 'umap', tone: toned, last: span()[1] }) : null, theme === 'density' ? density(rows) : far ? groups(rows, at.clusters, tinting(by, sort), toned, !vs) : null, net && cur == null ? bundles(net, at.clusters, pass, toned('#64748b')) : null].filter(Boolean),
      groups: [...base, ...grown(nb ? [...nb.groups.map(q => ({ color: q.color, size: 4.4, alpha: 1, points: q.rows })), { color: '#555555', size: 4, alpha: 1, points: nb.loose }] : []), ...grown([{ color: MYTH, size: 3.6, alpha: .85, points: lit }]), ...grown([{ color: NEXT, size: 4, alpha: 1, points: recs }]), ...grown([{ color: LIKE, size: 5.5, alpha: 1, points: liked }])],
      lines: [...(pulled != null ? [] : ties), ...(nb ? nb.members.map((m, n) => ({ from: cur, to: m.i, color: nb.of.get(m.i)?.color || '#555555', width: n < 8 ? 1.4 : .8, alpha: .75 - .55 * n / nb.members.length })) : []), ...own, ...kin.map(([c, q, how, conf]) => ({ from: c, to: q, color: LINE, width: how === 0 ? 1.8 : 1, dash: how === 0 ? null : [4, 4], alpha: how === 0 ? .9 : conf >= 2 ? .6 : .3 }))],
      marks: lost ? [] : [...(big ? liked.filter(i => shown[i]).map(i => ({ i, ring: (big.radius(i) ?? 2) * squeeze + 3, width: 1.4, color: LIKE })) : []), ...(nb?.second ? nb.second.members.map(m => ({ i: m.i, ring: nb.at.has(m.i) ? 8 : 6, width: nb.at.has(m.i) ? 2.2 : 1, color: nb.at.has(m.i) ? '#191919' : '#64748b' })) : []), ...(nb ? [] : nbs).map(i => ({ i, ring: 6, width: 1, color: '#555' })), ...sel.filter(i => !at.gone.has(i)).map(i => ({ i, ring: big ? 12 : 9 }))],
      shapes: my && pulled == null ? [...(motif || lens ? [] : my.regions).map((r, j) => ({ xyz: middle(r.near), color: MYTH, r: region == null || j === region ? 8 : 4, on: j === region, fill: j === region ? MYTH : '#fff', text: j === region || (region == null && large_.has(j)) ? cut(r.name) : '' })),
        ...singles.map(([r, j]) => { const m = my.regions[r].myths[j], c = lens?.of(m) || MYTH, main = motif && m.motifs[f('motif')] === 2, me = m.id === chosen; return { xyz: spots[m.id], color: c, r: me ? 6 : main ? 4.5 : lens ? 4 : 3, fill: lens || main || me ? c : '#fff', on: me, text: me || (chosen && twin.includes(m.id)) ? cut(m.title) : '' }; })] : [],
labels: { order, name, quiet: !!nb, now: land_ ? (i, y) => first.includes(i) || land_.slates.some(s => s.n === p.shows[i].network && s.weight(i, Math.min(y, span()[1])) > .5) : null, bold: new Set(sel.filter(i => !at.gone.has(i))), off: () => 0 } }, moved ? { keep: cur != null && !lost ? cur : null, rows } : null);
    if (pulled != null) sky.mix(pulled / 100);
    if (was && !moved && was.only !== view.only && total) sky.frame(wall?.all ? p.shows.flatMap((_, i) => (keep(i) ? [i] : [])) : rows);
    if (nb && !moved && nearFor !== cur) setTimeout(() => !dead && nearFor === cur && sky.frame(nb.members.map(m => m.i)), 900); if (nb || cur == null) nearFor = cur;

    sky.year(y); filed = JSON.stringify({ ...st.filters, 'wide.year': 0 });
    // ---- the key on the map: what the colours are, the verdict on borders, and, opened, everything else ----
    const entries = land_ ? land_.slates.map(q => [swatch(q.color), q.title]) : lens ? lens.legend : wall?.classes ? wall.classes.map(c => [swatch(c.color), c.name]) : sized ? [scaleBar(own_)] : felt ? feelingLegend(by) : sort ? sort.classes.map(c => [swatch(c.color), c.name]) : [...slates.map(r => [swatch(r.color), r.name]), [swatch(POOL), 'other networks']];
    const heading = land_ ? 'Slates' : lens ? lens.l.name : wall?.classes ? null : !by ? 'Network' : by === 'cluster' ? 'Group' : (own_?.name || { where: 'Kind of network', genre: 'Genre', lead: 'Lead feeling' }[by] || by).replace(/^./, c => c.toUpperCase()), notes = [
      own_ && !land_ ? [`${own_.have.toLocaleString('en')} shows have this: ${own_.note} `, tag(own_.evidence)] : null, !by && !land_ && !wall ? 'Large dots: the 24 shows described in detail.' : null, modes().some(m => m[0] === 'l') ? 'Outlines: where five in six of a group’s shows crowd together.' : null, wall?.wrong ? `Ringed: shows on the wrong side of a border (${wall.wrong}${wall.wrong < 500 ? '' : '; zoom in to see the rings'}).` : null, theme === 'density' ? 'Darker blue: more shows. Lines: equal crowding.' : far ? 'Areas: groups found in the full texts, sized by their shows. Tap a name; zoom in to split them.' : null,
      liked.length ? [swatch(LIKE), 'liked; pale: the 20 nearest you have not marked'] : null, cur != null && !nb ? 'Circles: nearest to the pinned show.' : null, nb ? ['Neighbours: near in the full texts of this layer. Filters and years do not hide them.', nb.second ? ' Rings: neighbours of the other pinned show; dark rings: of both.' : ''] : null, kin.length ? 'Lines from it: parent or child on Wikipedia; dashed: a guess.' : null, land_ ? 'Grey: all other shows out by then. Tap a slate’s name for its shows.' : y != null ? `Faint: not out yet. Path: the middle of the ${cur != null ? `${networkName(p.shows[cur].network)} shows` : 'two slates'} on air, year by year.` : null,
      net ? 'Links: each show’s four nearest; from afar, one line for all links between two groups.' : null, vs ? ['Arrows: ', swatch(HELD[1]), 'held together ', swatch(HELD[0]), 'as most ', swatch(HELD[-1]), 'scattered'] : null, ties.length ? 'Lines between stories: a page compares them; dashed: our guess.' : null,
      my ? (motif ? 'Filled diamonds: stories built on this motif; hollow: it is in them. Purple dots: the shows nearest in words.' : lens ? 'Diamonds: single stories.' : singles.length ? 'Large diamonds: regions of myth; small: single stories.' : 'Diamonds: regions of myth. Tap one, or pick a motif, for its stories.') : null, vs && vs.kind !== 'y' && raw('axes') !== 'off' ? 'No axes while two maps are compared: each has its own.' : null, axes ? axisLine(axes, st.flat) : null].filter(Boolean);
    const few_ = narrow() ? 3 : 6; key.classList.toggle('all', full); redraw(key, wall ? h('p', {}, wall.say, wall.ready ? h('button', { type: 'button', class: 'as-link', 'data-k': 'keepall', onclick: () => { const ids = wall.classes.map((_, k) => keepRegion(k)).filter(Boolean); draw(); if (ids.length) bar.openMenu('filters'); } }, 'Keep as groups') : null) : null, lens ? h('p', {}, h('strong', {}, 'Objection: '), lens.l.objection) : null, h('div', { class: 'items' }, heading ? h('strong', {}, heading) : null, entries.slice(0, full ? 99 : few_).map((x, k) => (land_ || lens || felt || sized ? h('span', {}, x) : ctx.menu.label(h('span', { tabindex: '0' }, x), 'legend', k))), sized ? own_.ends.map((t, k) => ctx.menu.label(h('span', { tabindex: '0', class: 'muted' }, t), 'legend', `end${k}`)) : null, h('button', { type: 'button', class: 'as-link', 'data-k': 'key', 'aria-expanded': String(full), onclick: () => { full = !full; draw(); } }, full ? 'less' : entries.length > few_ ? `all ${entries.length}` : 'more')), big && !land_ ? sizeKey(more_[raw('size')], big, squeeze) : null, full ? notes.map(x => h('p', {}, x)) : null);
    const [what, near_] = LAYERS[layer]; redraw(tells, 'Placed by ', h('strong', {}, NAMES[layer]), h('span', { class: 'told' }, `: ${what}`), ' ', h('span', { class: 'muted' }, 'Close together: '), near_, ' ', h('button', { type: 'button', class: 'ask', 'data-k': 'ask', 'aria-expanded': String(asking), 'aria-label': 'How is this map made?', onclick: () => { asking = !asking; draw(); } }, '?'), asking ? h('span', { style: 'display:block;margin-top:5px' }, bar.picture()) : null);
    head.classList.toggle('night', dark);
    const halt_ = !total ? [[h('strong', {}, 'No shows match '), `${bar.filterName()}.`], 'Clear the filters', () => many_(unfiltered())] : wall?.stop; empty.hidden = !halt_; if (halt_) empty.replaceChildren(h('p', {}, halt_[0]), h('button', { type: 'button', onclick: halt_[2] }, halt_[1]));
    // What was tapped on the map, or picked in a menu, opens in the side panel. The first heading becomes the panel's title.
    const got = nodeCard(vs) || poleCard(axes) || (my && (region != null || atlas || (motif && !hush)) ? mythCard(my) : null), what_ = !got ? null : node ? [node[0] === 'slate' ? 'slate' : node[0] === 'region' ? 'region' : node[0] === 'mine' ? 'mine' : 'group', String(node)] : end ? ['axis', String(end)] : ['myth', [region, tale, atlas, f('motif')].join()];
    if (got) {
      const list_ = [got].flat(Infinity).filter(Boolean), head_ = list_.shift(), proof = head_.querySelector?.('.ev-wrap'); proof?.remove(); const title = head_.textContent.trim(); card_ = [proof ? h('p', {}, proof) : null, ...list_].filter(Boolean); const id = what_.join('/') + title;
      if (cardId !== id) { cardId = id; closeCard = tooltip.open({ kind: what_[0], id: node?.[0] === 'mine' ? node[1] : node || end || region, title, draw: () => card_, onclose: () => { if (cardId !== id) return; cardId = null; shut(); hush = true; if (!dead) draw(); } }); }
    } else if (cardId) { cardId = null; closeCard?.(); }
    if (pulled == null) controls();      // the slider in the hand must stay where it is
    below.replaceChildren(...[
      
      lost ? h('p', { class: 'muted' }, `${name(cur)} has no text for this layer.`) : null,
      nbs.length ? [h('h2', {}, `Nearest to ${name(cur)}${layer === 'whole' ? '' : ` by ${layerName(layer)}`} `, tag(ev)), textOf(cur) ? h('p', {}, h('strong', {}, `${name(cur)}: `), textOf(cur), ' ', tag(JUDGED)) : null, list(nbs, true)] : null,
      liked.length ? [h('h2', {}, 'Nearest to what you like, not yet marked ', tag(ev)), list(recs)] : h('p', { class: 'muted' }, cur == null ? 'Tap a dot, or find a show by name. ♡ marks a show you like: the nearest ones you have not marked are then listed here.' : '♡ marks a show you like.'),
    ].flat(Infinity).filter(Boolean));
    tooltip.refresh(); if (pending) setTimeout(() => !dead && settle(), 0);
  }
  return () => { dead = true; pause(); halt(); cancelAnimationFrame(learner); clearTimeout(work); around?.stop(); stops.forEach(s => s()); sky?.destroy(); tooltip.hide(); };
}
