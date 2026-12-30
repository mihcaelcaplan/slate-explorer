// Does "nearest to what you like" find more of what someone likes? No person has marked shows yet, so these taste sets are synthetic:
//   maker    shows whose Wikipedia opening credits the same person with creating or writing them ("created by …")
//   critic   shows joined by published critics' comparisons (data/reviews/parents.json)
//   mixed    two makers' shows put together: a taste with two places in it
// Half of each set is liked, the other half is hidden; count how many hidden shows are among the nearest 20 and 50.
// Beside it: 20 or 50 drawn at random from shows sharing a genre with the liked half (exact average, no drawing).
// A hidden show that is a sequel, spin-off, remake or related page of a liked one is left out: finding it is too easy.
//   npm run check:taste      about a minute; writes data/taste/check.json
import { readFileSync, writeFileSync, mkdirSync, readdirSync } from 'node:fs';
import { unpack, near, spread, genresOf } from '../../src/core/taste-maths.js';
const SPLITS = +(process.env.SPLITS || 40), TOPS = [20, 50], MIN = 4;
const read = f => JSON.parse(readFileSync(f, 'utf8'));
const file = read('public/data/pool-shows.json'), bytes = readFileSync('public/data/pool-vectors.bin');
const pool = { ...file, index: new Map(file.shows.map((x, i) => [x.id, i])), vectors: unpack(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.length), file.dims) };
const by = new Map(file.shows.map(x => [x.id, x]));

const recs = new Map();
for (const base of ['data/pool', 'data/roster']) for (const d of readdirSync(base, { withFileTypes: true })) if (d.isDirectory() && !d.name.startsWith('_'))
  for (const f of readdirSync(`${base}/${d.name}`)) if (f.endsWith('.json')) { const r = read(`${base}/${d.name}/${f}`); if (r?.wikipedia_url && by.has(r.wikipedia_url) && !recs.has(r.wikipedia_url)) recs.set(r.wikipedia_url, r); }

const kin = new Map([...recs.keys()].map(k => [k, new Set()]));
for (const [id, r] of recs) for (const x of [...(r.related || []), ...(r.lineage || [])]) if (kin.has(x.wikipedia_url)) { kin.get(id).add(x.wikipedia_url); kin.get(x.wikipedia_url).add(id); }

const NAME = "[A-Z][\\w'’-]+(?: (?:[A-Z]\\.|de|van|von|of|[A-Z][\\w'’-]+)){1,3}";
const CREDIT = new RegExp(`\\b(?:created|written|co-created|devised|developed)(?:(?:,? and|,) (?:written|directed|produced|co-written|executive produced|developed|created))* by ((?:${NAME})(?:(?:, and |, | and )${NAME}){0,3})`, 'g');
const makers = new Map();
for (const [id, r] of recs) for (const m of `${r.opening_text || ''} ${r.premise_text || ''}`.matchAll(CREDIT)) for (const n of m[1].split(/, and |, | and /)) makers.set(n, (makers.get(n) || new Set()).add(id));
const sets = { maker: [], critic: [], mixed: [] };
for (const [name, ids] of makers) if (ids.size >= MIN) sets.maker.push({ name: `credited to ${name}`, ids: [...ids] });
sets.maker.sort((a, b) => a.name.localeCompare(b.name));

const titles = new Map(); for (const x of file.shows) titles.set(x.title, titles.has(x.title) ? null : x.id); // a title two shows share is not used
const slug = new Map(file.shows.filter(x => x.slug).map(x => [x.slug, x.id]));
const group = new Map(), root = x => { while (group.get(x) !== x) x = group.get(x); return x; };
for (const p of read('data/reviews/parents.json').pairs) for (const q of p.parents) {
  const a = slug.get(p.show), b = titles.get(q.title);
  if (a && b && a !== b && !q.same_source_franchise_or_maker) { for (const x of [a, b]) if (!group.has(x)) group.set(x, x); group.set(root(a), root(b)); }
}
const joined = {}; for (const x of group.keys()) (joined[root(x)] ??= []).push(x);
for (const ids of Object.values(joined)) if (ids.length >= 4) sets.critic.push({ name: `critics link ${by.get(ids[0]).title} and ${ids.length - 1} more`, ids });
const solo = sets.maker;
for (let i = 0; i + 1 < solo.length; i += 2) sets.mixed.push({ name: `${solo[i].name} + ${solo[i + 1].name.replace('credited to ', '')}`, ids: [...new Set([...solo[i].ids, ...solo[i + 1].ids])] });

