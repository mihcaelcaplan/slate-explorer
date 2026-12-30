// node scripts/propose/plants.mjs             writes the task: rewrite real premises with every name and place changed
// node scripts/propose/plants.mjs <answer>    stores the answer as data/proposals/plants.json
// Plants tell us whether the reader can catch a renamed show at all. Half are from the 24 detailed shows, half from the
// rest of the two rosters, so well-known and little-known shows are both tested.
import { readFileSync, readdirSync, writeFileSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { OUT, ROOT } from './plan.mjs';
const all = ['apple', 'hbo'].flatMap(st => readdirSync(join(ROOT, 'data/roster', st)).filter(f => f.endsWith('.json')).map(f => JSON.parse(readFileSync(join(ROOT, 'data/roster', st, f), 'utf8'))))
  .filter(r => { const n = (r.premise_text || '').split(/\s+/).length; return n >= 30 && n <= 130; });
const known = new Set(readdirSync(join(ROOT, 'data/shows')).map(f => f.slice(0, -5)));
let s = 77; const rnd = () => (s = (s * 48271) % 2147483647) / 2147483647;
const pick = (l, n) => l.map(x => [rnd(), x]).sort((a, b) => a[0] - b[0]).slice(0, n).map(x => x[1]);
const chosen = [...pick(all.filter(r => known.has(r.id)), 10), ...pick(all.filter(r => !known.has(r.id)), 10)];
if (process.argv[2]) {
  const l = JSON.parse(readFileSync(process.argv[2], 'utf8'));
  if (l.length !== chosen.length) throw new Error(`${l.length} answers, expected ${chosen.length}`);
  writeFileSync(join(OUT, 'plants.json'), JSON.stringify({ note: 'Real shows with the names changed, to test the readers. Not proposals.', plants: chosen.map((r, i) => ({ id: r.id, title: r.title, detailed: known.has(r.id), text: l[i],
    evidence: { tag: 'judged', by: 'a language model', reason: 'The premise from data/roster, reworded with names, places and jobs of the same kind changed.' } })) }, null, 1) + '\n');
  console.log(`${l.length} plants`);
} else {
  mkdirSync(join(OUT, 'prompts'), { recursive: true });
  writeFileSync(join(OUT, 'prompts', 'plants.md'), `Rewrite each premise below so that the story stays the same but a computer comparing words would not match it: change every
name of a person, town and company to an invented one, move it to another place of the same sort, take out the title and the
actors, and put every sentence in new words. Keep the situation, the main people and what drives the story. Write in the flat
style of an encyclopedia, 30 to 110 words each, one paragraph. Never use a real person's name.

Answer with a JSON list of exactly ${chosen.length} strings, in the same order, and nothing else.

${chosen.map((r, i) => `${i + 1}. ${r.premise_text.replace(/\s+/g, ' ')}`).join('\n\n')}\n`);
  console.log(chosen.map(r => r.id).join(', '));
}
