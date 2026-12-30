// The controls of the map: Read (placed by, colour) always in sight; Filters, Look, Add and Analyse as menus; a chip for everything that is on.
// On a phone the same menus are sheets over the lower part of the screen, opened from a bar at the bottom. a: what the map offers, see wide.js.
import { h, redraw } from '../../core/dom.js';
import { NAMES, SHORT } from './explain.js';

const pick = (k, label, options, value, on) => h('label', { class: 'pick' }, h('span', {}, label), h('select', { 'data-k': k, 'aria-label': label, onchange: e => on(e.target.value) },
  options.map(([v, t]) => (Array.isArray(t) ? h('optgroup', { label: v }, t.map(([x, y]) => h('option', { value: x, selected: String(x) === String(value ?? '') }, y))) : h('option', { value: v, selected: String(v) === String(value ?? '') }, t)))));
const seg = (k, label, options, value, on) => h('div', { class: 'seg', role: 'group', 'aria-label': label }, options.map(([v, t]) => h('button', { type: 'button', 'data-k': `${k}:${v}`, 'aria-pressed': String(v === value), onclick: () => on(v) }, t)));
const tick = (k, label, on, fn) => h('label', { class: 'tick' }, h('input', { type: 'checkbox', 'data-k': k, checked: on, onchange: e => fn(e.target.checked) }), label);
const note = (...t) => h('p', { class: 'note' }, ...t), title = t => h('h4', {}, t);

