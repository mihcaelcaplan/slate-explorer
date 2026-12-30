// node scripts/propose/collect.mjs <folder with <batch>.json>   Checks the answers and writes data/proposals/pitches.json.
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { OUT } from './plan.mjs';
import { LAYERS } from '../../src/core/evidence.js';
const dir = process.argv[2], idx = JSON.parse(readFileSync(join(OUT, 'prompts/batches.json'), 'utf8')), bad = [], pitches = [];
for (const [batch, b] of Object.entries(idx.batches)) {
  let l; try { l = JSON.parse(readFileSync(join(dir, `${batch}.json`), 'utf8')); } catch (e) { bad.push(`${batch}: ${e.message}`); continue; }
  const want = b.cells?.length || 12;
  if (l.length !== want) bad.push(`${batch}: ${l.length} pitches, expected ${want}`);
  l.forEach((p, i) => {
    const id = `${idx.vocabulary?.pool?.wide ? 'w-' : ''}${batch}-${String(i + 1).padStart(2, '0')}`, c = b.cells?.[i] || {}, words = (p.text || '').split(/\s+/).length;
    if (words < 18 || words > 190) bad.push(`${id}: ${words} words`);
    if (!p.lineage) bad.push(`${id}: no lineage`);
    for (const k of LAYERS) if (!p.layers?.[k]) bad.push(`${id}: no ${k}`);
    const by = 'a language model, fresh for this batch', reason = `Invented from ${b.prompt}. Fiction: not a real or planned show.`;
    pitches.push({ id, batch, arm: b.arm, run: b.run, kind: c.kind ?? null, parent: c.parent ?? null, slate: c.slate ?? null, from_arm: c.from_arm ?? null, counts: c.counts ?? null, has: c.has ?? null, examples: c.examples ?? [], twist: c.given ?? null, aimed_twist: c.twist ?? null, tone: c.tone ?? null, lineage: p.lineage || null, text: p.text.trim(),
      layers: Object.fromEntries(LAYERS.map(k => [k, p.layers?.[k]])), evidence: { text: { tag: 'judged', by, reason }, lineage: { tag: 'judged', by, reason }, layers: { tag: 'judged', by, reason: 'Its own reading of its pitch.' } } });
  });
}
if (bad.length) { console.error(bad.join('\n')); process.exit(1); }
writeFileSync(join(OUT, 'pitches.json'), JSON.stringify({ vocabulary: idx.vocabulary, batches: idx.batches, pitches }, null, 1) + '\n');
console.log(`${pitches.length} pitches`);
