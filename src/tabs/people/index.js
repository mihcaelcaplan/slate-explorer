import { h, s, tag, picker, redraw } from '../../core/dom.js';
import { cards } from '../../core/tooltip.js';
import { evidenceFor, human } from '../../core/evidence.js';
import { spoilerGate, tieSpoiler, tieStrength } from '../../core/lines.js';
import { makersNetwork } from './makers.js';
import './style.css';

export const meta = {
  id: 'people', title: 'People', question: 'Which relationship keeps the show going?',
  guess: 'One tie per show carries most of the feeling, and the same shapes return under different genres.',
  status: 'sketch', verdict: null, covers: ['show', 'character', 'maker'],
};

const PROFILE = [['who', 'Who'], ['wants', 'Wants'], ['lacks', 'Lacks'], ['contradiction', 'Contradiction'], ['job_in_engine', 'Job in the engine'], ['change', 'Change'], ['summary', 'Summary']];
const tieKey = t => `${t.from}~${t.to}`;
const tieEv = (t, f) => (t.tag ? t : evidenceFor(t, f) || evidenceFor(t, 'ties'));

export function mount(el, ctx) {
  const { data, store, tooltip } = ctx;
  const setFilter = f => store.set({ filters: f });

  const hidden = n => h('span', { class: 'empty' }, `Hidden: gives away season ${n}. `, h('button', { type: 'button', onclick: () => store.set({ spoilers: n }) }, `I have seen season ${n}`));

  function profile(showId, c, seen) {
    return h('section', { class: 'profile' }, h('h3', {}, c.name),
      PROFILE.map(([f, label]) => {
        const g = spoilerGate(c, f, seen);
        return h('p', {}, h('span', { class: 'label' }, label), g.hidden ? hidden(g.season) : g.value ? [g.value, ' ', tag(evidenceFor(c, f) || evidenceFor(c, 'characters'))] : h('span', { class: 'empty' }, 'empty'));
      }));
  }

  function tieCard(t, name, seen) {
    const [a, b] = [name(t.from), name(t.to)];
    const head = h('h3', {}, `${a} and ${b}`);
    if (tieSpoiler(t) > seen) return h('section', { class: 'profile' }, head, h('p', {}, hidden(tieSpoiler(t))));
    const row = (label, f, text) => text && h('p', {}, h('span', { class: 'label' }, label), text, ' ', tag(tieEv(t, f)));
    const scores = els => h('span', { class: 'scores' }, Object.entries(els || {}).map(([e, n]) => [e, typeof n === 'number' ? n : n?.score]).filter(([, n]) => n).sort((x, y) => y[1] - x[1]).map(([e, n]) => h('span', {}, `${e} ${n}`)));
    const power = { from: `${a} holds more power`, to: `${b} holds more power` }[t.power] || (/^(equal|both|even|balanced)$/.test(t.power) ? 'Even' : t.power);
    return h('section', { class: 'profile' }, head,
      row('Bond', 'bond', t.bond),
      h('div', { class: 'both' },
        h('div', {}, row(`${a} feels, about ${b}`, 'from_feels', t.from_feels), scores(t.from_elements)),
        h('div', {}, row(`${b} feels, about ${a}`, 'to_feels', t.to_feels), scores(t.to_elements))),
      row('Power', 'power', power), row('Open question', 'open_question', t.open_question),
      t.shift && h('p', {}, h('span', { class: 'label' }, 'Shift'), t.shift.season > seen ? hidden(t.shift.season) : [`Season ${t.shift.season}: ${t.shift.how} `, tag(tieEv(t, 'shift'))]),
      row('Shape, names stripped', 'shape', t.shape));
  }

  function network(showId, st, who, tieId) {
    const cast = data.characters[showId], ties = data.ties[showId] || [], seen = st.spoilers;
    const W = 400, H = 340, R = 118, r = 24;
    const at = Object.fromEntries(cast.map((c, i) => { const a = (i / cast.length) * 2 * Math.PI - Math.PI / 2; return [c.id, { x: W / 2 + R * 1.15 * Math.cos(a), y: H / 2 - 8 + R * Math.sin(a) }]; }));
    const short = n => { const w = n.split(/\s+/); return w.at(-1).length > 2 ? w.at(-1) : w[0]; }; // "Mark S." is Mark
    const labels = cast.map(c => short(c.name)); // first names when surnames repeat, as in a family
    const label = (c, i) => (labels.filter(l => l === labels[i]).length > 1 ? c.name.replace(/^(Dr\.?|Queen|King|Prince|Princess|Ser)\s+/i, '').split(/\s+/)[0] : labels[i]);
    const pickTie = t => store.set({ who: [], filters: { 'people.tie': tieId === tieKey(t) ? null : tieKey(t) } });
    return s('svg', { viewBox: `0 0 ${W} ${H}`, class: 'net', role: 'group', 'aria-label': `Character network for ${data.shows[showId].title}` },
      ties.filter(t => at[t.from] && at[t.to]).map(t => {
        const a = at[t.from], b = at[t.to], hid = tieSpoiler(t) > seen, on = tieId === tieKey(t);
        const k = 0.42, mx = a.x + (b.x - a.x) * k, my = a.y + (b.y - a.y) * k; // off the middle, where lines cross
        return s('g', { class: `tie${hid ? ' hid' : ''}${on ? ' on' : ''}`, tabindex: 0, role: 'button', 'data-k': tieKey(t), 'aria-label': `Tie between ${human(t.from)} and ${human(t.to)}${hid ? ', hidden' : `, ${t.bond}`}`,
          onclick: () => pickTie(t), onkeydown: e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pickTie(t); } } },
        s('line', { x1: a.x, y1: a.y, x2: b.x, y2: b.y, class: 'hit' }),
        s('line', { x1: a.x, y1: a.y, x2: b.x, y2: b.y, class: 'vis', 'stroke-width': hid ? 1.5 : 1.5 + Math.min(6, tieStrength(t) / 3) }),
        s('text', { x: mx, y: my + 4, 'text-anchor': 'middle' }, hid ? '?' : t.bond));
      }),
      cast.map((c, i) => tooltip.bind(s('g', { class: `who${who.includes(c.id) ? ' on' : ''}`, 'data-k': c.id, 'aria-label': c.name },
        s('circle', { cx: at[c.id].x, cy: at[c.id].y, r }),
        s('text', { x: at[c.id].x, y: at[c.id].y + r + 14, 'text-anchor': 'middle' }, label(c, i))), 'character', `${showId}/${c.id}`, () => {
        const key = `character:${showId}/${c.id}`, mine = who.map(w => `character:${showId}/${w}`);
        store.set({ who: mine.includes(key) ? mine.filter(w => w !== key) : [...mine, key], filters: { 'people.tie': null } });
      })));
  }

  function hiddenNote(ties, seen) {
    const later = ties.map(tieSpoiler).filter(n => n > seen).sort((a, b) => a - b);
    return later.length ? h('p', {}, `${later.length} of ${ties.length} ties are hidden because they give something away. `,
      h('button', { type: 'button', 'data-k': 'seen-all', onclick: () => store.set({ spoilers: later.at(-1) }) }, `Show all: I have seen season ${later.at(-1)}`)) : null;
  }

  function characters(st) {
    const have = Object.keys(data.characters).filter(id => data.shows[id]);
    const id = st.sel.at(-1);
    const choose = h('div', { class: 'choices' }, have.map(x => h('button', { type: 'button', 'data-k': `go-${x}`, onclick: () => store.set({ sel: [x], who: [], filters: { 'people.tie': null } }) }, data.shows[x].title)));
    if (!id) return [h('p', {}, 'Pick a show. These have characters recorded:'), choose];
    if (!data.characters[id]) return [h('p', {}, `${data.shows[id].title} is picked, but its characters are not recorded in this round. These are:`), choose];
    const cast = data.characters[id], name = c => cast.find(x => x.id === c)?.name || human(c);
    const who = st.who.filter(w => w.startsWith(`character:${id}/`)).map(w => w.split('/')[1]).filter(w => cast.some(c => c.id === w));
    const t = (data.ties[id] || []).find(t => tieKey(t) === st.filters['people.tie']);
    const shapes = Object.entries(data.ties).flatMap(([sid, l]) => l.map(t => [sid, t])).filter(([, t]) => t.shape && tieSpoiler(t) <= st.spoilers);
    return [
      h('div', { class: 'split' },
        h('div', {}, h('h2', {}, data.shows[id].title), network(id, st, who, st.filters['people.tie']), hiddenNote(data.ties[id] || [], st.spoilers),
          h('p', { class: 'muted' }, 'Tap a character for the profile (two to compare), a line for the tie. Thicker means more feeling in both directions together ',
            tag({ tag: 'calculated', method: 'Sum of the judged element scores in both directions.' }), '. Dashed means hidden.')),
        h('div', { class: 'detail' }, t ? tieCard(t, name, st.spoilers) : who.length
          ? h('div', { class: who.length > 1 ? 'both' : '' }, who.map(w => profile(id, cast.find(c => c.id === w), st.spoilers)))
          : h('p', { class: 'muted' }, 'Nothing picked yet.'))),
      h('details', { open: st.filters['people.shapes'] === '1', ontoggle: e => { if (e.target.open !== (store.get().filters['people.shapes'] === '1')) setFilter({ 'people.shapes': e.target.open ? '1' : null }); } },
        h('summary', {}, `The same ties without names, across ${have.length} shows`),
        h('ul', {}, shapes.sort((a, b) => a[1].shape.localeCompare(b[1].shape)).map(([sid, t]) => h('li', {}, t.shape, ' ',
          h('button', { type: 'button', class: 'link', onclick: () => store.set({ sel: [sid], who: [], filters: { 'people.tie': tieKey(t) } }) }, data.shows[sid].title), ' ', tag(tieEv(t, 'shape')))))),
      h('div', {}, h('p', { class: 'muted' }, 'Other shows with characters:'), choose),
    ];
  }

  function draw() {
    const st = store.get(), makers = st.filters['people.net'] === 'makers';
    const max = Math.max(1, ...Object.values(data.seasons).flatMap(f => f.seasons.filter(x => x.start).map(x => x.n)));
    redraw(el,
      h('div', { class: 'controls' },
        h('div', { class: 'switch', role: 'group', 'aria-label': 'Network' }, [['', 'Characters'], ['makers', 'Makers']].map(([v, t]) =>
          h('button', { type: 'button', 'data-k': `net-${v}`, 'aria-pressed': String(makers === !!v), onclick: () => store.set({ who: [], filters: { 'people.net': v || null, 'people.tie': null } }) }, t))),
        makers ? null : picker('Seen up to', [[0, 'nothing: hide spoilers'], ...Array.from({ length: max }, (_, i) => [i + 1, `season ${i + 1}`])], Math.min(st.spoilers, max), v => store.set({ spoilers: +v }))),
      makers ? makersNetwork(ctx, st, cards) : characters(st));
  }
  draw();
  return store.subscribe((st, changed) => { if (changed.some(k => ['sel', 'who', 'spoilers', 'filters'].includes(k))) draw(); });
}
