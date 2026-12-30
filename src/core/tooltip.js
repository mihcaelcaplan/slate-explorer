// The shared tooltip: a floating card on hover, and pinned cards in the dock. Two pins compare.
import { h, redraw, tag } from './dom.js';
import { linesFor } from './lines.js';

const partEl = p => h('span', { class: `part${p.empty ? ' empty' : ''}${p.strong ? ' strong' : ''}` }, p.text, ' ', p.ev ? tag(p.ev) : null);

// Cards side by side: one column per id, one row per line. Also used by the People tab.
export function cards(ctx, st, items, skip = []) {
  const cols = items.map(([kind, id]) => linesFor(ctx, st, kind, id).filter(l => !skip.includes(l.label)));
  const rows = Math.max(0, ...cols.map(c => c.length));
  return h('div', { class: `cards n${items.length}` }, Array.from({ length: rows }, (_, i) =>
    cols.map(c => h('div', { class: 'line' }, c[i] ? [h('span', { class: 'label' }, c[i].label), c[i].parts.map(partEl)] : null))));
}

export function createTooltip(ctx, dock) {
  const { store, data, taste, pool, menu } = ctx, shown = () => dispatchEvent(new Event('slate:card'));
  const titleOf = id => data.shows[id]?.title || data.more?.[id]?.title || pool.find(id)?.title || decodeURIComponent(id.split('/').at(-1)).replaceAll('_', ' ');
  // One tap: like a show, tap again to take it back.
  const like = id => h('button', { type: 'button', class: 'like', 'aria-pressed': String(taste.has(id)), 'aria-label': `Like ${titleOf(id)}`, onclick: () => taste.toggle(id) }, taste.has(id) ? '♥ Liked' : '♡ Like');
  const float = h('div', { class: 'float', role: 'tooltip', hidden: true });
  document.body.append(float);
  const phone = () => matchMedia('(max-width: 760px)').matches;
  let open = !phone() || store.get().tab === 'roster'; // a reopened address shows its tab first
  let justPicked = null; // a redraw puts a new element under the mouse; do not pop up again over it

  function show(kind, id, anchor) {
    if (store.get().sel.includes(id) && kind === 'show') return hide(); // already in the dock
    float.replaceChildren(cards(ctx, store.get(), [[kind, id]]));
    float.hidden = false;
    const r = anchor?.getBoundingClientRect ? anchor.getBoundingClientRect()
      : { left: anchor?.clientX ?? anchor?.x ?? 0, right: anchor?.clientX ?? anchor?.x ?? 0, top: anchor?.clientY ?? anchor?.y ?? 0, bottom: anchor?.clientY ?? anchor?.y ?? 0 };
    const { offsetWidth: w, offsetHeight: t } = float;
    const x = Math.min(Math.max(8, r.left), innerWidth - w - 8);
    const y = r.bottom + 10 + t < innerHeight ? r.bottom + 10 : Math.max(8, r.top - t - 10);
    float.style.transform = `translate(${x}px, ${y}px)`;
  }
  const hide = () => { float.hidden = true; };

  // Pinning again unpins. A third pin pushes out the oldest.
  function pin(kind, id) {
    hide();
    const st = store.get();
    const toggle = (l, v) => (l.includes(v) ? l.filter(x => x !== v) : [...l, v]);
    if (kind === 'show') { open = true; store.set({ sel: toggle(st.sel, id) }); if (store.get().sel.includes(id)) shown(); }
    else store.set({ tab: 'people', who: toggle(st.who.filter(w => w.startsWith(kind)), `${kind}:${id}`) });
  }

  // Hover to read, tap to pin, Enter to pin. Use this instead of wiring events by hand.
  // pick replaces what a tap does, for tabs that show the details themselves.
  function bind(el, kind, id, pick = () => pin(kind, id)) {
    el.addEventListener('pointerenter', e => { if (e.pointerType === 'mouse') { if (justPicked === `${kind}:${id}`) return; justPicked = null; show(kind, id, el); if (kind === 'show') store.set({ hover: id }); } });
    el.addEventListener('pointerleave', () => { hide(); if (el.isConnected) justPicked = null; if (store.get().hover) store.set({ hover: null }); });
    el.addEventListener('click', e => { if (!e.target.closest('a')) { hide(); justPicked = `${kind}:${id}`; pick(); } });
    el.addEventListener('keydown', e => { if (e.target === el && !el.matches('button') && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); hide(); pick(); } });
    if (!el.matches('button')) { el.setAttribute('tabindex', '0'); el.setAttribute('role', 'button'); }
    menu.label(el, kind, id);
    return el;
  }

  // A tab may add to each pinned card: extend(id => node or null, { at, without }) -> stop.
  // at: 'end' (default) or 'top', above makers and cast. without: labels of core lines the tab says itself; 'Nearest' unless told otherwise.
  const extra = new Map();
  function extend(fn, { at = 'end', without = ['Nearest'] } = {}) { extra.set(fn, { at, without }); drawDock(); return () => { extra.delete(fn); drawDock(); }; }
  const added = (id, where) => [...extra].filter(([, o]) => o.at === where).map(([fn]) => { try { return fn(id); } catch (e) { console.error(e); return null; } });
  const addedRow = (sel, where) => { const cols = sel.map(id => added(id, where)); return cols.flat().some(Boolean) ? h('div', { class: `cards n${sel.length}` }, cols.map(c => h('div', { class: 'line' }, c))) : null; };

  // A card for any other label (a group, an axis, a myth, a motif, a slate), one at a time, in the same panel.
  // open({ kind, id, title, draw, onclose }) -> close. draw() returns the content and runs again on every refresh().
  // The one opened last is on top: pinning a show puts the show above it. × and Escape close it; leaving the tab does too.
  let about = null, aboutFirst = false;
  const same = (a, b) => a && b && a.kind === b.kind && a.id === b.id;
  function openCard(card) {
    const old = about; about = card; aboutFirst = true; open = true; hide();
    if (old && old !== card && !same(old, card)) old.onclose?.();
    drawDock(); dock.scrollTop = 0; shown();
    return () => { if (about === card) closeCard(); };
  }
  function closeCard() { const old = about; if (!old) return; about = null; drawDock(); old.onclose?.(); }
  addEventListener('keydown', e => { if (e.key === 'Escape' && about && !e.defaultPrevented && !document.querySelector('dialog[open]')) closeCard(); });
  function aboutCard() {
    let body = null; try { body = about.draw(); } catch (e) { console.error(e); body = h('p', { class: 'error' }, e.message); }
    return h('section', { class: 'about', 'aria-label': about.title },
      h('div', { class: 'dock-bar' }, about.kind ? menu.label(h('strong', { tabindex: '0' }, about.title), about.kind, about.id) : h('strong', {}, about.title), h('button', { type: 'button', class: 'fold', 'data-k': 'about-close', 'aria-label': `Close ${about.title}`, onclick: closeCard }, '×')),
      h('div', { class: 'cards n1' }, h('div', { class: 'line' }, body)));
  }

  // The same show and layer in the other view, and back.
  const elsewhere = st => { const [tab, text] = st.tab === 'space' ? ['meaning', 'Open in Meaning'] : ['space', 'Open in Space'];
    return h('div', { class: `cards n${st.sel.length} elsewhere` }, st.sel.map(id => h('div', {}, h('button', { type: 'button', 'data-k': `${tab}:${id}`, 'aria-label': `${text}: ${titleOf(id)}`, onclick: () => ctx.open(tab, id) }, text)))); };

  // On a phone the panel starts low, so the picture keeps its room; tap or pull the grip for more.
  let tall = false, from = null, pulled = false;
  const grip = h('button', { type: 'button', id: 'dock-grip', hidden: true, onclick: () => { if (pulled) pulled = false; else stretch(!tall); } });
  function stretch(v) { tall = v; dock.classList.toggle('tall', tall); grip.textContent = tall ? '▾ less' : '▴ more'; grip.setAttribute('aria-expanded', String(tall)); grip.setAttribute('aria-label', tall ? 'Make the card lower' : 'Make the card taller'); }
  grip.addEventListener('pointerdown', e => { from = e.clientY; pulled = false; grip.setPointerCapture(e.pointerId); });
  grip.addEventListener('pointerup', e => { const d = from == null ? 0 : e.clientY - from; from = null; pulled = Math.abs(d) > 20; if (pulled) stretch(d < 0); });
  grip.addEventListener('keydown', () => { pulled = false; });
  stretch(false);

  function drawDock() {
    const st = store.get();
    dock.hidden = !st.sel.length && !about;
    if (dock.hidden && tall) stretch(false);
    grip.hidden = dock.hidden || (!open && !about);
    if (dock.hidden) return dock.replaceChildren();
    const pins = !st.sel.length ? null : h('section', { 'aria-label': 'Pinned shows' },
      h('div', { class: 'dock-bar' },
        st.sel.map(id => h('span', { class: 'pin' }, menu.label(h('span', { tabindex: '0' }, titleOf(id)), 'show', id), like(id),
          h('button', { type: 'button', 'aria-label': `Unpin ${titleOf(id)}`, onclick: () => pin('show', id) }, '×'))),
        st.sel.length < 2 ? h('span', { class: 'hint' }, 'pick another to compare') : null,
        h('button', { type: 'button', class: 'fold', 'aria-expanded': String(open), 'data-k': 'fold', onclick: () => { open = !open; drawDock(); } }, open ? 'Fold' : 'Details')),
      open ? [elsewhere(st), addedRow(st.sel, 'top'), cards(ctx, st, st.sel.map(id => ['show', id]), [...extra.values()].flatMap(o => o.without)), addedRow(st.sel, 'end')] : null);
    const card = about && aboutCard();
    redraw(dock, aboutFirst ? [card, pins] : [pins, card]);
  }
  let lastTab = store.get().tab;
  store.subscribe((st, changed) => {
    if (changed.includes('tab') && st.tab !== lastTab) { lastTab = st.tab; hide(); if (phone()) open = false; closeCard(); }
    if (changed.includes('sel') && st.sel.length) aboutFirst = false;
    if (changed.some(k => k !== 'hover' && k !== 'filters')) drawDock();
  });
  taste.subscribe(drawDock);
  // The card's nearest show, and every show that is not one of the 24, come from the pool.
  const need = () => { if (!pool.loaded() && store.get().sel.length) pool.load().then(drawDock, () => {}); };
  store.subscribe((_, changed) => { if (changed.includes('sel')) need(); });
  need();
  drawDock();
  return { grip, titleOf, show, hide, pin, bind, extend, open: openCard, close: closeCard, refresh: drawDock };
}
