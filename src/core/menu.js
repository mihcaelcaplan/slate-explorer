// The context menu. It knows nothing about shows or groups: whoever provides the actions does.
//
//   ctx.menu.provide((kind, id) => ({ title, items }) or null) -> stop   actions for a label. Several providers are joined in order.
//   ctx.menu.label(el, kind, id)      a DOM label: right-click, long press, menu key and Shift+F10 open its menu. Returns el.
//   ctx.menu.at(kind, id, x, y, from) for the map: hand it to the renderer as onmenu. from: element that gets the focus back.
//   ctx.menu.open({ title, items, x, y, from })    a menu of your own
//   ctx.menu.close()                  call it when the view moves
//
// item: { label, run, on, note }. on: true or false makes it a tick. A null or false item is left out: use that for what cannot apply.
// '-' draws a line between items. Nothing to do: no menu opens, and the browser's own is left alone.
import { h } from './dom.js';

const LONG = 500, SLIP = 10; // ms held, px of finger movement allowed

export function createMenu() {
  const providers = new Set();
  let box = null, back = null, cameFrom = 0, touching = false, wait = false; // wait: opened under a finger that is still down
  addEventListener('pointerdown', e => { touching = e.pointerType !== 'mouse'; wait = false; }, true);
  for (const t of ['pointerup', 'pointercancel']) addEventListener(t, () => { touching = false; }, true);
  // That finger's release is neither a pick nor a click elsewhere, and leaves the focus in the menu.
  addEventListener('mousedown', e => { if (box && wait) e.preventDefault(); }, true);
  addEventListener('click', e => { if (box && wait) { wait = false; e.preventDefault(); e.stopPropagation(); } }, true);

  function close(refocus = false) {
    if (!box) return;
    const b = box, to = back; box = back = null; b.remove();
    if (refocus && to?.isConnected) to.focus({ preventScroll: true });
  }

  function open({ title = '', items = [], x = 0, y = 0, from = document.activeElement }) {
    close();
    const list = items.filter(Boolean).filter((it, i, l) => it !== '-' || (i && i < l.length - 1 && l[i - 1] !== '-'));
    if (!list.some(it => it !== '-')) return false;
    back = from instanceof HTMLElement && from !== document.body ? from : null;
    const pick = it => { close(true); it.run(); };
    box = h('div', { class: 'ctx-menu', role: 'menu', 'aria-label': title || 'Actions' }, title ? h('div', { class: 'ctx-title', role: 'presentation' }, title) : null,
      list.map(it => (it === '-' ? h('hr') : h('button', { type: 'button', tabindex: '-1', role: it.on == null ? 'menuitem' : 'menuitemcheckbox', 'aria-checked': it.on == null ? null : String(!!it.on), onclick: () => pick(it) },
        it.on == null ? null : h('span', { class: 'ctx-tick', 'aria-hidden': 'true' }, it.on ? '✓' : ''), it.label, it.note ? h('span', { class: 'muted' }, ` ${it.note}`) : null))));
    const all = [...box.querySelectorAll('button')];
    box.addEventListener('keydown', e => {
      const i = all.indexOf(document.activeElement), to = { ArrowDown: i + 1, ArrowUp: i < 0 ? -1 : i - 1, Home: 0, End: -1 }[e.key];
      if (to != null) all.at(to % all.length).focus();
      else if (e.key === 'Escape') close(true);
      else if (e.key === 'Tab') close(true);
      else if (e.key.length === 1 && /\S/.test(e.key) && !e.ctrlKey && !e.metaKey) { const k = e.key.toLowerCase(), l = [...all.slice(i + 1), ...all.slice(0, i + 1)]; l.find(b => b.textContent.replace('✓', '').trim().toLowerCase().startsWith(k))?.focus(); return; } else return;
      e.preventDefault(); e.stopPropagation();
    });
    box.addEventListener('contextmenu', e => e.preventDefault());
    (back?.closest('dialog[open]') || document.body).append(box); // what is outside an open dialog cannot be used
    const { offsetWidth: w, offsetHeight: t } = box;
    x = Math.max(0, Math.min(x, innerWidth)); y = Math.max(0, Math.min(y, innerHeight));
    box.style.left = `${Math.max(4, Math.min(x, innerWidth - w - 4))}px`;
    box.style.top = `${Math.max(4, Math.min(y + t + 4 > innerHeight && y - t > 4 ? y - t : y, innerHeight - t - 4))}px`;
    all[0].focus({ preventScroll: true }); wait = touching;
    return true;
  }

  const actions = (kind, id) => {
    let title = ''; const items = [];
    for (const fn of providers) {
      let got = null; try { got = fn(kind, id); } catch (e) { console.error(e); }
      if (!got?.items?.some(Boolean)) continue;
      title ||= got.title; if (items.length) items.push('-'); items.push(...got.items);
    }
    return { title, items };
  };
  const at = (kind, id, x, y, from) => open({ ...actions(kind, id), x, y, from });

  // el opens a menu; find gives [kind, id], read when it opens.
  function label(el, kind, id) {
    let timer = 0, start = null, held = false;
    const under = () => { const r = el.getBoundingClientRect(); return [r.left + Math.min(16, r.width / 2), r.bottom]; };
    const drop = () => { clearTimeout(timer); start = null; };
    el.addEventListener('contextmenu', e => {
      drop();
      if (performance.now() - cameFrom < 700) return e.preventDefault(); // the key or the long press already opened it
      const [x, y] = e.clientX || e.clientY ? [e.clientX, e.clientY] : under();
      if (at(kind, id, x, y, el)) { e.preventDefault(); e.stopPropagation(); cameFrom = performance.now(); if (e.pointerType === 'touch') held = true; }
    });
    el.addEventListener('keydown', e => {
      if (e.key !== 'ContextMenu' && !(e.key === 'F10' && e.shiftKey)) return;
      if (at(kind, id, ...under(), el)) { e.preventDefault(); e.stopPropagation(); cameFrom = performance.now(); }
    });
    el.addEventListener('pointerdown', e => {
      held = false; if (e.pointerType === 'mouse') return;
      start = [e.clientX, e.clientY];
      timer = setTimeout(() => { if (start && at(kind, id, ...start, el)) { held = true; cameFrom = performance.now(); } start = null; }, LONG);
    });
    el.addEventListener('pointermove', e => { if (start && Math.hypot(e.clientX - start[0], e.clientY - start[1]) > SLIP) drop(); });
    for (const t of ['pointerup', 'pointercancel', 'pointerleave']) el.addEventListener(t, drop);
    // The finger coming up after a long press is not a tap, and must not take the focus from the menu.
    el.addEventListener('touchend', e => { if (held && e.cancelable) e.preventDefault(); });
    el.addEventListener('click', e => { if (held) { held = false; e.preventDefault(); e.stopImmediatePropagation(); } }, true);
    el.classList.add('has-menu');
    return el;
  }

  const outside = e => { if (box && !(e.target instanceof Node && box.contains(e.target))) close(); };
  addEventListener('pointerdown', outside, true);
  addEventListener('wheel', outside, { capture: true, passive: true });
  addEventListener('scroll', outside, true);
  addEventListener('resize', () => close());
  addEventListener('popstate', () => close());
  addEventListener('keydown', e => { if (box && e.key === 'Escape') { close(true); e.stopPropagation(); } }, true);

  return { provide(fn) { providers.add(fn); return () => { providers.delete(fn); close(); }; }, label, at, open, close, isOpen: () => !!box };
}
