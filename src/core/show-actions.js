// What can be done with a show wherever its name appears. Tabs add their own with ctx.menu.provide.
export function showActions({ store, tooltip, taste, pool, open }) {
  return (kind, id) => {
    if (kind !== 'show') return null;
    const st = store.get(), pinned = st.sel.includes(id), other = st.sel.find(x => x !== id), page = pool.find(id)?.id;
    return { title: tooltip.titleOf(id), items: [
      { label: pinned ? 'Unpin' : other ? `Compare with ${tooltip.titleOf(st.sel.at(-1))}` : 'Pin its card', run: () => tooltip.pin('show', id) },
      { label: 'Like', on: taste.has(id), run: () => taste.toggle(id) },
      { label: 'Seen', on: taste.seen.has(id), run: () => taste.seen.toggle(id) },
      st.tab !== 'space' && { label: 'Open in Space', run: () => open('space', id) },
      st.tab !== 'meaning' && { label: 'Open in Meaning', run: () => open('meaning', id) },
      page && { label: 'Wikipedia page', run: () => window.open(page, '_blank', 'noopener') },
    ] };
  };
}
