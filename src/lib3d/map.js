// What Meaning and Time share: which space is shown, who has which colour, which dots to doubt, and the controls.
import { h, picker } from '../core/dom.js';
import { human } from '../core/evidence.js';

export const SPACES = [
  ['whole', 'Whole'], ['hook', 'Hook'], ['genre', 'Genre'], ['engine', 'Engine'],
  ['character_question', 'Question'], ['theme', 'Theme'], ['story', 'Engine, question and theme'], ['feeling', 'Feeling'],
];
const PALETTE = ['var(--blue)', 'var(--orange)', '#3d8f4f', '#8a5cc7', '#8a6d3b'];
const solid = c => (c.startsWith('var(') ? getComputedStyle(document.documentElement).getPropertyValue(c.slice(4, -1)).trim() : c);

// The two rosters: HBO and HBO Max count as one, as in the bundle's rosters. Falls back to the platform field.
export function rosters(data) {
  let list = (data.meta.rosters || []).map(r => ({ id: r.id, name: r.name || r.title || human(r.id), shows: r.shows }));
  if (!list.length) {
    const by = {};
    for (const s of Object.values(data.shows)) (by[(s.platform || 'unknown').replace(/ Max$/, '')] ||= []).push(s.id);
    list = Object.entries(by).map(([id, shows]) => ({ id, name: id, shows }));
  }
  return list.map((r, i) => ({ ...r, color: solid(PALETTE[i % PALETTE.length]) }));
}

// The layer in the address may not exist in the file, for example feeling before the scores are in.
export const spaceId = (layouts, st) => (layouts.spaces[st.layer] ? st.layer : 'whole');

export function view(layouts, st) {
  const id = spaceId(layouts, st), sp = layouts.spaces[id];
  const pca = st.filters.map === 'pca', d = st.flat ? '2' : '3', s = st.flat ? '2' : '';
  const faithful = sp[(pca ? 'faithful_pca' : 'faithful') + s], stability = sp[`stability${s}`];
  // Doubt a dot when fewer than half of its true neighbours are drawn next to it, or when its surroundings
  // change from seed to seed as much as they do for shuffled numbers.
  const base = sp.shuffled[`stability${s}`];
  const unsure = show => faithful[show] < 0.5 || (!pca && stability[show] <= base);
  return { id, sp, pca, pos: sp[(pca ? 'pca' : 'umap') + d], faithful, stability, base, unsure };
}

export function controls(ctx, extra = []) {
  const { store, layouts } = ctx;
  const st = store.get(), id = spaceId(layouts, st);
  return h('div', { class: 'controls' },
    picker('Near by', SPACES.filter(([s]) => layouts.spaces[s]), id, v => store.set({ layer: v })),
    h('button', { type: 'button', 'aria-pressed': String(st.flat), onclick: () => store.set({ flat: !store.get().flat }) }, st.flat ? 'Show in 3D' : 'Show flat'),
    picker('Drawn with', [['umap', 'UMAP'], ['pca', 'PCA (plain)']], st.filters.map || 'umap', v => store.set({ filters: { map: v === 'umap' ? null : v } })),
    extra);
}

export const swatch = (color, hollow) => h('span', { 'aria-hidden': 'true',
  style: `display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:5px;vertical-align:-1px;${hollow ? `border:2px dashed ${color}` : `background:${color}`}` });

export const legend = items => h('p', { class: 'muted', style: 'display:flex;flex-wrap:wrap;gap:2px 14px;font-size:13px' }, items.map(i => h('span', {}, i)));

export const showButton = (ctx, id) => ctx.tooltip.bind(h('button', { type: 'button', style: 'padding:3px 8px;margin:2px 4px 2px 0' }, ctx.data.shows[id]?.title || id), 'show', id);

export const mean = o => { const v = Object.values(o); return v.reduce((a, b) => a + b, 0) / v.length; };
export const pct = x => `${Math.round(x * 100)}%`;

export const NO_LAYOUT = 'No map yet. Run “npm run embed” after the shows have their layer texts.';
