// node scripts/propose/build.mjs [folder with reader answers]
// Puts every check beside its pitch and writes data/proposals/checked.json and public/data/proposals.json.
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { OUT, ROOT, TONES } from './plan.mjs';
import { source } from './source.mjs';
import { readback } from './readback.mjs';
import { rank } from '../../src/tabs/propose/rank.js';

const read = f => JSON.parse(readFileSync(join(OUT, f), 'utf8')), src = await source();
const file = read('pitches.json'), P = file.pitches, checks = Object.fromEntries(P.map(p => [p.id, {}])), report = {};
const plain = t => String(t || '').toLowerCase().normalize('NFKD').replace(/\([^)]*\)/g, '').replace(/[^a-z0-9 ]/g, '').replace(/^(the|a) /, '').trim();

// The fresh readers. The bar for "copy" is set by the planted real shows: the highest certainty at which readers still
// catch most of the plants they recognise.
const SURE = 60;
if (process.argv[2]) {
  const key = read('prompts/readers.json'), plants = Object.fromEntries(read('plants.json').plants.map(p => [`plant:${p.id}`, p])), seen = {};
  for (const [name, ids] of Object.entries(key)) {
    const l = JSON.parse(readFileSync(join(process.argv[2], `${name}.json`), 'utf8'));
    if (l.length !== ids.length) throw new Error(`${name}: ${l.length} answers for ${ids.length} premises`);
    ids.forEach((id, i) => {
      const a = l[i], sure = Number(a.sure) || 0, by = `a fresh reader (${name}), a language model shown only the text`;
      if (plants[id]) return (seen[id] ??= []).push({ right: plain(a.title) === plain(plants[id].title), title: a.title, sure });
      checks[id].copy = { title: a.title || null, sure, like: a.like || null, is_copy: !!a.title && sure >= SURE,
        evidence: { tag: 'judged', by, reason: `Asked which real show this is. ${SURE}% sure or more counts as a copy.` } };
      checks[id].why_empty = { text: a.why_not, kind: a.kind, evidence: { tag: 'judged', by, reason: 'Asked, supposing nobody has made it, why not. An opinion, not a finding.' } };
    });
  }
  const all = Object.values(seen).flat(), known = Object.entries(seen).filter(([id]) => plants[id].detailed).flatMap(([, v]) => v), rate = l => ({ shown: l.length, named: l.filter(x => x.right).length, caught: l.filter(x => x.right && x.sure >= SURE).length, accused_wrongly: l.filter(x => !x.right && x.sure >= SURE).length });
  report.readers = { bar: SURE, plants: rate(all), well_known: rate(known), little_known: rate(all.filter(x => !known.includes(x))), each: Object.fromEntries(Object.entries(seen)) };
}

const back = await readback(P, src);
if (back) for (const p of P) Object.assign(checks[p.id], back.checks[p.id]);
if (back) report.readback = back.report;
if (existsSync(join(OUT, 'voice.json'))) report.voice = read('voice.json');

const done = P.map(p => ({ ...p, checks: checks[p.id] }));
writeFileSync(join(OUT, 'checked.json'), JSON.stringify({ ...file, report, pitches: done }, null, 1) + '\n');
// The app gets the proposals for empty cells. The control batches stay in data/proposals.
const proposals = rank(done.filter(p => ['cell', 'other_tone'].includes(p.arm))).map(({ batch, arm, run, aimed_twist, ...p }) => p);
const kinds = src.kinds, twists = src.twists;
writeFileSync(join(ROOT, 'public/data/proposals.json'), JSON.stringify({ standin: !!src.standin, vocabulary: src.source, evidence: src.evidence, kinds, twists, tones: TONES, shows: src.shows, proposals }, null, 1) + '\n');
console.log(JSON.stringify(report, (k, v) => (k === 'each' || k === 'voice' ? undefined : v), 1));
console.log(`${proposals.length} proposals, ${proposals.filter(p => p.checks.copy?.is_copy).length} copies`);
