// Pure helpers about evidence. Used by the app and by the data scripts.
export const TAGS = ['fact', 'said', 'judged', 'calculated'];

export const ELEMENTS = ['warmth', 'amusement', 'wonder', 'hope', 'longing', 'grief', 'shame', 'anger', 'dread', 'tension'];
export const LAYERS = ['hook', 'genre', 'engine', 'character_question', 'theme'];

// Evidence for a field, or for the closest parent that covers it ("layers" covers "layers.hook").
export function evidenceFor(record, path) {
  const ev = record?.evidence || {};
  let p = path;
  while (p) {
    if (ev[p]) return ev[p];
    const cut = p.lastIndexOf('.');
    p = cut > 0 ? p.slice(0, cut) : '';
  }
  return null;
}

export const human = s => String(s ?? '').replace(/[_-]/g, ' ');
