// The makers' network: shows on the left, the people who made them on the right.
// Real people linked by work. Characters never appear here.
import { h, s, picker } from '../../core/dom.js';

export function makersNetwork(ctx, st, cards) {
  const { data, store, tooltip } = ctx;
  const id = st.sel.at(-1);
  const range = st.filters['people.range'] || (id ? 'near' : 'repeat');
  const all = Object.values(data.people);
  const showsOf = p => [...new Set(p.shows.map(x => x.show))].filter(x => data.shows[x]);
  let people;
  if (range === 'near' && id) people = all.filter(p => showsOf(p).includes(id));
  else if (range === 'all') people = all;
  else people = all.filter(p => showsOf(p).length > 1 || (p.repeat_collaborators || []).length);
  const shows = [...new Set(people.flatMap(showsOf))];
  // Linked shows next to each other, then each person beside the shows they made.
  const root = Object.fromEntries(shows.map(x => [x, x]));
  const find = x => (root[x] === x ? x : find(root[x]));
  for (const p of people) { const l = showsOf(p); for (const x of l.slice(1)) root[find(x)] = find(l[0]); }
  shows.sort((a, b) => find(a).localeCompare(find(b)) || a.localeCompare(b));
  const mean = p => { const l = showsOf(p).map(x => shows.indexOf(x)); return l.reduce((a, b) => a + b, 0) / (l.length || 1); };
  people.sort((a, b) => mean(a) - mean(b) || a.name.localeCompare(b.name));

  const row = 34, W = 380, H = Math.max(shows.length, people.length, 1) * row + 10;
  const y = (i, n) => 5 + ((i + 0.5) * (H - 10)) / n;
  const sy = Object.fromEntries(shows.map((x, i) => [x, y(i, shows.length)])), py = Object.fromEntries(people.map((p, i) => [p.id, y(i, people.length)]));
  const who = st.who.filter(w => w.startsWith('maker:')).map(w => w.slice(6)).filter(w => data.people[w]);
  const cut = (t, n) => (t.length > n ? `${t.slice(0, n - 1)}…` : t);
  const pairs = new Set(people.flatMap(p => (p.repeat_collaborators || []).filter(c => py[c]).map(c => [p.id, c].sort().join('|'))));

  return [
    h('div', { class: 'controls' }, picker('Show', [...(id ? [['near', `makers of ${data.shows[id].title}`]] : []), ['repeat', 'makers with more than one link'], ['all', 'every maker recorded']], range === 'near' && !id ? 'repeat' : range,
      v => store.set({ filters: { 'people.range': v } }))),
    h('div', { class: 'split' },
      h('div', {}, people.length ? s('svg', { viewBox: `0 0 ${W} ${H}`, class: 'net makers', role: 'group', 'aria-label': 'Makers’ network' },
        people.flatMap(p => showsOf(p).map(x => s('line', { class: `work${who.includes(p.id) || (!who.length && x === id) ? ' on' : ''}`, x1: 140, y1: sy[x], x2: 215, y2: py[p.id] }))),
        [...pairs].map(k => { const [a, b] = k.split('|').map(x => py[x]); return s('path', { class: 'again', d: `M${W - 14},${a} q${Math.min(12, 4 + Math.abs(b - a) / 20)},${(b - a) / 2} 0,${b - a}` }); }),
        shows.map(x => tooltip.bind(s('g', { class: `mshow${st.sel.includes(x) ? ' on' : ''}`, 'data-k': `s-${x}`, 'aria-label': data.shows[x].title },
          s('rect', { x: 0, y: sy[x] - 15, width: 140, height: 30, rx: 3 }), s('text', { x: 6, y: sy[x] + 4 }, cut(data.shows[x].title, 21))), 'show', x)),
        people.map(p => tooltip.bind(s('g', { class: `maker${who.includes(p.id) ? ' on' : ''}`, 'data-k': `m-${p.id}`, 'aria-label': p.name },
          s('rect', { x: 215, y: py[p.id] - 15, width: 150, height: 30, rx: 15 }), s('text', { x: 226, y: py[p.id] + 4 }, cut(p.name, 21))), 'maker', p.id)))
        : h('p', {}, 'No makers recorded for this choice.'),
      h('p', { class: 'muted' }, 'Shows on the left, makers on the right. A line means they made it; a curve on the right means a source calls them repeat collaborators. Linked by work only.')),
      h('div', { class: 'detail' }, who.length ? cards(ctx, st, who.map(w => ['maker', w])) : h('p', { class: 'muted' }, 'Tap a maker for their shows, collaborators and what they have said. Two to compare.'))),
  ];
}
