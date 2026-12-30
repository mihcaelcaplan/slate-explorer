import { h, tag } from '../../core/dom.js';
import { human } from '../../core/evidence.js';
import { createCloud } from '../../lib3d/cloud.js';
import { controls, legend, mean, NO_LAYOUT, pct, rosters, showButton, swatch, view } from '../../lib3d/map.js';

export const meta = {
  id: 'meaning', title: 'Meaning',
  question: 'Which concepts sit close together?',
  guess: 'Pairs that are far apart as a whole but close in one layer will teach more than the groups do.',
  status: 'sketch', verdict: null, covers: ['show'],
};

// The emptiest spot well inside the cloud: the place furthest from any dot, not beyond the edge.
function emptiest(pos) {
  const pts = Object.values(pos), n = pts[0].length;
  const reach = Math.max(...pts.map(p => Math.hypot(...p))) * 0.65, step = 0.1;
  const dist = (a, b) => Math.hypot(...a.map((v, i) => v - b[i]));
  let best = null;
  const walk = p => {
    if (p.length < n) { for (let v = -reach; v <= reach; v += step) walk([...p, v]); return; }
    if (Math.hypot(...p) > reach) return;
    const room = Math.min(...pts.map(q => dist(p, q)));
    if (!best || room > best.room) best = { pos: p, room };
  };
  walk([]);
  best.around = Object.entries(pos).sort((a, b) => dist(a[1], best.pos) - dist(b[1], best.pos)).slice(0, 3).map(e => e[0]);
  return best;
}

