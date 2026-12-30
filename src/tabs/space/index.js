// Space: a playground. One show is pinned at the centre and the space of meaning turns, bends or flows around it.
import { h, picker, tag } from '../../core/dom.js';
import { legend, swatch } from '../../lib3d/map.js';
import { EIGHT } from '../../lib3d/themes.js';
import { axes } from './axes.js';
import { between } from './between.js';
import { closeup } from './closeup.js';
import { flows } from './flows.js';
import { layers } from './layers.js';
import { falloff, START } from './focus.js';
import { createStage } from './stage.js';
import { openSpaces, RANK } from './spaces.js';
import { createTitles, LEAST, MOST, START as FIRST } from './titles.js';
import { NAMES, SHORT } from '../meaning/explain.js';
import { showActions } from '../../core/show-actions.js';
import './style.css';

export const meta = {
  id: 'space', title: 'Space',
  question: 'What lies around one show, seen from directions the map cannot show?',
  guess: 'The map shows 3 of many directions, so most of what looks near on it is not.',
  status: 'sketch', verdict: null, covers: ['show'],
};

const MENU = 'space-show';
const EXPERIMENTS = [['axes', 'Turn the axes', axes], ['closeup', 'Its own frame', closeup], ['layers', 'Change the layer', layers], ['flows', 'Flows', flows], ['between', 'Between two', between]];
const plain = t => t.toLowerCase().normalize('NFD').replace(/&/g, ' and ').replace(/[^a-z0-9 ]/g, '').replace(/\s+/g, ' ').trim().replace(/^the (?=.)/, '');

