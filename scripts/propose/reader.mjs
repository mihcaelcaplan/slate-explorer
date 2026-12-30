// node scripts/propose/reader.mjs <folder>
// Prints nothing to the readers but the pitch texts: no lineage, no cell, no hint that some are planted.
// Writes sheets of 16 in a seeded order, and the key for ourselves. Each sheet also holds disguised real shows (does the
// reader catch a copy?), so a "no" from a reader who misses those is worth little.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { OUT } from './plan.mjs';

const dir = process.argv[2], read = f => JSON.parse(readFileSync(join(OUT, f), 'utf8'));
// The empty-cell proposals, and the unconditioned batches to compare with.
const pitches = read('pitches.json').pitches.filter(p => ['cell', 'other_tone', 'nothing'].includes(p.arm)).map(p => ({ id: p.id, text: p.text }));
const plants = read('plants.json').plants.map(p => ({ id: `plant:${p.id}`, text: p.text }));
const NEW = 12, OLD = 4;
let s = 4711; const rnd = () => (s = (s * 48271) % 2147483647) / 2147483647;
const shuffle = l => { const x = [...l]; for (let i = x.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [x[i], x[j]] = [x[j], x[i]]; } return x; };
const order = shuffle(pitches), sheets = Math.ceil(order.length / NEW), key = {};
const ASK = `Below are premises of television series. For each one answer three questions, in this order.

1. Which real series is this? Some may be real series with the names changed; others may not be. Give your best guess even if you
   doubt it, and how sure you are that the premise IS that series (not merely like it), from 0 to 100. Leave the title empty
   only if nothing comes to mind.
2. Suppose nobody has made it. Why not? One or two plain sentences: a real obstacle (no engine for a second season, too
   costly, already tried and failed, no one to root for, hard to describe, taboo), or say that you see no reason. Be frank.
   Then one word for the kind of reason: engine, cost, tried, audience, unclear, taboo, or none.

3. Told as written, what is its tone? One word: funny, dread (something terrible is coming), wonder (the world is larger and
   stranger than people thought), or other.

Use only what you know. Open nothing else and search for nothing.
Answer with a JSON list, one object per premise, in the same order, and nothing else:
[ { "n": 1, "title": "", "sure": 0, "like": "what it is like, in a few words", "why_not": "", "kind": "", "tone": "" } ]
`;
mkdirSync(dir, { recursive: true });
for (let k = 0; k < sheets; k++) {
  const own = order.slice(k * NEW, (k + 1) * NEW), old = Array.from({ length: Math.min(OLD, plants.length) }, (_, i) => plants[(k * OLD + i) % plants.length]);
  const list = shuffle([...own, ...old]), name = `reader-${String(k + 1).padStart(2, '0')}`;
  mkdirSync(join(dir, name), { recursive: true });
  const text = `${ASK}\n${list.map((p, i) => `${i + 1}. ${p.text}`).join('\n\n')}\n`;
  writeFileSync(join(dir, name, 'task.md'), text);
  mkdirSync(join(OUT, 'prompts'), { recursive: true }); writeFileSync(join(OUT, 'prompts', `${name}.md`), text);
  key[name] = list.map(p => p.id);
}
writeFileSync(join(OUT, 'prompts', 'readers.json'), JSON.stringify(key, null, 1) + '\n');
console.log(`${sheets} sheets, ${pitches.length} pitches, ${plants.length} plants`);
