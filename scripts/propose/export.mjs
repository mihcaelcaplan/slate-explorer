// node scripts/propose/export.mjs   Writes data/proposals/for-map.json: every pitch in use, for the Meaning map and for taste.py.
// A stable shape. Ids never change meaning: "w-" is the wide set, the rest the Apple and HBO set.
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { OUT, ROOT } from './plan.mjs';
import { records } from './pool.mjs';
const read = f => JSON.parse(readFileSync(join(ROOT, 'data/proposals', f), 'utf8')), R = records();
const moves = Object.fromEntries(JSON.parse(readFileSync(join(ROOT, 'data/twists/vocabulary.json'), 'utf8')).twists.map(t => [t.id, t.name]));
const parent = id => (id ? { id, title: R[id]?.title || null, wikipedia_url: R[id]?.wikipedia_url || null } : null), out = [];
const old = read('archive/roster-rewritten.json');
for (const p of old.proposals) {
  const v = p.stands === 'second' ? p.second : p;
  out.push({ id: p.id, set: 'roster', arm: p.arm === 'other_tone' ? 'flipped' : 'cell', control: false, version: p.stands === 'second' ? 'rewrite' : 'first', parent: parent(p.parent), move: { id: p.twist, name: p.twist_name }, tone: p.tone, lineage: v.lineage, text: v.text, shortlisted: old.shortlist.includes(p.id), evidence: v.evidence.text });
}
if (existsSync(join(OUT, 'pitches.json'))) for (const p of JSON.parse(readFileSync(join(OUT, 'pitches.json'), 'utf8')).pitches)
  out.push({ id: p.id, set: 'wide', arm: p.arm, slate: p.slate || null, control: ['no_move', 'random'].includes(p.arm), version: 'first', parent: parent(p.parent), move: p.twist ? { id: p.twist, name: moves[p.twist] } : null, tone: p.tone, lineage: p.lineage, text: p.text, shortlisted: false, evidence: p.evidence.text });
const missing = out.filter(p => p.parent && !p.parent.wikipedia_url).map(p => p.id);
writeFileSync(join(ROOT, 'data/proposals/for-map.json'), JSON.stringify({
  fiction: 'Every text here is invented by a language model. None is a real or planned show.',
  how_to_embed: 'Written in the register of a Wikipedia premise, names invented. Treat like a show opening: roster.masked, then roster.opening with the same number of words as the shows.',
  arms: { cell: 'parent and move of an empty cell, Apple and HBO set', flipped: 'the same with the opposite tone', lead: 'one of the three empty cells of the wide grid', rare: 'a kind of parent and a move others have used and that slate has not', recipe: 'a proven move on a strong parent from elsewhere', no_move: 'control: a parent, no move', random: 'control: a move on a random parent' },
  pitches: out }, null, 1) + '\n');
console.log(`${out.length} pitches`, missing.length ? `no address for the parent of ${missing.join(', ')}` : 'every parent has its address');