export function mount(el, ctx) {
  const { store, tooltip, pool } = ctx, wait = h('p', { class: 'muted' }, 'Loading the shows…'); let dead = false, stage = null, exp = null, stop = null; const offs = []; el.append(wait);
  openSpaces(pool).then(sp => { if (dead) return; wait.remove(); start(sp); }).catch(e => { console.error(e); if (!dead) wait.replaceWith(h('p', { class: 'error' }, e.message)); });

  function start(sp) {
    const { p } = sp, get = k => store.get().filters[`space.${k}`] || '', put = (k, v) => store.set({ filters: { [`space.${k}`]: v || null } }), row = id => p.index.get(p.short.get(id) ?? id), idOf = i => p.shows[i].slug || p.shows[i].id;
    const tabsBar = h('div', { class: 'space-tabs' }), top = h('div', { class: 'controls' }), hits = h('div', { class: 'space-hits' }), own = h('div'), words = h('div'), under = h('div'), look = h('div', { class: 'controls' }), hold = h('div'), ring = h('div', { class: 'space-ring' }), knotList = h('div', { class: 'space-list' }), playbar = h('div', { class: 'space-play' }), honest = h('p', { class: 'space-say' }), said = h('p', { class: 'space-say muted' }), key = h('div'), below = h('div', { class: 'space-list' });
    el.append(tabsBar, h('div', { class: 'space-head' }, top, own), hits, hold, words, playbar, under, ring, honest, said, look, key, knotList, below);
    const pins = () => store.get().sel.map(row).filter(i => i != null), first = p.index.get(p.short.get('severance')) ?? 0, pinned = () => pins().at(-1) ?? first;
    const layerOf = l => (sp.layers.includes(l) ? l : 'whole'), layerName = l => SHORT[l], placed = list => list.map(l => [l, SHORT[l]]);
    const button = i => { const b = h('button', { type: 'button', onclick: () => { lab.pick(i); if (innerWidth < 760) stage.box.scrollIntoView({ block: 'start' }); } }, lab.name(i)); ctx.menu.label(b, MENU, idOf(i)); b.addEventListener('pointerenter', e => { if (e.pointerType === 'mouse') tooltip.show('show', idOf(i), b); }); b.addEventListener('pointerleave', () => tooltip.hide()); return b; };
    const lab = {
      ...sp, get, put, button, layerName, pinned, pins, name: i => p.shows[i].title, year: i => p.shows[i].year, colour: () => get('colour') || 'near', group: (S, i) => EIGHT[Math.max(0, S.clusters.big[i]) % 8],
      say: x => said.replaceChildren(...x), list: (...x) => below.replaceChildren(...x.flat(9).filter(Boolean)), key: x => key.replaceChildren(x), add: (...x) => below.append(...x.flat(9).filter(Boolean)), layer_: () => store.get().layer, find: id => row(id),
      // Looking from another show: it becomes the last pin; the one before stays pinned, as in the rest of the app.
      pick(i) { tooltip.hide(); if (exp.pick?.(i)) return; if (i === pinned() && pins().length) return; store.set({ sel: [...store.get().sel.filter(x => row(x) !== i), idOf(i)].slice(-2) }); },
    };
    // ---- the menu of a show: right click, long press or the menu key, on the picture and on every title below ----
    offs.push(ctx.menu.provide((kind, id) => {
      if (kind !== MENU) return null; const { title, items } = showActions(ctx)('show', id), i = row(id), pinnedNow = store.get().sel.includes(id);
      return { title, items: [pinnedNow ? items[0] : { label: exp.pickWord?.() || 'Pin this show', run: () => lab.pick(i) }, ...items.slice(1), { label: 'Copy title', run: () => navigator.clipboard?.writeText(lab.title(i)).catch(() => {}) }] };
    }));
    // ---- the radius: every show inside it gets its title ----
    const rad = h('input', { type: 'range', min: LEAST, max: MOST, 'aria-label': 'Radius, in shows', title: 'How many of its nearest shows get their titles', oninput: e => widen(+e.target.value) }), show = h('button', { type: 'button', onclick: () => { titles.set(!titles.wanted()); put('titles', titles.wanted() ? null : 'off'); ringed(); draw([]).catch(fail); } }, 'Titles'), counts = h('span');
    let focus = get('focus') === '' ? START : +get('focus') / 100; const sharp = h('input', { type: 'range', min: 0, max: 100, title: 'How quickly the dots fade with true distance', 'aria-label': 'Focus: how quickly the dots fade with true distance', oninput: e => { focus = e.target.value / 100; stage.refocus(); }, onchange: e => put('focus', +e.target.value === 100 * START ? null : e.target.value) }); sharp.value = 100 * focus; const sharpBox = h('label', { class: 'space-focus' }, 'Focus', sharp);
    ring.append(show, h('label', {}, 'Radius', rad), sharpBox, counts); lab.inside = (S, i) => (titles.wanted() ? titles.state(S, i).members.length : 12);
    const widen = n => { n = Math.max(LEAST, Math.min(MOST, n)); titles.count(n); rad.value = n; exp?.resize?.(); stage.refocus(); clearTimeout(widen.t); widen.t = setTimeout(() => put('radius', n === FIRST ? null : String(n)), 300); stage.ask(); };
    function ringed() { const on = titles.wanted(); show.setAttribute('aria-pressed', String(on)); rad.parentNode.hidden = counts.hidden = !on; if (!on) knotList.replaceChildren(); }
    const titles = lab.titles = createTitles(lab, { onchange(q, { open, name: say }) {
      const m = q.main, S = m.S, who = m.i == null ? 'the point on the line' : say(m.i), d = m.R.toFixed(2);
      const both = q.other ? q.other.members.filter(x => m.at.has(x.i)).length : 0, two = q.parts?.length === 2 && q.parts[0][0].S !== q.parts[1][0].S;
      counts.replaceChildren(h('b', {}, `${m.members.length} show${m.members.length === 1 ? '' : 's'} within ${d}`), ` of ${who}`, two ? ` by ${layerName(S.id)}` : '', q.other ? `; ${q.other.members.length} of ${say(q.other.i)}, ${both} in both (ringed black)` : '');
      const row = l => l.map(button); knotList.replaceChildren(...(m.members.length ? [h('h2', {}, `Inside the radius of ${who}`), ...m.groups.map(G => h('p', {}, h('button', { type: 'button', style: `border-color:${G.color};color:${G.color};font-weight:700`, 'aria-pressed': String(open === G.id), onclick: () => { if (open === G.id) titles.close(); else titles.press(G); stage.ask(); } }, G.text), row(G.rows))), m.loose.length ? h('p', {}, h('span', { class: 'muted' }, 'In no knot: '), row(m.loose)) : null,
        h('p', { class: 'muted' }, 'The knots are handy slices of one cloud, not islands: they stand no further apart than slices of a shapeless cloud would. ', two ? 'Each layer has its own distances, so the radius takes in the same number of shows in both. ' : '', tag({ tag: 'calculated', method: `Distance and knots from the full vectors of this layer (${S.dims} numbers a show): Ward’s method, cut where the groups stand apart most clearly. A name is the words or genres that at least two in five of a knot’s shows have and the others mostly do not.` }))].filter(Boolean) : [])); } });
    const play = h('button', { type: 'button', onclick: () => (stage.playing() ? (exp.halt?.(), exp.touch?.(), stage.stop()) : (exp.replay || (() => stage.play(stage.t() > .5 ? 0 : 1)))()) }, 'Play'), bar = h('input', { type: 'range', min: 0, max: 1000, value: 0, 'aria-label': 'By hand: from the first state to the second', oninput: e => { exp.touch?.(); stage.seek(e.target.value / 1000); } });
    playbar.append(play, bar);
    stage = lab.stage = createStage(hold, { label: 'Shows around the pinned one. The lists below say the same in words.', onpick: i => lab.pick(i), onmenu: (i, x, y) => { tooltip.hide(); ctx.menu.at(MENU, idOf(i ?? pinned()), x, y); }, titles, dim: (rank, n) => falloff(rank, n, focus), onradius: d => { const n = titles.now(); if (n) widen(titles.count() - Math.sign(d)); },
      onhover: i => (i == null ? tooltip.hide() : tooltip.show('show', idOf(i), stage.where(i))),
      onplay: (t, on) => { bar.value = Math.round(t * 1000); const w = on ? 'Pause' : 'Play'; if (play.textContent !== w) play.textContent = w; exp?.tick?.(t, on); if (on) honest.replaceChildren('…'); else later(); },
      onrest: () => check() });
    // On unless the reader or the system says otherwise; kept in the address and on this device.
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, stored = (() => { try { return localStorage.getItem('slate-explorer.idle'); } catch { return null; } })(); stage.idle((get('idle') || stored || (calm ? 'off' : 'on')) === 'on');
    const setIdle = on => { stage.idle(on); const v = on ? 'on' : 'off'; put('idle', v); try { localStorage.setItem('slate-explorer.idle', v); } catch { /* private window: the address keeps it */ } };
    // A hand anywhere in the tab holds the turn; the picture says so for itself.
    const on = (to, type, fn, o) => { to.addEventListener(type, fn, o); offs.push(() => to.removeEventListener(type, fn, o)); }; on(el, 'pointerdown', () => stage.held(true), true); for (const t of ['pointerup', 'pointercancel']) on(window, t, () => stage.held(false), true);
    on(el, 'wheel', stage.touched, { passive: true, capture: true }); on(document.getElementById('tab') || el, 'scroll', stage.scrolled, { passive: true }); on(el, 'input', stage.touched); on(document, 'change', e => { if (e.target.matches?.('select')) stage.answered(e.target); }, true); on(document, 'focusout', () => stage.answered(null), true); on(document, 'pointerdown', e => { if (e.target.matches?.('select')) stage.answered(null); }, true); on(document, 'visibilitychange', stage.touched);
    if (import.meta.env?.DEV) window.__space = { stage, lab, get exp() { return exp; } };
    let soon = 0; const later = () => { clearTimeout(soon); soon = setTimeout(check, 200); };
    // How far the picture can be trusted right now: who is drawn nearest against who is nearest.
    function check() {
      if (dead || !exp || stage.playing()) return; const S = space?.[exp.at?.() ?? 0]; if (!S || exp.quiet) return honest.replaceChildren(); const i = pinned(), { rank } = S.near(i), seen = stage.around(i, 12), n = seen.filter(j => rank[j] <= 50).length;
      if (stage.near()) { const { order, dist } = S.near(i), usual = dist[order[order.length >> 1]]; return honest.replaceChildren(h('b', {}, `Even the nearest, ${lab.name(order[0])}, is ${Math.round(100 * dist[order[0]] / usual)}% as far away as the usual show. `), `Distances from the centre are now the true ones, so what only looked near has gone out; the ${S.rows.length} shows form a shell with few in between. Which way a show lies still depends on the axes. `, tag({ tag: 'calculated', method: `Straight-line distance between full vectors of length 1 in this layer (${S.dims} numbers a show); the angle gives the same order.` })); }
      honest.replaceChildren(h('b', {}, `${n} of the 12 shows`), ` drawn nearest to ${lab.name(i)} right now are among its 50 truly nearest. `, n < 9 ? 'The others only look near: they differ in directions this picture leaves out.' : '', ' ', tag({ tag: 'calculated', method: `True nearness: the angle between the full vectors of this layer (${S.dims} numbers a show). Drawn nearness: distance on the screen as it stands.` }));
    }

    const search = h('input', { type: 'search', class: 'space-find', 'aria-label': 'Pin a show', oninput: () => found() });
    function found() {
      const q = plain(search.value), parts = q.split(' '); if (q.length < 2) return hits.replaceChildren(); const score = i => { const t = plain(lab.name(i)); return t === q ? 0 : t.startsWith(q) ? 1 : t.includes(q) ? 2 : 3; };
      const got = p.shows.flatMap((x, i) => (parts.every(w => plain(x.title).includes(w)) ? [i] : [])).sort((a, b) => score(a) - score(b) || lab.name(a).length - lab.name(b).length).slice(0, 8);
      hits.replaceChildren(...(got.length ? got.map(i => h('button', { type: 'button', onclick: () => { search.value = ''; found(); lab.pick(i); } }, `${lab.name(i)}${lab.year(i) ? ` (${lab.year(i)})` : ''}`)) : [h('span', { class: 'muted' }, 'Not among these shows.')]));
    }
    const toggle = (text, on, fn, title) => h('button', { type: 'button', 'aria-pressed': String(on), title, onclick: () => { fn(!on); drawTop(); } }, text); let trails = true;
    function drawTop() {
      search.placeholder = `Pinned: ${lab.name(pinned())}`;
      top.replaceChildren(search, ...(exp?.wants?.includes('layer') ? [picker('Placed by', placed(sp.layers), layerOf(store.get().layer), v => store.set({ layer: v }))] : []), ...(exp?.extra?.() || []));
      look.replaceChildren(exp?.nofar ? '' : toggle('True distance', stage.near(), on => stage.near(on), 'Put every show at its true distance from the pinned one'), exp?.plain ? '' : toggle('Idle turn', stage.idle(), setIdle, 'Turns slowly by itself. Waits while you move things, then goes on.'), toggle('Trails', trails, on => { trails = on; stage.trails(on); }),
        exp?.colours === false ? '' : picker('Colour', [['near', 'true nearness'], ['groups', 'groups of the layer']], lab.colour(), v => put('colour', v === 'near' ? null : v)), h('button', { type: 'button', onclick: () => stage.home() }, 'Reset view'));
    }
    function drawTabs() { const now = EXPERIMENTS.find(x => x[0] === get('do')) || EXPERIMENTS[0]; tabsBar.replaceChildren(...EXPERIMENTS.map(([id, text]) => h('button', { type: 'button', 'aria-pressed': String(id === now[0]), onclick: () => put('do', id === EXPERIMENTS[0][0] ? null : id) }, text))); return now; }
    const keyOf = () => lab.key(legend(lab.colour() === 'groups' ? ['Colours are the 8 large groups of this layer, found in the full vectors. Large dots: truly near.'] : [[swatch(RANK.near), '12 truly nearest'], [swatch(RANK.close), 'to 50'], [swatch(RANK.wide), 'to 200'], [swatch(RANK.rest), 'all others']]));
    const nearList = S => { const i = pinned(), { order } = S.near(i); lab.list(h('h2', {}, `Truly nearest to ${lab.name(i)}`), order.slice(0, 12).map(button), h('p', { class: 'muted' }, 'Tap a show, here or in the picture, to look from there.')); };
    Object.assign(lab, { nearList, keyOf });

    let running = '', space = null, turn = 0;
    async function draw(changed) {
      const [id, , make] = drawTabs(), mine = ++turn;
      if (running !== id) { exp?.end?.(); exp = make(lab); running = id; own.replaceChildren(exp.controls || ''); under.replaceChildren(exp.under || ''); words.replaceChildren(exp.caption || ''); el.classList.toggle('says', !!exp.caption); below.replaceChildren(); hits.replaceChildren(); said.replaceChildren(); space = null; }
      drawTop(); const need = exp.layers?.() || [layerOf(store.get().layer)], got = await Promise.all(need.map(sp.layer)); if (dead || mine !== turn) return;
      const i = pinned(), gone = got.find(S => !S.has[i]); if (gone) { said.replaceChildren(`${lab.name(i)} has no text for ${NAMES[gone.id]}, so it has no place there. Pin another show or choose another layer.`); exp.bare?.(got[0].id); stage.box.classList.add('stale'); honest.replaceChildren(); knotList.replaceChildren(); counts.replaceChildren(); below.replaceChildren(); return; }
      stage.box.classList.remove('stale');
      space = got; if (exp.colours !== false) keyOf(); if (!exp.lists) nearList(got[0]); exp.pose(got, i, changed); sharpBox.hidden = id === 'flows'; drawTop(); later();
    }
    { const n = Math.round(+get('radius')); if (n >= LEAST && n <= MOST) titles.count(n); rad.value = titles.count(); titles.set(get('titles') !== 'off'); ringed(); }
    const fail = e => { console.error(e); said.replaceChildren(h('span', { class: 'error' }, e.message)); };
    const sign = st => JSON.stringify([st.sel, st.layer, Object.entries(st.filters).filter(([k]) => /^space\./.test(k) && !['space.axes', 'space.radius', 'space.titles', 'space.idle', 'space.focus'].includes(k)).sort()]); let seen = sign(store.get());      // what the picture depends on; the axes save themselves
    stop = store.subscribe((st, ch) => { if (st.tab === 'space' && ch.some(k => k === 'sel' || k === 'layer' || k === 'filters')) { const s = sign(st); if (s !== seen) { seen = s; draw(ch).catch(fail); } } });
    draw([]).catch(fail);
  }
  return () => { dead = true; stop?.(); offs.forEach(f => f()); exp?.end?.(); stage?.destroy(); };
}
