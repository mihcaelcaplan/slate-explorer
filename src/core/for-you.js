// The "For you" panel: liked shows, and the nearest shows that are not marked. Any tab: ctx.forYou.open().
import { h, picker, tag, redraw } from './dom.js';
import { near, spread } from './taste-maths.js';
import { networkName, seasonsOf, spanOf } from './lines.js';

export function createForYou({ store, taste, pool, tooltip }) {
  const box = h('dialog', { class: 'for-you', 'aria-label': 'For you' });
  document.body.append(box);
  const want = { unseen: true, running: false, decade: '', find: '' };
  let count = 20;

  const plain = t => t.toLowerCase().normalize('NFD').replace(/[^a-z0-9 ]/g, '');
  const mark = (x, kind) => {
    const set = kind === 'like' ? taste : taste.seen, on = set.has(x.id);
    return h('button', { type: 'button', 'data-k': `${kind}:${x.id}`, 'aria-pressed': String(on), 'aria-label': `${kind === 'like' ? 'Like' : 'Seen'}: ${x.title}`, onclick: () => set.toggle(x.id) },
      kind === 'like' ? (on ? '♥ Liked' : '♡ Like') : on ? '✓ Seen' : 'Seen');
  };
  const row = (x, why) => h('li', {},
    h('div', { class: 'what' },
      h('button', { type: 'button', class: 'plain', onclick: () => { box.close(); const id = x.slug || x.id; if (!store.get().sel.includes(id)) tooltip.pin('show', id); } }, x.title),
      h('span', { class: 'muted' }, ` ${networkName(x.network)} · ${spanOf(x)} · ${seasonsOf(x)}`),
      x.opening ? h('div', { class: 'opening' }, x.opening) : null,
      why ? h('div', { class: 'muted' }, 'closest to ', why) : null),
    h('div', { class: 'marks' }, mark(x, 'like'), taste.has(x.id) ? null : mark(x, 'seen')));

  const check = (label, key) => h('label', {}, h('input', { type: 'checkbox', 'data-k': key, checked: want[key], onchange: e => { want[key] = e.target.checked; draw(); } }), ` ${label}`);

  function found(p) {
    const q = plain(want.find).trim();
    if (q.length < 2) return [];
    const hits = p.shows.filter(x => plain(x.title).includes(q));
    const rank = x => { const t = plain(x.title); return t === q ? 0 : t.startsWith(q) ? 1 : 2; };
    return h('ul', {}, hits.sort((a, b) => rank(a) - rank(b) || a.title.length - b.title.length).slice(0, 8).map(x => row(x)),
      hits.length ? null : h('li', { class: 'muted' }, 'No show with that title in the pool.'));
  }

  function draw() {
    if (!box.open) return;
    const p = pool.loaded();
    const results = h('div', {}, p ? found(p) : null);
    const input = h('input', { type: 'search', 'data-k': 'find', placeholder: 'Find a show to like', 'aria-label': 'Find a show to like', value: want.find || null,
      oninput: e => { want.find = e.target.value; results.replaceChildren(...[found(p)].flat()); } });
    const head = h('div', { class: 'top' }, h('h2', {}, 'For you'), h('button', { type: 'button', onclick: () => box.close() }, 'Close'));
    if (!p) return box.replaceChildren(head, h('p', { class: 'muted' }, 'Loading the shows…'));

    const liked = taste.list(), known = liked.map(pool.find).filter(Boolean), lost = liked.length - known.length;
    const keep = x => (!want.running || x.running === true) && (!want.decade || Math.floor(x.year / 10) * 10 === +want.decade);
    // One more than shown, to know whether there are more.
    const hits = near(p, liked, { limit: count + 1, skip: want.unseen ? taste.seen.list() : [], keep });
    const s = spread(p, liked);
    const decades = [...new Set(p.shows.map(x => x.year && Math.floor(x.year / 10) * 10).filter(Boolean))].sort((a, b) => b - a);
    const at = box.scrollTop;
    redraw(box, head, input, results,
      h('h3', {}, `Liked (${liked.length})`),
      known.length ? h('div', { class: 'chips' }, known.map(x => h('button', { type: 'button', 'data-k': `liked:${x.id}`, 'aria-pressed': 'true', title: 'Tap to take it back', 'aria-label': `Liked: ${x.title}. Tap to take it back`, onclick: () => taste.toggle(x.id) }, `♥ ${x.title}`))) : h('p', { class: 'muted' }, 'Nothing liked yet. Find a show above, or tap Like on any pinned show.'),
      lost ? h('p', { class: 'muted' }, `${lost} liked ${lost > 1 ? 'shows are' : 'show is'} not in this pool and cannot be used here.`) : null,
      s.enough ? h('p', {}, `These ${s.n} sit closer together than ${Math.round(s.tighter_than * 100)}% of random sets of ${s.n}. `, tag({ tag: 'calculated', method: `Average cosine between them ${s.together.toFixed(2)}; random sets ${s.random.mean.toFixed(2)} (90% between ${s.random.low.toFixed(2)} and ${s.random.high.toFixed(2)}).` })) : null,
      !known.length ? null : [
        h('h3', {}, 'Nearest shows you have not marked ', tag({ tag: 'calculated', method: `Closest to any one liked show, by the words of a short synopsis and shared genres (${p.shows.length} shows). It compares what shows are about, not how good they are. Tested on made-up taste sets only, it finds few of the hidden shows: see data/taste/check.json.` })),
        h('div', { class: 'controls' }, check('Not yet seen', 'unseen'), check('Still running', 'running'),
          picker('Decade', [['', 'any'], ...decades.map(d => [d, `${d}s`])], want.decade, v => { want.decade = v; draw(); })),
        hits.length ? h('ol', {}, hits.slice(0, count).map(n => row(pool.find(n.id), pool.find(n.closest_to).title))) : h('p', { class: 'muted' }, 'No show passes these filters.'),
        hits.length > count ? h('button', { type: 'button', 'data-k': 'more', onclick: () => { count += 20; draw(); } }, 'Show 20 more') : null,
      ]);
    box.scrollTop = at;
  }
  taste.subscribe(draw);

  return {
    open() {
      if (!box.open) box.showModal();
      draw();
      pool.load().then(draw, e => box.replaceChildren(h('p', { class: 'error' }, e.message), h('button', { type: 'button', onclick: () => box.close() }, 'Close')));
    },
  };
}
