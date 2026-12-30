// A real show's premise without its title and cast: the generator and the readers need the story, not the names.
export function premise(x, words = 110) {
  const names = s => (x.cast || []).filter(n => s.includes(n)).length + (/\b(co-?stars?|starring|portrayed by|played by)\b/i.test(s) ? 2 : 0);
  const t = x.text.split(/(?<=[.!?])\s+(?=[A-Z])/).filter(s => names(s) < 2).join(' ').replace(/\s*\((?:[A-ZÀ-Þ][^()]*)\)/g, '').replace(/\s+/g, ' ').trim();
  const cut = t.replace(new RegExp(x.title.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'g'), 'The series').split(' ');
  return cut.length > words ? `${cut.slice(0, words).join(' ')} …` : cut.join(' ');
}
