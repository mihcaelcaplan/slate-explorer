// Which shows are in view. The choice lives in filters.slate and is shared by all tabs.
// Values: "" (all), "roster:<id>", "platform:<owner>", "studio:<owner>". Platform and studio stay apart.
import { picker } from './dom.js';

export function showsIn(data, value) {
  if (!value) return Object.keys(data.shows);
  const cut = value.indexOf(':'), kind = value.slice(0, cut), id = value.slice(cut + 1);
  return kind === 'roster' ? data.meta.rosters.find(r => r.id === id)?.shows || []
    : data.meta.slates.find(s => s.kind === kind && s.id === id)?.shows || [];
}

export function slatePicker({ data, store }) {
  const opts = [['', 'All shows'], ...data.meta.rosters.map(r => [`roster:${r.id}`, `${r.name} (${r.shows.length})`]),
    ...data.meta.slates.filter(s => s.kind === 'platform' && !data.meta.rosters.some(r => r.name === s.id)).map(s => [`platform:${s.id}`, `Platform: ${s.id} (${s.shows.length})`]),
    ...data.meta.slates.filter(s => s.kind === 'studio').sort((a, b) => b.shows.length - a.shows.length).map(s => [`studio:${s.id}`, `Studio: ${s.id} (${s.shows.length})`])];
  return picker('Slate', opts, store.get().filters.slate || '', v => store.set({ filters: { slate: v || null } }));
}
