// The controls of a view: one description, two shapes. On a desktop a row of buttons with a popover under each; on a phone a bar at the
// bottom of the screen whose sheets cover the lower part, so the picture stays where it is and visibly reacts.
//
//   const bar = createBar(host, { start: [find], end: [fit], groups: [...] });
//   group = { id, label, draw, value, count, side, phone, quiet }
//     draw()   the controls, as nodes. Runs when the panel opens and on every refresh(); keyboard focus is kept (see redraw in dom.js).
//     value()  what is chosen now, shown on the button: “Placed by Whole story”
//     count()  how many are on: “Filters (2)”
//     side     'right' puts it at the end of the row on a desktop
//     phone    true: a button of its own at the bottom. The others share one, More, each under its label.
//   bar.refresh()  after any change of state    bar.open(id)  bar.close()  bar.destroy()  when the tab goes
//
//   const chips = createChips(host, ctx.menu);      an item with kind and id opens its context menu
//   chips.draw({ shown: 258, of: 3746, what: 'shows', items: [{ label: 'BBC', off: fn }], clear: fn })
//     What is on, each with a way out. The count is read aloud when it changes. clear is offered when there is something to clear.
import { h, redraw } from './dom.js';

const NARROW = matchMedia('(max-width: 760px)');

export function createBar(host, { start = [], end = [], groups }) {
  const row = h('div', { class: 'bar' }), foot = h('div', { class: 'bar-foot', role: 'toolbar', 'aria-label': 'Controls' }), panel = h('div', { class: 'bar-panel', hidden: true });
  let on = null, small = NARROW.matches;
  const own = () => groups.filter(g => g.phone), rest = () => groups.filter(g => !g.phone);
  const entries = () => (small ? [...own(), ...(rest().length ? [{ id: 'more', label: 'More', parts: rest() }] : [])] : groups);
  const words = g => { const n = g.count?.() || g.parts?.reduce((a, x) => a + (x.count?.() || 0), 0) || 0, v = small ? null : g.value?.(); return [v ? h('span', { class: 'bar-label' }, `${g.label} `) : g.label, v || '', n ? ` (${n})` : '', small ? '' : ' ▾']; };
  const button = g => h('button', { type: 'button', 'data-k': `bar:${g.id}`, 'aria-haspopup': 'dialog', 'aria-expanded': String(on === g.id), onclick: () => (on === g.id ? close(true) : open(g.id)) }, words(g));
  const buttonOf = id => [...(small ? foot : row).querySelectorAll('[data-k]')].find(b => b.dataset.k === `bar:${id}`);

  function place() {
    if (small || !on) { panel.style.left = panel.style.top = panel.style.maxHeight = ''; return; }
    const b = buttonOf(on)?.getBoundingClientRect(); if (!b) return;
    panel.style.left = `${Math.max(8, Math.min(b.left, innerWidth - panel.offsetWidth - 8))}px`; panel.style.top = `${b.bottom + 4}px`; panel.style.maxHeight = `${innerHeight - b.bottom - 12}px`;
  }
  function refresh() {
    const l = entries(); if (on && !l.some(g => g.id === on)) on = null;
    if (small) { redraw(row, ...start, ...end); redraw(foot, ...l.map(button)); }
    else redraw(row, ...start, ...l.filter(g => g.side !== 'right').map(button), h('span', { class: 'bar-gap' }), ...l.filter(g => g.side === 'right').map(button), ...end);
    foot.hidden = !small; const g = l.find(x => x.id === on); panel.hidden = !g; panel.className = `bar-panel ${small ? 'sheet' : 'popover'}`;
    if (!g) return panel.replaceChildren();
    panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-label', g.label);
    redraw(panel, h('div', { class: 'bar-title' }, h('strong', {}, g.label), h('button', { type: 'button', 'data-k': 'bar-close', 'aria-label': `Close ${g.label}`, onclick: () => close(true) }, '×')),
      ...(g.parts ? g.parts.map(x => h('section', {}, h('h3', {}, x.label), x.draw())) : [h('section', {}, g.draw())]));
    place();
  }
  function open(id) {
    on = entries().some(g => g.id === id) ? id : 'more'; panel.scrollTop = 0; refresh();
    [...panel.querySelectorAll('select, input, button')].find(x => x.dataset.k !== 'bar-close')?.focus({ preventScroll: true });
  }
  // Does not rebuild the row: this can run between the press and the release of a click on it.
  function close(refocus = false) {
    if (!on) return; const b = buttonOf(on); on = null; panel.hidden = true; panel.replaceChildren(); b?.setAttribute('aria-expanded', 'false');
    if (refocus) b?.focus({ preventScroll: true });
  }

  // A popover goes away with a click elsewhere. A sheet stays, so the picture can be watched and touched while it is open.
  const outside = e => { if (on && !small && e.target instanceof Element && !e.target.closest('.menu') && !panel.contains(e.target) && !e.target.closest('[data-k^="bar:"]')) close(); };
  const key = e => { if (e.key !== 'Escape' || !on || e.defaultPrevented || document.querySelector('dialog[open], .menu')) return; e.preventDefault(); e.stopPropagation(); close(true); };
  const size = () => { if (small !== NARROW.matches) { small = NARROW.matches; close(); refresh(); } else place(); };
  addEventListener('pointerdown', outside, true); addEventListener('keydown', key, true); addEventListener('resize', size);
  const card = () => { if (small) close(); }; addEventListener('slate:card', card); // a card just opened where the sheet is
  host.append(row); const app = document.getElementById('app'); app.append(foot, panel);
  refresh();
  return { refresh, open, close, isOpen: () => on, destroy() { removeEventListener('pointerdown', outside, true); removeEventListener('keydown', key, true); removeEventListener('resize', size); removeEventListener('slate:card', card); row.remove(); foot.remove(); panel.remove(); } };
}

export function createChips(host, menu) {
  const count = h('strong', { role: 'status' }), list = h('span', { class: 'chips-list' }), box = h('div', { class: 'chips-line' }, count, list);
  host.append(box);
  return {
    draw({ shown, of, what = 'shows', items = [], clear }) {
      const n = x => x.toLocaleString('en'), text = shown == null ? '' : shown === of || of == null ? `${n(shown)} ${what}` : `${n(shown)} of ${n(of)} ${what}`;
      if (count.textContent !== text) count.textContent = text; // the same words again would be read aloud again
      const was = [...list.querySelectorAll('button')].indexOf(document.activeElement), l = items.filter(Boolean);
      redraw(list, ...l.map(x => (x.kind && menu ? b => menu.label(b, x.kind, x.id) : b => b)(h('button', { type: 'button', class: 'chip', 'data-k': `chip:${x.label}`, 'aria-label': `Remove ${x.label}`, onclick: x.off }, x.label, h('span', { 'aria-hidden': 'true' }, ' ×')))),
        l.length && clear ? h('button', { type: 'button', class: 'chip-clear', 'data-k': 'chips-clear', onclick: clear }, 'Clear all') : null);
      // The chip that had the focus is gone: go to the one now in its place.
      if (was >= 0 && !list.contains(document.activeElement)) { const b = [...list.querySelectorAll('button')]; if (b.length) b[Math.min(was, b.length - 1)].focus({ preventScroll: true }); else { box.tabIndex = -1; box.focus({ preventScroll: true }); } }
    },
    destroy: () => box.remove(),
  };
}
