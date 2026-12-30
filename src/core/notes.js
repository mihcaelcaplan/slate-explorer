// Notes: one sentence plus the address it was made at. Kept in this browser; export to keep them.
// The export also carries the liked and seen shows: { notes: [...], liked: [{ id, title, at }], seen: [...] },
// and any list a tab carries: carry('groups', { get, set }) -> stop. get() returns the list for the file; set(list) merges one read from a file.
// Call it from the tab's setup(ctx), so the list travels whichever tab is open.
import { h } from './dom.js';
const KEY = 'slate-explorer.notes';

export function createNotes({ store, taste, pool }) {
  const read = () => { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch { return []; } };
  const write = l => { localStorage.setItem(KEY, JSON.stringify(l)); draw(); };
  const box = h('dialog', { class: 'notes' });
  document.body.append(box);

  const carried = new Map();
  function carry(key, c) {
    if (['notes', 'liked', 'seen'].includes(key)) throw new Error(`“${key}” is taken in the notes file.`);
    carried.set(key, c);
    return () => { if (carried.get(key) === c) carried.delete(key); };
  }

  // Adds an exported file to what is here; nothing is replaced. Returns one line on what happened.
  function merge(file) {
    const d = Array.isArray(file) ? { notes: file } : file; // the first exports were a bare list of notes
    if (!d || typeof d !== 'object') throw new Error('not a notes file');
    const known = ['notes', 'liked', 'seen', ...carried.keys()].filter(k => Array.isArray(d[k]));
    if (!known.length) throw new Error('no notes, marks or groups in it');
    const same = n => `${n.at}|${n.sentence}`, had = new Set(read().map(same)), said = [], text = v => (typeof v === 'string' ? v : '');
    // An address is a link here, so only one inside this page is taken.
    const fresh = (Array.isArray(d.notes) ? d.notes : []).filter(n => text(n?.sentence).trim()).map(n => ({ at: text(n.at), tab: text(n.tab), address: text(n.address).startsWith('#') ? n.address : '#', sentence: n.sentence, ...(text(n.about) ? { about: n.about } : {}) }))
      .filter(n => !had.has(same(n)) && had.add(same(n)));
    if (fresh.length) write([...read(), ...fresh].sort((a, b) => (a.at < b.at ? -1 : a.at > b.at ? 1 : 0)));
    const marks = taste.merge(d);
    said.push(`Added ${fresh.length} note${fresh.length === 1 ? '' : 's'} and ${marks} marked show${marks === 1 ? '' : 's'}.`);
    for (const [k, c] of carried) if (Array.isArray(d[k])) try { c.set(d[k]); said.push(`Read ${d[k].length} ${k}.`); } catch (e) { console.error(e); said.push(`Could not read the ${k}.`); }
    const left = Object.keys(d).filter(k => !known.includes(k) && Array.isArray(d[k]) && d[k].length);
    if (left.length) said.push(`Not read: ${left.join(', ')}.`);
    return said.join(' ');
  }
  let told = '';
  async function readFile(f) {
    if (!f) return;
    try { told = merge(JSON.parse(await f.text())); } catch (e) { told = `Could not read ${f.name}: ${e instanceof SyntaxError ? 'it is not a notes file' : e.message}. Nothing was changed.`; }
    draw();
  }

  // about: what the note is on, when that is more than the view (a proposal, say). Kept with the sentence.
  let about = null;
  function save(sentence, on = about) {
    const text = String(sentence || '').trim();
    if (text) write([...read(), { at: new Date().toISOString(), tab: store.get().tab, address: location.hash, sentence: text, ...(on ? { about: on } : {}) }]);
  }
  const everything = () => ({ notes: read(), ...Object.fromEntries(Object.entries(taste.marks()).map(([k, l]) => [k, l.map(x => ({ title: pool.find(x.id)?.title, ...x }))])), ...Object.fromEntries([...carried].map(([k, c]) => [k, c.get()])) });
  const filled = () => read().length || taste.list().length || taste.seen.list().length || [...carried.values()].some(c => c.get()?.length);
  function exportFile() {
    const a = h('a', { href: URL.createObjectURL(new Blob([JSON.stringify(everything(), null, 2)], { type: 'application/json' })), download: 'slate-notes.json' });
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }
  function draw() {
    const pick = h('input', { type: 'file', accept: '.json,application/json', hidden: true, onchange: e => readFile(e.target.files[0]) });
    const input = h('input', { name: 'note', placeholder: 'What does this view show you?', autocomplete: 'off', required: true });
    box.replaceChildren(
      h('form', { onsubmit: e => { e.preventDefault(); save(input.value); } },
        h('label', {}, about ? `One sentence on: ${about}` : 'One sentence about the current view', input), h('button', {}, 'Save')),
      h('ul', {}, read().map((n, i) => [n, i]).reverse().map(([n, i]) => h('li', {},
        h('a', { href: n.address, onclick: () => box.close() }, n.sentence), n.about ? h('div', { class: 'muted' }, n.about) : null, ` (${n.tab}, ${n.at.slice(0, 10)}) `,
        h('button', { type: 'button', 'aria-label': 'Delete note', onclick: () => write(read().filter((_, j) => j !== i)) }, '×')))),
      h('div', {}, h('button', { type: 'button', onclick: exportFile, disabled: !filled() }, 'Export notes, likes and groups'), ' ',
        pick, h('button', { type: 'button', onclick: () => pick.click() }, 'Read a file'), ' ',
        h('button', { type: 'button', onclick: () => box.close() }, 'Close')),
      h('p', { role: 'status', class: 'muted' }, told));
  }
  return { save, all: read, carry, merge, export: exportFile, open(on = {}) { told = ''; about = on.about || null; draw(); box.showModal(); } };
}