export function mount(el, ctx) {
  const { data, layouts, store, tooltip } = ctx;
  if (!layouts?.spaces?.whole) { el.append(h('p', { class: 'error' }, NO_LAYOUT)); return () => {}; }
  const slates = rosters(data);
  const color = id => slates.find(r => r.shows.includes(id))?.color || '#888';
  const title = id => data.shows[id]?.title || id;
  const spaceName = id => (id === 'whole' ? 'the whole concept' : human(id));

  const head = h('div'), stage = h('div'), key = h('div'), below = h('div');
  el.append(head, stage, key, below);
  const cloud = createCloud(stage, { tooltip, store, label: 'Map of shows. The lists below say the same in words.' });

  function why(a, n, space) {   // closeness in words: the shared layer, and what each show has there
    if (space === 'feeling') return n.shared_elements?.length ? `both strong in ${n.shared_elements.join(', ')}` : 'similar scores, no strong element in common';
    if (!n.shared_layer) return 'no single layer explains it';
    const l = n.shared_layer, x = data.shows[a]?.layers?.[l], y = data.shows[n.id]?.layers?.[l];
    return [h('strong', {}, `shares ${human(l)}`), x && y ? `: “${x}” / “${y}”` : ''];
  }

  function texts(a, n, space) { // the very words that were compared, so a match on a stray word can be caught
    const l = space === 'whole' ? n.shared_layer : space, x = data.shows[a]?.layer_texts?.[l], y = data.shows[n.id]?.layer_texts?.[l];
    return x && y ? h('details', { class: 'muted' }, h('summary', {}, 'texts compared'), h('p', {}, x), h('p', {}, y)) : null;
  }

  function nearList(id, v) {
    const rows = v.sp.neighbours[id];
    if (!rows) return h('p', {}, `${title(id)} is not on this map: it has no ${v.id === 'feeling' ? 'feeling scores' : 'layer texts'}.`);
    return [
      h('h2', {}, `Nearest to ${title(id)} by ${spaceName(v.id)} `, tag(layouts.evidence)),
      h('ol', {}, rows.slice(0, 4).map(n => h('li', {}, showButton(ctx, n.id), ' ', why(id, n, v.id),
        h('span', { class: 'muted' }, `. Closer than ${pct(n.pct)} of all pairs`,
          n.pct < 0.8 ? ', so near only because nothing is nearer' : '',
          n.second_model_pct == null ? '.' : `; a second model says ${pct(n.second_model_pct)}.`), texts(id, n, v.id)))),
      v.unsure(id) ? h('p', {}, `The dot is hollow: only ${Math.round(v.faithful[id] * 4)} of these 4 are drawn next to it. Trust this list, not the picture.`) : null,
    ];
  }

  function groupList(v) {
    const good = v.sp.groups.filter(g => g.stable), rest = v.sp.groups.filter(g => !g.stable);
    const row = g => h('li', {}, g.ids.map(id => showButton(ctx, id)),
      h('div', { class: 'muted' },
        g.shared_layer && v.id === 'whole' ? `Closest in ${human(g.shared_layer)}. ` : v.id === 'whole' ? 'No single layer explains it. ' : '',
        `Together in ${pct(g.kept_in_seeds)} of seeds, ${pct(g.kept_when_shows_removed)} when a quarter of the shows is removed`,
        g.closeness_second_model == null ? '.' : `; second model puts them at ${pct(g.closeness_second_model)}.`,
        g.beats_shuffled ? '' : ' No closer than groups found in shuffled numbers.'));
    return [
      h('h2', {}, `Groups that hold (${good.length})`),
      good.length ? h('ul', {}, good.map(row)) : h('p', {}, 'None. On this layer the map shows pairs at best, not groups.'),
      rest.length ? h('details', {}, h('summary', {}, `Groups that do not hold (${rest.length}), dashed on the map`), h('ul', {}, rest.map(row))) : null,
    ];
  }

  function trust(v) {
    const s = layouts.same_slate?.[v.id], base = v.sp.shuffled;
    return [
      h('h2', {}, 'What can be trusted here'),
      h('ul', {},
        h('li', {}, 'The lists of nearest shows: they come from the full vectors, not from the picture. The texts behind them are first drafts, judged by a model.'),
        h('li', {}, `The picture keeps ${pct(mean(v.faithful))} of true neighbours side by side. `,
          v.pca ? `These axes hold ${pct(v.sp[store.get().flat ? 'pca2_share' : 'pca3_share'])} of the differences between shows.`
            : `From seed to seed ${pct(mean(v.stability))} of a dot’s neighbours stay. Shuffled numbers score ${pct(v.base)}, so that alone proves little.`),
        h('li', {}, `With shuffled numbers the same method still finds ${base.groups_kept_in_seeds} groups that survive the seeds. A group is only drawn solid if it is also closer than those, survives losing a quarter of the shows`,
          v.id === 'feeling' ? '.' : ', and a second model agrees.'),
        h('li', {}, 'Not the axes, the distance between groups, or the size of a gap. None of them mean anything.'),
        s ? h('li', {}, `${pct(s.share)} of near neighbours share a platform; chance is ${pct(s.chance)}`,
          s.p < 0.05 ? '. That may be a real difference between the slates, or only that the two sets of texts were written separately.' : ', so this layer does not separate the slates.') : null),
    ];
  }

  function draw() {
    const st = store.get(), v = view(layouts, st), sel = st.sel.filter(id => v.pos[id]), current = st.sel.at(-1);
    const near = current && v.sp.neighbours[current] ? v.sp.neighbours[current].slice(0, 4) : [];
    const gap = emptiest(v.pos), showGroups = st.filters.groups !== 'off';
    head.replaceChildren(controls(ctx, [
      h('label', {}, h('input', { type: 'checkbox', checked: showGroups, onchange: e => store.set({ filters: { groups: e.target.checked ? null : 'off' } }) }), ' Groups'),
    ]));
    key.replaceChildren(legend([
      ...slates.map(r => [swatch(r.color), r.name]),
      [swatch('#666', true), 'hollow: do not trust its place'],
      v.pca ? null : 'solid outline: group holds; dashed: it does not',
      current ? 'lines: true nearest shows, dashed if no layer explains them' : 'tap a show to see its true neighbours',
    ].filter(Boolean)));
    cloud.draw({
      flat: st.flat, gap,
      dots: Object.keys(v.pos).filter(id => data.shows[id]).map(id => ({
        id, name: title(id), pos: v.pos[id], r: 7, color: color(id), unsure: v.unsure(id), sel: sel.includes(id),
        alpha: current && !sel.includes(id) && !near.some(n => n.id === id) ? 0.45 : 1, quiet: current && !near.some(n => n.id === id) })),
      links: near.map(n => ({ from: current, to: n.id, strong: !!n.shared_layer })),
      groups: showGroups && !v.pca ? v.sp.groups : [],      // the groups were found in UMAP pictures
    });
    const cross = (layouts.crossings || []).filter(c => (v.id === 'whole' || c.layer === v.id) && (!current || c.ids.includes(current))).slice(0, 6);
    below.replaceChildren(...[
      current ? nearList(current, v) : null,
      v.id === 'feeling' ? null : [
        h('h2', {}, `Far apart as a whole, close in one layer${current ? ` (${title(current)})` : ''}`),
        cross.length ? h('ul', {}, cross.map(c => h('li', {}, c.ids.map(id => showButton(ctx, id)), h('strong', {}, human(c.layer)),
          `: “${data.shows[c.ids[0]]?.layers?.[c.layer]}” / “${data.shows[c.ids[1]]?.layers?.[c.layer]}”`, texts(c.ids[0], { id: c.ids[1] }, c.layer)))) : h('p', { class: 'muted' }, 'No pair here that both models agree on.'),
        cross.length ? h('p', { class: 'muted' }, 'Read the texts before believing a pair: with one or two sentences per layer, a shared turn of phrase can be enough.') : null],
      groupList(v),
      h('h2', {}, 'The empty spot marked ?'),
      h('p', {}, 'Why is nothing here, between ', gap.around.map(id => showButton(ctx, id)), '? An opportunity, a bad idea, or an artefact of the drawing?'),
      h('p', { class: 'muted' }, 'Every map of 24 dots has an emptiest spot, and this method pushes unlike things apart. Try PCA or another layer: if the gap moves, it was the drawing.'),
      trust(v),
      layouts.skipped?.length ? h('p', { class: 'muted' }, `Not on the map, no layer texts yet: ${layouts.skipped.map(title).join(', ')}.`) : null,
    ].flat(Infinity).filter(Boolean));
  }
  draw();
  const stop = store.subscribe((_, changed) => { if (changed.some(k => ['sel', 'layer', 'flat', 'filters'].includes(k))) draw(); });
  if (import.meta.env?.DEV) window.__cloud = cloud;
  return () => { stop(); cloud.destroy(); };
}
