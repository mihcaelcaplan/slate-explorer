// The one place that reads data/twists (see its README). Everything else uses this shape:
// { source, rough, wide, kinds: [{ id, name }], twists: [{ id, name, says, holds, moves: [] }],
//   cells: { "<kind>/<twist>": { ids, expected, state } },
//   shows: { id: { title, platform, year, studio, url, text, seasons, kind (its parent's: the grid's row), twist, twist_text, parents, evidence } } }
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { ROOT } from './plan.mjs';

const TWISTS = join(ROOT, 'data/twists'), json = f => JSON.parse(readFileSync(f, 'utf8'));

export async function source() {
  const v = json(join(TWISTS, 'vocabulary.json')), s = json(join(TWISTS, 'shows.json')), g = json(join(TWISTS, 'grid.json'));
  const records = {}; // the premise as Wikipedia has it, from the rosters and the wide pool
  for (const base of ['roster', 'pool']) {
    const dir = join(ROOT, 'data', base);
    if (existsSync(dir)) for (const d of readdirSync(dir, { withFileTypes: true })) if (d.isDirectory()) for (const f of readdirSync(join(dir, d.name))) if (f.endsWith('.json')) {
      const r = json(join(dir, d.name, f)); if (r?.id && r.title) records[r.id] ??= r;
    }
  }
  const cells = {}, row = {};
  for (const c of g.cells) { cells[`${c.parent_kind}/${c.twist}`] = { ids: c.ids, expected: c.expected, state: c.state }; for (const id of c.ids) row[id] = c.parent_kind; }
  const known = new Set(v.twists.map(t => t.id));
  const shows = {};
  const add = (id, x = {}) => {
    const r = records[id] || {};
    shows[id] ??= { title: x.title || r.title, platform: x.platform || r.platform || null, year: x.year ?? (+(r.first_release || '').slice(0, 4) || null), studio: x.owner || null, seasons: typeof r.seasons === 'number' ? r.seasons : null,
      status: r.status || null, url: r.wikipedia_url || null, text: r.premise_text || null, cast: r.cast_names || [], own_kind: x.kind || null, kind: null, twist: null, parents: [], evidence: null };
    return shows[id];
  };
  for (const x of s.shows) {
    const y = add(x.id, x), p = x.parents?.[0];
    y.parents = (x.parents || []).map(({ id, title, how }) => ({ id, title, how }));
    if (!x.twist || !p) continue;
    y.kind = row[x.id] || p.kind; y.twist = known.has(x.twist.id) && x.twist.id !== 'unlisted' ? x.twist.id : null; y.clear = x.twist.clear;
    y.twist_text = x.twist.sentence?.replace(/^Like A\b/, `Like ${p.title}`) || null;
    y.evidence = { ...x.twist.evidence, reason: `${p.how === 'found' ? 'The parent is the closest earlier show in the pool, not a known source' : `The parent is ${p.how}`}. ${x.twist.evidence?.reason || ''}` };
  }
  for (const x of s.shows) for (const p of x.parents || []) add(p.id, p); // parents too early to have parents of their own
  return { source: 'data/twists', pool: v.pool, wide: !!v.pool?.wide, evidence: { grid: g.evidence }, kinds: g.parent_kinds.map(k => ({ id: k, name: k[0].toUpperCase() + k.slice(1) })),
    // The second and later sentences of a description tell sorters what else to consider; a proposer only needs the first.
    twists: v.twists.filter(t => t.id !== 'unlisted').map(t => ({ id: t.id, name: t.name, axis: t.axis, form: t.kind, says: t.description.split(/(?<=\.)\s+(?=[A-Z])/)[0], sorting: t.description, holds: t.holds, moves: t.examples.slice(0, 6).map(e => e.move) })), cells, shows };
}
export const emptyCells = src => Object.entries(src.cells).filter(([, c]) => !c.ids.length && !/impossible/.test(c.state)).map(([k, c]) => { const [kind, twist] = k.split('/'); return { kind, twist, ...c }; });