export function createBar(root, a) {
  let menu = null;
  const read = h('div', { class: 'dyn' }), chips = h('div', { class: 'on-line' }), foot = h('div', { class: 'foot', role: 'navigation', 'aria-label': 'Map controls' }), pop = h('div', { class: 'pop', hidden: true, role: 'dialog' });
  const search = h('input', { type: 'search', placeholder: 'Find a show', 'aria-label': 'Find a show' }), hits = h('div', { class: 'hits', hidden: true });
  const found = () => { const got = a.find(search.value); hits.hidden = !got; if (got) hits.replaceChildren(...(got.length ? got.map(([text, i]) => h('button', { type: 'button', onclick: () => { search.value = ''; found(); a.open(i); } }, text)) : [h('p', { class: 'muted' }, 'Not on this map yet.')])); };
  search.addEventListener('input', found);
  const top = h('div', { class: 'bar' }, h('div', { class: 'find' }, search, hits), read, h('button', { type: 'button', class: 'fit', title: 'Bring all shows shown into the frame', onclick: a.fit }, 'Fit'));

  // From differences to neighbourhoods. The slider stays the same element while it is dragged; the map follows it and is worked out in full when it is let go.
  const slide = k => {
    const bar = h('input', { type: 'range', min: 0, max: 100, step: 1, 'data-k': `lean-${k}`, 'aria-label': 'From main differences to neighbourhoods' }), text = h('span', { class: 'lean-says' }), say = w => { const { start } = a.blend(), t = w <= 0 ? start : w >= 100 ? 'neighbourhoods' : `${w}% neighbourhoods`; text.textContent = t; bar.setAttribute('aria-valuetext', t); };
    bar.addEventListener('input', () => { say(+bar.value); a.pull(+bar.value); }); bar.addEventListener('change', () => a.setBlend(+bar.value));
    const el = h('label', { class: 'lean' }, bar, text); return { el, sync() { const b = a.blend(); bar.value = b.w; bar.disabled = !!b.wait; el.title = b.wait || 'From main differences to neighbourhoods. The axes mean less and less, and are gone by 60.'; say(b.w); if (b.wait && k === 'bar') text.textContent = 'waits: comparing'; } };
  };
  const leanBar = slide('bar'), leanSheet = slide('sheet');

  function mine() {
    const l = a.mineList(), on = l.filter(g => g.mode === 'o').length;
    return [title('My groups'), l.map(g => h('div', { class: 'mine' }, a.label(h('button', { type: 'button', class: 'as-link', 'data-k': `mine:${g.id}`, title: 'Open its card', onclick: () => a.openMine(g.id) }, h('span', { class: 'dot', style: `background:${g.color}`, 'aria-hidden': 'true' }), `${g.name} (${g.n.toLocaleString('en')})`), 'mine', g.id),
      h('select', { 'data-k': `mode:${g.id}`, 'aria-label': `Use ${g.name}`, onchange: e => a.setMode(g.id, e.target.value) }, [['', 'off'], ['o', 'only these'], ['h', 'hide these'], ['l', 'outline']].map(([v, t]) => h('option', { value: v, selected: v === g.mode }, t))))),
      on > 1 ? tick('myall', 'Only shows in all of them', a.raw('myall') === 'on', v => a.put('myall', v ? 'on' : null)) : null, l.length ? null : note('None yet. Right-click a border region, a group, a knot or a line of the key and choose “Keep …”.'), a.lostSets() ? note('A group in this address was made on an older set of shows and cannot be read.') : null,
      h('div', { class: 'seg' }, a.filters() ? h('button', { type: 'button', 'data-k': 'keepshown', onclick: a.keepShown }, 'Keep what is shown') : null, a.likes() ? h('button', { type: 'button', 'data-k': 'keepliked', onclick: a.keepLiked }, 'Keep my liked shows') : null)];
  }
  const size = () => pick('size', 'Size', [['', 'same size'], ...a.amounts], a.raw('size'), v => a.put('size', v));
  const MENUS = {
    layer: () => [title('Arrange'), leanSheet.el, note(a.blend().wait || 'Left: main differences. Right: neighbourhoods. The axes mean less and less, and are gone by 60.'), title('Placed by'), seg('layer', 'Placed by', a.layers().map(l => [l, NAMES[l]]), a.layer(), a.setLayer)],
    colour: () => [title('Size of the dots'), size(), ...a.colours().map(([g, l]) => [title(g), seg('by', g, l, a.by(), a.setBy)])],
    filters() {
      const k = a.kinds(), { nets, decs, fams } = a.lists;
      return [title('Show only'), pick('of', 'Shows', [['', 'all'], ['24', 'the 24 in detail'], ['two', 'Apple and HBO']], a.raw('of'), v => a.put('of', v)), pick('net', 'Network', [['', 'all'], ...nets], a.raw('net'), v => a.put('net', v)), pick('decade', 'Decade', [['', 'all'], ...decs], a.raw('decade'), v => a.put('decade', v)), pick('genre', 'Genre', [['', 'all'], ...fams], a.raw('genre'), v => a.put('genre', v)),
        (a.lists.scores || []).map(([key, t, n]) => pick(key, `${t}, at least`, [['', 'any'], ...[...new Set([50, 60, 70, 80, 90, +a.raw(key)])].filter(Boolean).sort((x, y) => x - y).map(v => [String(v), `${v} (${n(v).toLocaleString('en')})`])], a.raw(key), v => a.put(key, v))), a.lists.scores ? note(a.unscored()) : null,
        k ? pick('only', k.name[0].toUpperCase() + k.name.slice(1), [['', 'all'], ...k.options], a.raw('only'), v => a.put('only', v)) : null, k ? note('This last one follows the colour.') : null, tick('rest', 'Show the rest faintly', a.raw('rest') === 'on', v => a.put('rest', v ? 'on' : null)), mine()];
    },
    look: () => [title('Arrange by'), seg('pic', 'Arrange by', [['', 'main differences'], ['pca24', 'differences among the 24'], ['umap', 'neighbourhoods']], a.raw('pic'), a.setPic), note(a.picture()), seg('dim', 'Map', [['3d', '3D'], ['flat', 'Flat']], a.flat() ? 'flat' : '3d', v => a.setFlat(v === 'flat')), a.behind() === 'borders' ? note('Borders need the flat map: 3D turns them off.') : null, seg('night', 'Background', [['', 'Light'], ['on', 'Night']], a.raw('night'), v => a.put('night', v)), a.flat() ? note('The flat map does not turn.') : [tick('idle', 'Idle turn', a.idle(), v => a.idle(v)), note('Turns slowly while you leave it alone; pauses when you touch it.')]],
    add() {
      const off = a.comparing(), my = a.myths(), s = a.slates();
      return [off ? note('Comparing two maps: years, slates and myths wait until you stop. ', h('button', { type: 'button', class: 'as-link', 'data-k': 'stop', onclick: () => a.put('vs', null) }, 'Stop comparing')) : null,
        title('Years'), tick('time', 'Run through the years', a.raw('time') === 'on', a.setYears),
        title('Slate bubble'), s.pickers.map(([k, label, opts, v]) => pick(k, label, opts, v, x => a.setSlate(k, x))), s.on ? seg('bin', 'It holds', [['', 'shows on air that year'], ['all', 'all released so far']], a.raw('bin'), v => a.put('bin', v)) : null,
        title('Neighbours'), tick('nb', 'All true neighbours of the pinned show', a.near(), v => a.put('nb', v ? null : 'off')), a.pinned() ? null : note('Pin a show to see them.'), a.near() ? tick('knots', 'Tint the knots', a.tinted(), v => a.put('knots', v ? 'on' : null)) : null,
        title('Links'), tick('links', 'Link each show to its nearest', a.raw('links') === 'on', v => a.put('links', v ? 'on' : null)), a.raw('links') === 'on' ? h('label', { class: 'pick' }, h('span', {}, 'How many'), a.gain()) : null,
        title('Myths'), tick('myths', 'Old stories among the shows', a.raw('myths') === 'on', v => a.put('myths', v ? 'on' : null)), a.raw('myths') === 'on' && my ? [pick('motif', 'Motif', [['', 'any'], ...my.motifs], a.raw('motif'), a.setMotif), pick('lens', 'Sort myths by', [['', 'region'], ...my.lenses], a.raw('lens'), v => a.put('lens', v)), tick('ties', 'Parallels between stories', a.raw('ties') === 'on', v => a.put('ties', v ? 'on' : null)), h('button', { type: 'button', 'data-k': 'regions', onclick: () => { close(); a.regions(); } }, 'List the regions')] : null,
        title('Axes'), a.blend().w >= 60 ? note('Neighbourhoods have no directions, so there are no axes.') : tick('axes', 'Named axes', a.raw('axes') !== 'off', v => a.put('axes', v ? null : 'off'))];
    },
    analyse() {
      const b = a.behind(), cmp = a.comparing();
      return [title('Behind the dots'), seg('behind', 'Behind the dots', [['', 'Nothing'], ['density', 'Crowding'], ['islands', 'Groups'], ['borders', 'Borders']], b, a.setBehind),
        b === 'borders' ? [cmp ? note('Borders wait while you compare two maps.') : null, seg('svm', 'Borders between', [['by', 'the colours'], ['filter', 'the filter and the rest'], ['liked', 'liked and not']], a.raw('svm'), v => a.put('svm', v)), seg('how', 'Found by', [['', 'straight method (SVM)'], ['net', 'small neural net']], a.raw('how'), v => a.put('how', v))] : note(a.flat() ? 'Borders show where one kind of show ends and another begins.' : 'Borders switch to the flat map.'),
        title('Compare with'), pick('vs', 'Compare with', [['', 'nothing'], ...a.others()], a.raw('vs'), a.setCompare), note(cmp ? 'Years, slates, myths and borders wait while you compare.' : 'Turns off years, slates, myths and borders while it is on.')];
    },
    more: () => ['look', 'add', 'analyse'].map(m => h('section', {}, h('h3', {}, TITLES[m]), MENUS[m]())),
  };
  const TITLES = { look: 'Look', add: 'Add', analyse: 'Analyse' };
  const open = (m, from) => { menu = menu === m ? null : m; draw(); if (menu) { const now = from && [...root.querySelectorAll('[data-k]')].find(x => x.dataset.k === from); if (now && matchMedia('(min-width: 761px)').matches) pop.style.left = `${Math.max(12, Math.min(now.offsetLeft, root.clientWidth - pop.offsetWidth - 12))}px`; pop.scrollTop = 0; } };
  // Closing only takes the menu away: chips and buttons stay as they are, so a click that closed it still reaches them.
  const close = back => { if (!menu) return; menu = null; const was = [...root.querySelectorAll('.opens')].find(b => b.getAttribute('aria-expanded') === 'true'); for (const b of root.querySelectorAll('.opens')) b.setAttribute('aria-expanded', 'false'); pop.hidden = true; pop.replaceChildren(); if (back) was?.focus({ preventScroll: true }); };
  const opener = (m, text, k = m) => h('button', { type: 'button', class: 'opens', 'data-k': `open:${k}`, 'aria-expanded': String(menu === m), onclick: () => open(m, `open:${k}`) }, text);
  function draw() {
    leanBar.sync(); leanSheet.sync();
    const n = a.filters(), F = `Filters${n ? ` (${n})` : ''}`, on = a.chips(), [shown, all] = a.count();
    redraw(read, pick('layer', 'Placed by', a.layers().map(l => [l, SHORT[l]]), a.layer(), a.setLayer), leanBar.el, pick('by', 'Colour', a.colours(), a.by(), a.setBy), h('span', { class: 'pick-size' }, size()), opener('filters', F), h('span', { class: 'gap' }), opener('look', 'Look'), opener('add', 'Add'), opener('analyse', 'Analyse'));
    redraw(chips, h('strong', { role: 'status', class: shown === all ? 'whole' : null }, shown === all ? `${all.toLocaleString('en')} shows` : `${shown.toLocaleString('en')} of ${all.toLocaleString('en')}`), on.map(c => h('button', { type: 'button', class: `on-chip${c.waits ? ' waits' : ''}`, 'data-k': `chip:${c.k}`, 'aria-label': `Remove ${c.text}`, title: c.waits ? 'Waits while you compare' : c.note || null, onclick: c.off }, c.text, h('span', { 'aria-hidden': 'true' }, ' ×'))).map((b, n) => a.label(b, 'chip', on[n].k)), a.slot(), on.length > 1 ? h('button', { type: 'button', class: 'as-link', 'data-k': 'clear', onclick: a.clear }, 'Clear all') : null);
    redraw(foot, opener('layer', 'Placed by', 'f1'), opener('colour', 'Colour, size', 'f2'), opener('filters', F, 'f3'), opener('more', 'More', 'f4'));
    pop.hidden = !menu; if (menu) { pop.className = `pop pop-${menu}`; const at = pop.scrollTop; redraw(pop, h('button', { type: 'button', class: 'shut', 'data-k': 'shut', 'aria-label': 'Close', onclick: () => close(true) }, '×'), MENUS[menu]()); pop.scrollTop = at; } else pop.replaceChildren();
  }
  const outside = e => { if (menu && !pop.contains(e.target) && !e.target.closest?.('.opens')) close(); };
  document.addEventListener('pointerdown', outside);
  return { top, chips, foot, pop, draw, close, isOpen: () => !!menu, focus: () => search.focus(), openMenu: m => { if (menu !== m) open(m, `open:${m}`); }, destroy: () => document.removeEventListener('pointerdown', outside) };
}
