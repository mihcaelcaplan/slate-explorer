import { h, picker, redraw } from './dom.js';
import { createStore } from './store.js';
import { load } from './data.js';
import { createTooltip } from './tooltip.js';
import { createNotes } from './notes.js';
import { createTaste } from './taste.js';
import { createPool } from './pool.js';
import { createForYou } from './for-you.js';
import { createMenu } from './menu.js';
import { showActions } from './show-actions.js';
import { tabs, ARCHIVE, FRONT, HOME, YEAR } from '../tabs/index.js';

const app = document.getElementById('app');

async function start() {
  const store = createStore();
  const { data, layouts, missing } = await load();
  // An address may name a show from the full rosters, which only Patterns loads; the tooltip says so.

  const gone = ARCHIVE[store.get().tab]; // an old note may point at an archived tab
  if (gone) store.set({ tab: gone.now, filters: gone.filters }, { quiet: true });

  const nav = h('nav', { 'aria-label': 'Tabs' });
  const older = h('details', { class: 'older' });
  addEventListener('click', e => { if (!older.contains(e.target)) older.open = false; });
  older.addEventListener('keydown', e => { if (e.key === 'Escape') { older.open = false; older.querySelector('summary').focus(); } });
  const question = h('p', { class: 'question' });
  const yearBox = h('span');
  const main = h('main', { id: 'tab' });
  const dock = h('aside', { id: 'dock', 'aria-label': 'Pinned shows' });
  const ctx = { data, layouts, store };
  ctx.taste = createTaste();
  ctx.pool = createPool(ctx);
  // The same show and layer in another tab. sel and layer are shared, so going back keeps them too.
  ctx.open = (tab, id) => { const { sel } = store.get(); store.set({ tab, ...(id ? { sel: [...sel.filter(x => x !== id), id] } : {}) }); };
  ctx.menu = createMenu();
  ctx.tooltip = createTooltip(ctx, dock);
  ctx.menu.provide(showActions(ctx));
  ctx.notes = createNotes(ctx);
  ctx.forYou = createForYou(ctx);
  // setup(ctx) of a tab runs once at the start, whichever tab is open: for what must work without it, such as lists carried in the notes export.
  for (const t of tabs) try { t.setup?.(ctx); } catch (e) { console.error(e); }

  app.replaceChildren(
    h('header', {},
      h('div', { class: 'top' }, nav, older, yearBox, h('button', { type: 'button', onclick: () => ctx.forYou.open() }, 'For you'), h('button', { type: 'button', onclick: () => ctx.notes.open() }, 'Note')),
      question),
    h('div', { id: 'body' }, main, ctx.tooltip.grip, dock));

  let clean = null, mounted = null;
  function drawHead(st) {
    const go = t => h('button', { type: 'button', 'aria-current': t.meta.id === mounted ? 'page' : null,
      onclick: () => { older.open = false; store.set({ tab: t.meta.id }); } }, t.meta.title);
    const old = tabs.filter(t => !FRONT.includes(t.meta.id)), here = old.find(t => t.meta.id === mounted);
    nav.replaceChildren(...tabs.filter(t => FRONT.includes(t.meta.id)).map(go));
    older.replaceChildren(h('summary', {}, here ? here.meta.title : ['Older', h('span', { class: 'wide-only' }, ' views')]), h('div', {}, old.map(go)));
    drawYear(st);
  }
  function drawYear(st) {
    // Hidden where it changes nothing. A year already chosen stays in sight, since cards and colours follow it.
    yearBox.hidden = !(YEAR[mounted]?.(st) ?? true) && !st.year;
    redraw(yearBox, picker('Year', data.meta.years.map(y => [y, y]), st.year ?? data.meta.default_year,
      v => store.set({ year: +v === data.meta.default_year ? null : +v })));
  }
  function draw(st, changed) {
    const gone = ARCHIVE[st.tab];
    if (gone) return store.set({ tab: gone.now, filters: gone.filters });
    const tab = tabs.find(t => t.meta.id === st.tab) || tabs[0];
    if (mounted !== tab.meta.id) {
      try { clean?.(); } catch (e) { console.error(e); }
      clean = null; mounted = tab.meta.id;
      const el = h('div', { class: `tab tab-${tab.meta.id}` });
      main.replaceChildren(el);
      main.scrollTop = 0;
      question.hidden = mounted === HOME; // the map needs the room
      question.replaceChildren(h('strong', {}, tab.meta.question), ` Status: ${tab.meta.status}.`);
      // One broken tab must not take the others down.
      try { clean = tab.mount(el, ctx); } catch (e) {
        console.error(e);
        el.replaceChildren(h('p', { class: 'error' }, `This tab failed to draw: ${e.message}`));
      }
      drawHead(st);
    } else if (changed.includes('year') || changed.includes('filters')) drawYear(st);
  }
  if (missing.bundle) main.before(h('p', { class: 'error' }, 'No data yet. Run “npm run data”.'));
  draw(store.get(), []);
  store.subscribe(draw);
}

start().catch(e => { console.error(e); app.textContent = `The app could not start: ${e.message}`; });
