// h('div', { class: 'x', onclick: fn }, 'text', node, [nodes])  ·  s() does the same for SVG.
function make(el, attrs, kids) {
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? '' : v);
  }
  el.append(...kids.flat(Infinity).filter(k => k != null && k !== false && k !== ''));
  return el;
}
export const h = (tag, attrs, ...kids) => make(document.createElement(tag), attrs, kids);
export const s = (tag, attrs, ...kids) => make(document.createElementNS('http://www.w3.org/2000/svg', tag), attrs, kids);

// A labelled <select>. options: [[value, label], …]
export function picker(label, options, value, onpick) {
  const sel = h('select', { 'data-k': label, onchange: e => onpick(e.target.value) },
    options.map(([v, t]) => h('option', { value: v, selected: String(v) === String(value ?? '') }, t)));
  return h('label', { class: 'picker' }, h('span', {}, label), sel);
}

const safeUrl = u => (/^https?:\/\//i.test(u || '') ? u : null);

// Evidence tag. Tap it to read where the value came from.
export function tag(ev, { open = false } = {}) {
  if (!ev) return h('span', { class: 'ev missing', title: 'No evidence recorded' }, 'no tag');
  const url = safeUrl(ev.source) || safeUrl(ev.source_url);
  const detail = h('span', { class: 'ev-detail', hidden: !open },
    [ev.by, ev.date, ev.reason, ev.method].filter(Boolean).join(' · '),
    ' ', url ? h('a', { href: url, target: '_blank', rel: 'noopener' }, new URL(url).hostname.replace(/^www\./, '')) : (ev.source || ''));
  const b = h('button', {
    type: 'button', class: `ev ${ev.tag}`, 'aria-expanded': String(open),
    title: ev.reason || ev.method || ev.source || ev.tag,
    onclick: e => { e.stopPropagation(); detail.hidden = !detail.hidden; b.setAttribute('aria-expanded', String(!detail.hidden)); },
  }, ev.tag);
  return h('span', { class: 'ev-wrap' }, b, detail);
}

// What an element is called, to find it again after a redraw: data-k if it has one, else its tag and its words.
// Give data-k to a control whose words change (“Show flat”, “Show in 3D”) and to a slider. A picker has it already.
const wordsOf = x => x.getAttribute('aria-label') || (x.matches('input, select, textarea') ? x.closest('label')?.textContent || x.placeholder || x.name : x.textContent);
const keyOf = x => (x.dataset.k != null ? `k:${x.dataset.k}` : `${x.localName}:${wordsOf(x).trim()}`);
const CAN = 'button, select, input, textarea, a[href], summary, [tabindex]';

// Redraws el without losing the keyboard focus, the place of the text cursor, or the scroll of any .scroll box.
export function redraw(el, ...kids) {
  const on = el !== document.activeElement && el.contains(document.activeElement) ? document.activeElement : null, k = on && keyOf(on);
  const nth = on ? [...el.querySelectorAll(CAN)].filter(x => keyOf(x) === k).indexOf(on) : 0, caret = on?.matches('input[type=search], input[type=text], input:not([type])') ? [on.selectionStart, on.selectionEnd] : null;
  const at = [...el.querySelectorAll('.scroll')].map(x => [x.scrollLeft, x.scrollTop]);
  el.replaceChildren(...kids.flat(Infinity).filter(Boolean));
  el.querySelectorAll('.scroll').forEach((x, i) => { [x.scrollLeft, x.scrollTop] = at[i] || [0, 0]; });
  if (!on || document.activeElement === on) return; // on itself may have been put back
  const l = [...el.querySelectorAll(CAN)].filter(x => keyOf(x) === k), to = l[nth] || l[0];
  to?.focus({ preventScroll: true });
  if (to && caret) try { to.setSelectionRange(...caret); } catch { /* not a text field */ }
}
