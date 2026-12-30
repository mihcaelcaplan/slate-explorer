// Meaning, wide: every show with layer texts, on the same axes as the 24 or on axes of its own.
// Closeness (lists, rings) always comes from the full vectors through taste-maths, never from the picture.
import { h, picker, tag } from '../../core/dom.js';
import { json } from '../../core/data.js';
import { networkName } from '../../core/lines.js';
import { near, unpack } from '../../core/taste-maths.js';
import { createStars } from '../../lib3d/stars.js';
import { legend, pct, rosters, SPACES, swatch } from '../../lib3d/map.js';

const LIKE = '#b3204d', POOL = '#7a7a7a', LINE = '#191919', MYTH = '#7a48bd';
const plain = t => t.toLowerCase().normalize('NFD').replace(/[^a-z0-9 ]/g, '');

export function mount(el, ctx) {
  const { store, tooltip, pool, taste, data } = ctx;
  const head = h('div'), stage = h('div'), key = h('div'), below = h('div'); el.append(head, stage, key, below);
  head.append(h('p', { class: 'muted' }, 'Loading the shows…'));
  let sky = null, p = null, map = null, dead = false, word = '', scene = null, controls = null, keys = null, myths = null, asked = false, region = null, tale = null;
  const stops = [];

  Promise.all([pool.load(), json('map.json'), place('whole')]).then(([a, b]) => { if (dead) return; if (!b) throw new Error('No wide map yet (public/data/map.json).'); p = a; map = b; start(); }).catch(e => head.replaceChildren(h('p', { class: 'error' }, e.message)));

  const places = {}, pools = {};      // positions by layer, and for one layer alone the vectors its lists are made from
  async function place(l) {
    const [at, bin] = await Promise.all([json(`map-${l}.json`), l === 'whole' ? null : fetch(`${import.meta.env.BASE_URL}data/map-${l}.bin`).then(r => r.arrayBuffer())]);
    if (!at) throw new Error(`No map for ${l} yet.`);
    if (bin) { const dims = bin.byteLength / p.shows.length; pools[l] = { shows: p.shows, index: p.index, dims, vectors: unpack(bin, dims) }; }
    places[l] = { ...at, gone: new Set(at.without) };
  }
  const layerNow = () => (map.layers.includes(store.get().layer) ? store.get().layer : 'whole');
  const name = i => p.shows[i].title, key_ = i => p.shows[i].slug || p.shows[i].id, row = id => p.index.get(p.short.get(id) ?? id);
  const f = () => store.get().filters, put = (k, v) => store.set({ filters: { [`wide.${k}`]: v || null } });
  const keepFn = () => { const net = f()['wide.net'], dec = +f()['wide.decade'] || 0, fam = map.families.indexOf(f()['wide.genre']); return i => { const x = p.shows[i]; return (!net || x.network === net) && (!dec || Math.floor(x.year / 10) * 10 === dec) && (fam < 0 || (map.family[i] >> fam) & 1); }; };
  const showBtn = i => tooltip.bind(h('button', { type: 'button', style: 'padding:3px 8px;margin:2px 4px 2px 0' }, name(i)), 'show', key_(i));
  const heart = i => h('button', { type: 'button', 'aria-pressed': String(taste.has(p.shows[i].id)), 'aria-label': `Like ${name(i)}`, style: 'padding:3px 8px;margin:2px 4px 2px 0', onclick: () => taste.toggle(p.shows[i].id) }, taste.has(p.shows[i].id) ? '♥' : '♡');
  const about = i => { const x = p.shows[i]; return h('span', { class: 'muted' }, [networkName(x.network), x.year].filter(Boolean).join(', ')); };
  const list = hits => h('ol', {}, hits.map(n => { const i = p.index.get(n.id); return h('li', {}, showBtn(i), heart(i), about(i)); }));

  function start() {
    const slates = rosters(data), color = x => slates.find(r => (x.slug && r.shows.includes(x.slug)) || r.id === x.network || r.name.toLowerCase().startsWith(x.network === 'apple' ? 'apple' : 'hbo'))?.color || POOL;
    const tier = t => p.shows.flatMap((x, i) => (map.tier[i] === t ? [i] : []));
    const pick = q => {
      if (q.i != null) return tooltip.pin('show', key_(q.i));
      if (q.shape < myths.regions.length) { region = region === q.shape ? null : q.shape; tale = null; } else tale = q.shape - myths.regions.length;
      draw();
    };
    sky = createStars(stage, { label: 'Map of all shows by meaning. Search and the lists below say the same in words.', onpick: pick,
      onhover: (q, e) => (q?.i != null ? tooltip.show('show', key_(q.i), sky.where(q.i)) : tooltip.hide()) });
    const groups = [{ color: POOL, size: 1.7, alpha: .5, points: tier(2) }];
    for (const r of [...new Set(p.shows.filter((_, i) => map.tier[i] < 2).map(color))]) {
      groups.push({ color: r, size: 3, alpha: .75, points: tier(1).filter(i => color(p.shows[i]) === r) }, { color: r, size: 5.5, alpha: 1, points: tier(0).filter(i => color(p.shows[i]) === r) });
    }
    keys = () => key.replaceChildren(legend([...slates.map(r => [swatch(r.color), `${r.name}: large if one of the 24`]), [swatch(POOL), 'other shows'], [swatch(LIKE), 'liked, and in pale the 20 nearest you have not marked'], 'circles: nearest to the pinned show', map.edges.length ? 'line: Wikipedia names it as parent or child; dashed: a guess' : null, f()['wide.myths'] === 'on' ? 'diamonds: regions of myth, small ones single myths' : null].filter(Boolean)));

    const search = h('input', { type: 'search', placeholder: 'Find a show', 'aria-label': 'Find a show', style: 'min-height:34px;padding:4px 8px;width:min(100%,220px)' }), hits = h('div');
    search.addEventListener('input', () => { word = search.value; found(); });
    function found() {
      const q = plain(word).trim(); if (q.length < 2) return hits.replaceChildren();
      const rank = i => { const t = plain(name(i)); return t === q ? 0 : t.startsWith(q) ? 1 : 2; };
      const got = p.shows.flatMap((x, i) => (plain(x.title).includes(q) ? [i] : [])).sort((a, b) => rank(a) - rank(b) || name(a).length - name(b).length).slice(0, 8);
      hits.replaceChildren(...(got.length ? got.map(i => h('button', { type: 'button', style: 'padding:3px 8px;margin:2px 4px 6px 0', onclick: () => { search.value = word = ''; found(); if (!store.get().sel.includes(key_(i))) tooltip.pin('show', key_(i)); sky.goto(i); if (innerWidth < 760) stage.scrollIntoView({ block: 'start' }); } }, `${name(i)}${p.shows[i].year ? ` (${p.shows[i].year})` : ''}`)) : [h('p', { class: 'muted' }, 'Not on this map. Shows without a story text are left out.')]));
    }
    const count = m => [...m].sort((a, b) => b[1] - a[1]), tally = fn => { const m = new Map(); p.shows.forEach((x, i) => { for (const v of fn(x, i)) m.set(v, (m.get(v) || 0) + 1); }); return count(m); };
    const nets = tally(x => (x.network ? [x.network] : [])), decs = tally(x => (x.year ? [Math.floor(x.year / 10) * 10] : [])).sort((a, b) => b[0] - a[0]), fams = tally((_, i) => map.families.filter((_, k) => (map.family[i] >> k) & 1));
    const bar = h('div'); head.replaceChildren(h('div', { class: 'controls' }, search, bar), hits);
    bar.className = 'controls'; bar.style.margin = '0';
    let folded = !['net', 'decade', 'genre'].some(k => f()[`wide.${k}`]) && innerWidth < 760;
    const filters = () => h('details', { open: !folded, ontoggle: e => { folded = !e.target.open; } }, h('summary', {}, 'Filters'), h('div', { class: 'controls', style: 'margin:4px 0 0' },
      picker('Network', [['', 'all'], ...nets.map(([n, c]) => [n, `${networkName(n)} (${c})`])], f()['wide.net'], v => put('net', v)),
      picker('Decade', [['', 'all'], ...decs.map(([d, c]) => [d, `${d}s (${c})`])], f()['wide.decade'], v => put('decade', v)),
      picker('Genre', [['', 'all'], ...fams.map(([g, c]) => [g, `${g} (${c})`])], f()['wide.genre'], v => put('genre', v))));
    controls = () => bar.replaceChildren(...[
      picker('Picture', [['', 'PCA'], ['pca24', 'PCA of the 24'], ['umap', 'UMAP']], f()['wide.pic'], v => put('pic', v)),
      picker('Layer', SPACES.filter(([l]) => l === 'whole' || map.layers.includes(l)), layerNow(), v => store.set({ layer: v })),
      h('button', { type: 'button', 'aria-pressed': String(store.get().flat), onclick: () => store.set({ flat: !store.get().flat }) }, store.get().flat ? 'Show in 3D' : 'Show flat'),
      h('button', { type: 'button', onclick: () => sky.reset() }, 'Whole map'),
      h('label', {}, h('input', { type: 'checkbox', checked: f()['wide.myths'] === 'on', onchange: e => put('myths', e.target.checked ? 'on' : null) }), ' Myths'), filters()]);
    scene = groups;
    stops.push(store.subscribe((_, ch) => { if (ch.some(k => ['sel', 'flat', 'filters', 'layer'].includes(k))) draw(); }), taste.subscribe(draw));
    if (import.meta.env?.DEV) window.__sky = sky;
    draw();
  }

  function wantMyths() {
    if (f()['wide.myths'] !== 'on') return null;
    if (!asked) { asked = true; json('map-myths.json').then(m => { myths = m; if (!dead) draw(); }); }
    return myths;
  }
  const mythCard = my => {
    const r = my.regions[region], t = r?.myths[tale];
    if (!r) return [h('h2', {}, 'Regions of myth'), h('p', {}, `${my.count} old stories from many traditions fall into eight loose groups. Tap one to light up the shows nearest to it. `, tag(my.evidence)),
      h('ul', {}, my.regions.map((x, j) => h('li', {}, h('button', { type: 'button', style: 'padding:3px 8px;margin:2px 0', onclick: () => { region = j; tale = null; draw(); } }, x.name)))),
      h('p', { class: 'muted' }, `Each sits among the shows nearest to it. Closeness in words, not proof that a show comes from a myth: readers shown both almost never named a myth as a show’s parent. ${my.left_out_ask_first} stories of living peoples, or with restrictions, are left out.`)];
    return [h('h2', {}, r.name), h('p', {}, r.drives, ' ', tag(r.evidence)),
      h('p', { class: 'muted' }, `Shows and this region: ${r.state} (pull ${r.pull.toFixed(2)}; random groups ${r.pull_if_random.map(x => x.toFixed(2)).join(' to ')}).`),
      t ? h('p', {}, h('a', { href: t.url, target: '_blank', rel: 'noopener' }, t.title), ` (${t.tradition}): ${t.opening}`) : null,
      h('h3', {}, 'Shows nearest to this region ', tag(my.evidence)), h('ol', {}, r.near.slice(0, 12).map(i => h('li', {}, showBtn(i), heart(i), about(i)))),
      h('details', {}, h('summary', {}, `Its ${r.myths.length} myths, most typical first`), h('ul', {}, r.myths.map(m => h('li', {}, h('a', { href: m.url, target: '_blank', rel: 'noopener' }, m.title), h('span', { class: 'muted' }, ` ${m.tradition}`))))),
      h('button', { type: 'button', onclick: () => { region = tale = null; draw(); } }, 'All regions')];
  };

  function draw() {
    const st = store.get(), layer = layerNow(), at = places[layer], pic = { umap: 'umap', pca24: 'fixed' }[f()['wide.pic']] || 'refit', ax = pic + (st.flat ? '2' : '3');
    if (!at || (layer !== 'whole' && !pools[layer])) { place(layer).then(() => { if (!dead && layerNow() === layer) draw(); }); return; }      // drawn when the layer's file is here
    const where = keepFn(), keep = i => where(i) && !at.gone.has(i), lp = pools[layer] || p, alone = layer === 'whole' ? {} : { genre: 0 };
    controls(); keys();
    const sel = st.sel.map(row).filter(i => i != null), cur = sel.at(-1), liked = taste.list().map(id => p.index.get(id)).filter(i => i != null), filter = x => keep(p.index.get(x.id));
    const nb = cur == null || at.gone.has(cur) ? [] : near(lp, [p.shows[cur].id], { limit: 12, keep: filter, ...alone }), rec = liked.length ? near(lp, liked.map(i => p.shows[i].id), { limit: 20, skip: taste.seen.list(), keep: filter, ...alone }) : [];
    const lost = cur != null && at.gone.has(cur), kin = cur == null || lost ? [] : map.edges.filter(e => e[0] === cur || e[1] === cur);
    const shown = Uint8Array.from(p.shows, (_, i) => (keep(i) ? 1 : 0)); for (const i of [...sel, ...kin.flatMap(e => e.slice(0, 2))]) if (!at.gone.has(i)) shown[i] = 1;
    const total = shown.reduce((a, b) => a + b, 0), nbs = nb.map(n => p.index.get(n.id)), recs = rec.map(n => p.index.get(n.id));
    const my = wantMyths(), lit = my && region != null ? my.regions[region].near.filter(i => shown[i]) : [], dim = st.flat ? 2 : 3, xyz = x => { const near = x.near.slice(0, 20).filter(i => !at.gone.has(i)); return Array.from({ length: dim }, (_, k) => near.reduce((a, i) => a + at[ax][i * dim + k], 0) / (1000 * at.radius[ax] * (near.length || 1))); };
    const big = p.shows.flatMap((_, i) => (map.tier[i] === 0 && shown[i] ? [i] : []));
    const short = innerWidth < 760 ? 26 : 60, cut = t => (t.length > short ? `${t.slice(0, short).replace(/ \S*$/, '')} …` : t);
    sky.draw({ flat: st.flat, pos: at[ax], radius: at.radius[ax], shown,
      groups: [...scene, { color: MYTH, size: 3.6, alpha: .85, points: lit }, { color: '#e3a5b8', size: 4, alpha: 1, points: recs }, { color: LIKE, size: 5.5, alpha: 1, points: liked }],
      lines: kin.map(([c, q, how, conf]) => ({ from: c, to: q, color: LINE, width: how === 0 ? 1.8 : 1, dash: how === 0 ? null : [4, 4], alpha: how === 0 ? .9 : conf >= 2 ? .6 : .3 })),
      marks: lost ? [] : [...nbs.map(i => ({ i, ring: 6, width: 1, color: '#555' })), ...sel.map(i => ({ i, ring: 9 }))],
      shapes: my ? [...my.regions.map((r, j) => ({ xyz: xyz(r), color: MYTH, r: region == null || j === region ? 8 : 4, on: j === region, fill: j === region ? MYTH : '#fff', text: region == null || j === region ? cut(r.name) : '' })), ...(region == null ? [] : my.regions[region].myths.slice(0, 12).map((m, j) => ({ xyz: xyz(m), color: MYTH, r: 3, on: j === tale })))] : [],
      names: () => { const strong = sel.map(i => [i, name(i), true]), first = [...kin.flatMap(e => e.slice(0, 2)), ...nbs.slice(0, 6), ...(cur == null ? [...lit.slice(0, 10), ...liked, ...recs.slice(0, 5), ...(my ? [] : big)] : [])], near_ = sky.zoomed() > 3 ? sky.inView().slice(-60) : [], seen = new Set(sel); return [...strong, ...[...first, ...near_].filter(i => !seen.has(i) && seen.add(i)).map(i => [i, name(i)])]; } });

    const ev = { tag: 'calculated', method: `Closeness between ${layer === 'whole' ? 'the five layer texts, plus shared genres' : 'the texts of this layer'}, compared in full (${lp.dims} numbers per show), never on the picture. ${p.evidence?.method || ''}` };
    const share = at.share[ax];
    below.replaceChildren(...[
      h('p', {}, h('strong', {}, `${total} shows by ${layer === 'whole' ? 'the whole concept' : SPACES.find(x => x[0] === layer)[1].toLowerCase()}. `), h('span', { class: 'muted' },
        pic === 'umap' ? 'UMAP keeps near shows together; the distance between groups means nothing.' : `PCA${pic === 'fixed' ? ' on the axes of the 24' : ''}: this picture holds ${pct(share)} of the differences, so trust the lists more.`)),
      my ? mythCard(my) : null,
      cur == null ? h('p', { class: 'muted' }, 'Tap a dot, or find a show by name, to see what is nearest to it.') : [h('h2', {}, `Nearest to ${name(cur)}${layer === 'whole' ? '' : ` by ${SPACES.find(x => x[0] === layer)[1].toLowerCase()}`} `, tag(ev)), lost ? h('p', { class: 'muted' }, 'This show has no text for this layer.') : list(nb)],
      kin.length ? [h('h2', {}, `Parents and children of ${name(cur)}`), h('ul', {}, kin.map(([c, q, how, conf]) => { const other = c === cur ? q : c; return h('li', {}, c === cur ? 'comes from ' : 'led to ', showBtn(other), h('span', { class: 'muted' }, how === 0 ? 'stated by Wikipedia' : `a guess, ${['a stray likeness', 'a loose likeness', 'that show with a change', 'as close as a remake or spin-off'][conf] ?? 'not rated'}`)); }))] : null,
      liked.length ? [h('h2', {}, `Nearest to what you like, not yet marked `, tag(ev)), h('p', { class: 'muted' }, `From ${liked.length} liked: ${liked.map(name).join(', ')}.`), list(rec)] : h('p', { class: 'muted' }, 'Tap ♡ on shows you like: they turn red on the map, and the nearest shows you have not marked are listed here.'),
    ].flat(Infinity).filter(Boolean));
  }
  return () => { dead = true; stops.forEach(s => s()); sky?.destroy(); tooltip.hide(); };
}