let seed = +(process.env.SEED || 7); const rnd = () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296;
const shuffle = l => { l = [...l]; for (let i = l.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [l[i], l[j]] = [l[j], l[i]]; } return l; };
const genres = new Map(file.shows.map(x => [x.id, new Set(genresOf(x))]));
const WAYS = { closest: {}, text_only: { genre: 0 }, middle: { by: 'middle' } }; // closest is what the app uses

function run(set) {
  const tot = { hidden: 0, any: 0, found: 0, ...Object.fromEntries([...Object.keys(WAYS), 'random'].flatMap(w => TOPS.map(t => [`${w}_${t}`, 0]))), pool: 0, rounds: 0 };
  for (let s = 0; s < SPLITS; s++) {
    const l = shuffle(set.ids), liked = l.slice(0, Math.ceil(l.length / 2));
    const easy = liked.flatMap(x => [...kin.get(x)]);
    const hidden = new Set(l.slice(liked.length).filter(x => !easy.includes(x)));
    if (!hidden.size) continue;
    const like = new Set(liked.flatMap(x => [...genres.get(x)])), out = new Set([...liked, ...easy]);
    const same = file.shows.filter(x => !out.has(x.id) && [...genres.get(x.id)].some(g => like.has(g)));
    const inSame = same.filter(x => hidden.has(x.id)).length;
    tot.hidden += hidden.size; tot.pool += same.length; tot.rounds++;
    for (const [w, way] of Object.entries(WAYS)) { const n = near(pool, liked, { limit: 50, skip: easy, ...way }); for (const t of TOPS) tot[`${w}_${t}`] += n.slice(0, t).filter(x => hidden.has(x.id)).length; }
    for (const t of TOPS) tot[`random_${t}`] += inSame * Math.min(1, t / (same.length || 1));
  }
  return tot;
}
const pct = x => Math.round(x * 1000) / 1000, result = {};
for (const [kind, list] of Object.entries(sets)) {
  const rows = list.map(set => ({ set, t: run(set), s: spread(pool, set.ids) })).filter(r => r.t.hidden);
  const share = k => pct(rows.reduce((a, r) => a + r.t[k] / r.t.hidden, 0) / rows.length); // every set counts the same
  result[kind] = { sets: rows.length, shows: rows.reduce((a, r) => a + r.set.ids.length, 0),
    share_of_hidden_found: Object.fromEntries([...Object.keys(WAYS), 'random'].map(w => [w, Object.fromEntries(TOPS.map(t => [`top_${t}`, share(`${w}_${t}`)]))])),
    sets_with_no_hit_in_top_50: rows.filter(r => !r.t.closest_50).length,
    same_genre_shows: Math.round(rows.reduce((a, r) => a + r.t.pool / r.t.rounds, 0) / rows.length),
    tighter_than_random_sets: pct(rows.reduce((a, r) => a + r.s.tighter_than, 0) / rows.length),
    each: rows.map(r => ({ set: r.set.name, shows: r.set.ids.length, closest_top_20: pct(r.t.closest_20 / r.t.hidden), closest_top_50: pct(r.t.closest_50 / r.t.hidden), random_top_50: pct(r.t.random_50 / r.t.hidden), tighter_than: r.s.tighter_than })) };
  console.log(kind, JSON.stringify({ ...result[kind], each: undefined }));
}
if (process.argv.includes('--dry')) process.exit();
mkdirSync('data/taste', { recursive: true });
writeFileSync('data/taste/check.json', JSON.stringify({ evidence: { tag: 'calculated', method: `Synthetic taste sets, no person's marks. Half of each set liked, half hidden, ${SPLITS} random halves; sequels, spin-offs and related pages of liked shows left out. Random: the average for a draw from shows sharing a genre with the liked half.` }, built_on: file.evidence?.method, tuning: 'The weight of genres was chosen (from 0.2, 0.3, 0.4, 0.6 and 0.8) on pairs of shows by the same maker, some of them in these sets, so the maker rows flatter it a little.', reading: 'closest is what the app uses; text_only leaves genres out; middle measures from the average of the liked shows: better for one maker, no better for two makers mixed, so the app keeps closest, which can also say which liked show a suggestion is near.', pool: file.shows.length, dims: file.dims, ...result }, null, 1));
