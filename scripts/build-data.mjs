// Merges data/** into public/data/bundle.json.
//   npm run data                 stops, writing nothing, if any file is wrong
//   npm run data -- --partial    leaves the wrong files out and says which; for work in progress only
import { writeFileSync, mkdirSync, readFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { ROOT, readData, validate, checkCorpus, report, listOf } from './check-data.mjs';
import { calculateRoles } from './roles.mjs';

const partial = process.argv.includes('--partial');
let d = readData();
validate(d);
checkCorpus(d);
report(d);
const dropped = new Set();
if (d.errors.length && !partial) {
  console.error('\nNothing written. Fix the errors above, or use --partial to leave those files out.');
  process.exit(1);
}
// A show may be pushed before its world file; that alone is no reason to lose the show.
const fatal = l => l.filter(e => !(e.file.startsWith('data/shows/') && e.field === 'world'));
while (fatal(d.errors).length) { // leaving a file out can break another that points to it, so check again
  for (const { file } of fatal(d.errors)) dropped.add(file);
  const next = readData();
  next.errors.length = 0;
  for (const f of dropped) { const [, kind, name] = f.replace('.json', '').split('/'); delete next.files[kind][name]; }
  validate(next);
  d = next;
}
if (dropped.size) console.log(`\nPARTIAL: left out ${dropped.size} files:\n  ${[...dropped].join('\n  ')}`);

const { files, rules } = d;
const { shows, seasons, feelings, worlds } = files;
const lists = kind => Object.fromEntries(Object.entries(files[kind]).map(([id, f]) => [id,
  listOf(f, kind).map(r => (r.evidence || r.tag ? r : { ...r, evidence: { ...f.evidence } }))]));
const concat = kind => Object.values(files[kind]).flatMap(f => listOf(f, kind));

// Both lanes may know the same maker; people named on a show count too, with the show's own evidence.
const people = {};
for (const p of concat('people')) {
  const q = people[p.id];
  people[p.id] = q ? { ...q, shows: [...q.shows, ...p.shows], evidence: { ...p.evidence, ...q.evidence },
    repeat_collaborators: [...new Set([...(q.repeat_collaborators || []), ...(p.repeat_collaborators || [])])],
    claims: [...new Set([...(q.claims || []), ...(p.claims || [])])] } : { ...p, shows: [...p.shows] };
}
for (const x of Object.values(shows)) for (const p of x.people) {
  const q = people[p.id] ??= { id: p.id, name: p.name, shows: [], repeat_collaborators: [], claims: [], evidence: { name: x.evidence.people } };
  if (!q.shows.some(s => s.show === x.id)) q.shows.push({ show: x.id, role: p.role, seasons: p.seasons, ev: x.evidence.people });
}

const starts = Object.values(seasons).flatMap(f => f.seasons.map(s => s.start && +s.start.slice(0, 4)).filter(Boolean));
const now = new Date().getFullYear();
const last = Math.max(...starts.filter(y => y <= now));
const years = starts.length ? Array.from({ length: Math.max(...starts) - Math.min(...starts) + 1 }, (_, i) => Math.min(...starts) + i) : [];

const slates = new Map();
for (const x of Object.values(shows)) for (const { owner, kind } of x.slates) {
  const k = `${kind}:${owner}`;
  if (!slates.has(k)) slates.set(k, { id: owner, owner, kind, shows: [] });
  slates.get(k).shows.push(x.id);
}
// A roster is what the claims call "slate:apple-tv" or "slate:hbo": HBO and HBO Max are one programming team, two platforms.
const rosters = [{ id: 'apple-tv', name: 'Apple TV', platforms: ['Apple TV', 'Apple TV+'] }, { id: 'hbo', name: 'HBO + HBO Max', platforms: ['HBO', 'HBO Max', 'Max'] }]
  .map(r => ({ ...r, shows: Object.values(shows).filter(x => r.platforms.includes(x.platform)).map(x => x.id) }));
for (const x of Object.values(shows)) if (!rosters.some(r => r.shows.includes(x.id))) throw new Error(`data/shows/${x.id}.json platform: “${x.platform}” belongs to no roster in build-data.mjs`);

// Kinds of casting only. data/cast holds actors' names; profiles.json does not, and nothing else there is read.
const castFile = join(ROOT, 'data/cast/profiles.json');
const profiles = existsSync(castFile) ? JSON.parse(readFileSync(castFile, 'utf8')) : null;
const cast = profiles ? { evidence: profiles.evidence, shows: Object.fromEntries(Object.entries(profiles.shows).filter(([, x]) => x.text).map(([id, x]) => [id, x.text])) } : null;

const bundle = {
  shows, seasons, feelings, characters: lists('characters'), ties: lists('ties'), worlds, people, cast,
  relations: concat('relations'), claims: concat('claims'),
  roles: calculateRoles(rules, shows, seasons, last),
  meta: { years, default_year: starts.length ? last : null, slates: [...slates.values()], rosters, rules, left_out: [...dropped] },
};
mkdirSync(join(ROOT, 'public/data'), { recursive: true });
writeFileSync(join(ROOT, 'public/data/bundle.json'), JSON.stringify(bundle, null, 1) + '\n');
console.log(`Wrote public/data/bundle.json: ${Object.keys(shows).length} shows, ${Object.keys(people).length} makers, years ${years[0]} to ${years.at(-1)}.`);
