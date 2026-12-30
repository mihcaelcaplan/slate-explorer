// Meaning: one map of every show with layer texts. Filters, years, feelings and myths are controls on it, not views of their own.
import { carried } from './groups.js';
import { mount as map } from './wide.js';

export const meta = {
  id: 'meaning', title: 'Meaning',
  question: 'Which concepts sit close together, and what do they make people feel?',
  guess: 'Pairs that are far apart as a whole but close in one layer will teach more than the groups; over time, the gaps between seasons more than any drift.',
  status: 'sketch', verdict: null, covers: ['show', 'season'],
};

// The groups a reader keeps go along in the notes file, whichever tab is open.
export const setup = ctx => { ctx.notes.carry('groups', carried); };

export function mount(el, ctx) {
  // Addresses from when “The 24” and “Over time” were views of their own.
  const old = ctx.store.get().filters['meaning.view'];
  if (old) ctx.store.set({ filters: { 'meaning.view': null, ...(old === 'closeness' ? { 'wide.of': '24' } : old === 'time' ? { 'wide.time': 'on' } : {}) } });
  return map(el, ctx);
}
