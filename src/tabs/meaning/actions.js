// What a right-click or long press offers on each kind of label of the map. Every action sets the same state as the controls do, so chips, address and key
// stay true. An action that cannot apply is left out (null). a: see wide.js. Actions on shows from src/core/show-actions.js stand above these.
export const labelActions = a => (kind, id) => {
  const it = (label, run, on) => ({ label, run, on });
  if (kind === 'show') {
    const i = a.row(id); if (i == null) return null; const x = a.show(i), pinned = a.pinned(i);
    return { title: x.title, items: [a.placed(i) && it('Centre the map here', () => a.centre(i)), a.placed(i) && it(pinned && a.near() ? 'Hide its neighbours' : 'Show its neighbours', () => a.neighbours(i, !(pinned && a.near()))), pinned && a.near() && it('Wider', () => a.wider(1)), pinned && a.near() && it('Narrower', () => a.wider(-1)), '-',
      x.network && it(`Only ${a.netName(x.network)}`, () => a.set({ net: x.network })), x.year && it(`Only the ${Math.floor(x.year / 10) * 10}s`, () => a.set({ decade: Math.floor(x.year / 10) * 10 })), a.genreOf(i) && it(`Only ${a.genreOf(i)}`, () => a.set({ genre: a.genreOf(i) })), '-', it('Copy title', () => navigator.clipboard?.writeText(x.title).catch(() => {}))] };
  }
  if (kind === 'group') { const token = a.groupToken(id), name = a.tokenName(token); return { title: name, items: [it('Zoom to this group', () => a.zoomTo(token)), it('Show only this group', () => a.set({ in: token })), it('Hide this group', () => a.hide(token)), it('List its shows', () => a.list(id)), it('Border between it and the rest', () => a.fence(token)), !a.byGroup() && it('Colour by group', () => a.set({ by: 'cluster', only: null }))] }; }
  if (kind === 'axis') { const [k, high] = id, w = a.axis(k); return w?.low ? { title: high ? w.high : w.low, items: [it('Shows that named it', () => a.pole(id, false)), it('Shows furthest out this way', () => a.pole(id, true)), it(`Colour from ${w.low} to ${w.high}`, () => a.set({ by: `x:axis${k}`, only: null })), it('Hide the axes', () => a.set({ axes: 'off' }))] } : null; }
  if (kind === 'myth') { const m = a.myth(id); return m && { title: m.title, items: [it(m.story ? 'Its story' : 'Its stories', m.open), it('Show only shows near it', () => a.set({ in: m.token })), a.parallels() ? null : it('Show parallels between stories', () => a.set({ ties: 'on' })), m.url && it('Open its page', () => window.open(m.url, '_blank', 'noopener')), it('Sort myths by a theory …', () => a.menu('add'))] }; }
  if (kind === 'slate') { const s = a.slate(id); return s && { title: s.title, items: [it('List its shows that year', () => a.list(id)), it('Play its years', a.play), s.more && it('Compare with another slate …', () => a.menu('add')), it(`Only ${s.title}`, () => a.set({ net: s.n })), it('Remove the bubble', s.remove)] }; }
  if (kind === 'legend' || kind === 'region') {
    const c = a.entry(kind, id); if (!c) return null;
    return { title: c.name, items: [c.wrong && it('Shows on the wrong side', c.wrong), it(c.end ? 'Only the fifty furthest at this end' : 'Show only this', () => a.set({ in: c.token })), !c.end && it('Hide this', () => a.hide(c.token)), !c.end && kind === 'legend' && it('Border between this and the rest', () => a.fence(c.token))] };
  }
  if (kind === 'knot') { const G = a.knot(id[1]); return G && { title: G.text, items: [it('All its titles', G.open), it(`Pin ${G.typical}, its most typical show`, G.pin), it('Zoom to it', G.zoom)] }; }
  if (kind === 'chip') { const c = a.chips().find(x => x.k === id); return c && { title: c.text, items: [it('Remove', c.off), a.chips().length > 1 && it('Remove all others', () => a.chips().filter(x => x.k !== id).forEach(x => x.off()))] }; }
  if (kind === 'map') return { title: 'Map', items: [it('Fit what is shown', a.fit), it(a.flat() ? 'Show in 3D' : 'Show flat', () => a.setFlat(!a.flat())), it('Find a show', a.focusFind)] };
  return null;
};
