// Notes: one sentence plus the address it was made at. Kept in this browser; export to keep them.
import { h } from './dom.js';
const KEY = 'slate-explorer.notes';

export function createNotes({ store }) {
  const read = () => { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch { return []; } };
  const write = l => { localStorage.setItem(KEY, JSON.stringify(l)); draw(); };
  const box = h('dialog', { class: 'notes' });
  document.body.append(box);

  // about: what the note is on, when that is more than the view (a proposal, say). Kept with the sentence.
  let about = null;
  function save(sentence, on = about) {
    const text = String(sentence || '').trim();
    if (text) write([...read(), { at: new Date().toISOString(), tab: store.get().tab, address: location.hash, sentence: text, ...(on ? { about: on } : {}) }]);
  }
  function exportFile() {
    const a = h('a', { href: URL.createObjectURL(new Blob([JSON.stringify(read(), null, 2)], { type: 'application/json' })), download: 'slate-notes.json' });
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }
  function draw() {
    const input = h('input', { name: 'note', placeholder: 'What does this view show you?', autocomplete: 'off', required: true });
    box.replaceChildren(
      h('form', { onsubmit: e => { e.preventDefault(); save(input.value); } },
        h('label', {}, about ? `One sentence on: ${about}` : 'One sentence about the current view', input), h('button', {}, 'Save')),
      h('ul', {}, read().map((n, i) => [n, i]).reverse().map(([n, i]) => h('li', {},
        h('a', { href: n.address, onclick: () => box.close() }, n.sentence), n.about ? h('div', { class: 'muted' }, n.about) : null, ` (${n.tab}, ${n.at.slice(0, 10)}) `,
        h('button', { type: 'button', 'aria-label': 'Delete note', onclick: () => write(read().filter((_, j) => j !== i)) }, '×')))),
      h('div', {}, h('button', { type: 'button', onclick: exportFile, disabled: !read().length }, 'Export to a file'), ' ',
        h('button', { type: 'button', onclick: () => box.close() }, 'Close')));
  }
  return { save, all: read, export: exportFile, open(on = {}) { about = on.about || null; draw(); box.showModal(); } };
}
