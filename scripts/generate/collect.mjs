// node scripts/generate/collect.mjs <round> <folder with <batch>.json answers>
// Checks the generators' answers and writes data/generated/round-<n>.json. Stops on anything malformed.
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { OUT, PER_BATCH } from './plan.mjs';
import { LAYERS } from '../../src/core/evidence.js';

const [, , round, dir] = process.argv;
const index = JSON.parse(readFileSync(join(OUT, 'prompts', `round-${round}.json`), 'utf8'));
const pitches = [], problems = [];
for (const [batch, b] of Object.entries(index)) {
  let list;
  try { list = JSON.parse(readFileSync(join(dir, `${batch}.json`), 'utf8')); } catch (e) { problems.push(`${batch}: ${e.message}`); continue; }
  if (!Array.isArray(list) || list.length !== PER_BATCH) problems.push(`${batch}: ${list?.length} pitches, expected ${PER_BATCH}`);
  list.forEach((p, i) => {
    const at = `${batch}-${String(i + 1).padStart(2, '0')}`, words = (p.text || '').split(/\s+/).length;
    if (words < 20 || words > 180) problems.push(`${at}: ${words} words`);
    if (/\b(hbo|apple tv|netflix|season (one|two|\d)|episode|the series)\b/i.test(p.text)) console.log(`note  ${at}: names a channel or the form: ${p.text.match(/\b(hbo|apple tv|netflix|season (one|two|\d)|episode|the series)\b/i)[0]}`);
    for (const l of LAYERS) if (!p.layers?.[l]) problems.push(`${at}: no ${l}`);
    pitches.push({ id: at, batch, target: b.target, round: +round, control: b.control, text: p.text.trim(),
      layers: Object.fromEntries(LAYERS.map(l => [l, p.layers?.[l]])), verdict: null,
      evidence: { text: { tag: 'judged', by: 'a language model, fresh for this batch', round: +round, reason: `Invented from ${b.shown.prompt}. Fiction: not a real or planned show.` },
        layers: { tag: 'judged', by: 'the same model, with the text', round: +round, reason: 'Its own reading of its pitch.' } } });
  });
}
if (problems.length) { console.error(problems.join('\n')); process.exit(1); }
writeFileSync(join(OUT, `round-${round}.json`), JSON.stringify({ round: +round, batches: index, pitches }, null, 2) + '\n');
console.log(`round ${round}: ${pitches.length} pitches in ${Object.keys(index).length} batches`);
