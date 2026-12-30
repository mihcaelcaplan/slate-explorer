// node scripts/propose/prompt.mjs
// Picks the cells, deals them to arms and batches, and writes one prompt per batch to data/proposals/prompts/.
// A fresh proposer gets that file and nothing else.
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { OUT, PER_BATCH, ARMS, RUNS, TONES } from './plan.mjs';
import { source, emptyCells, cellsOf } from './source.mjs';
import { FORMAT, OUTPUT_LAYERS } from './format.mjs';

const src = await source(), EXTRA = Number(process.argv[2] ?? 3); // batches of empty cells beyond the test
const K = Object.fromEntries(src.kinds.map(k => [k.id, k])), T = Object.fromEntries(src.twists.map(t => [t.id, t]));
let s = 90210; const rnd = () => (s = (s * 48271) % 2147483647) / 2147483647;
const shuffle = l => { const x = [...l]; for (let i = x.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [x[i], x[j]] = [x[j], x[i]]; } return x; };

// Spread the choice: always the cell whose parent and twist have been used least so far. Cells with common parents and
// common twists come first among equals, because an empty cell between two busy ones is the surprising kind of empty.
const full = cellsOf(src), nK = {}, nT = {};
for (const [k, ids] of full) { const [a, b] = k.split('/'); nK[a] = (nK[a] || 0) + ids.length; nT[b] = (nT[b] || 0) + ids.length; }
const usedK = {}, usedT = {}, pool = shuffle(emptyCells(src)).filter(c => nK[c.kind] && nT[c.twist]);
function take(n) {
  const out = [];
  while (out.length < n && pool.length) {
    const cost = c => 3 * (usedK[c.kind] || 0) + 3 * (usedT[c.twist] || 0) - Math.log(nK[c.kind] * nT[c.twist]) / 3;
    let best = 0; pool.forEach((c, i) => { if (cost(c) < cost(pool[best])) best = i; });
    const [c] = pool.splice(best, 1); usedK[c.kind] = (usedK[c.kind] || 0) + 1; usedT[c.twist] = (usedT[c.twist] || 0) + 1; out.push(c);
  }
  return out;
}

const parent = c => `${K[c.kind].name}${K[c.kind].says ? ` (${K[c.kind].says})` : ''}`;
const N = Object.fromEntries(TONES.map(t => [t.id, t]));
const line = (c, i, arm) => `${i + 1}. Kind of show: ${parent(c)}.${arm === 'no_twist' ? '' : ` The one change: ${T[c.given].name}. ${T[c.given].says}`} Tone: ${N[c.tone].says}`;
function text(arm, cells) {
  const n = cells.length || PER_BATCH;
  const task = arm === 'nothing' ? `Invent ${n} new scripted television series.`
    : arm === 'no_twist' ? `Invent ${n} new scripted television series, one for each line below, in the same order. Each is a show of the kind named, in the tone named. The tone must be plain from what happens, not from adjectives.`
    : `Invent ${n} new scripted television series, one for each line below, in the same order. Each is a kind of show people know, with one change. Keep everything a viewer expects of that kind of show, and change only the one thing, so that the change drives the story in every episode. Nothing else about it should be odd. The tone must be plain from what happens, not from adjectives.`;
  const lin = arm === 'nothing' ? '' : arm === 'no_twist' ? '\n    "lineage": "a hospital drama",' : '\n    "lineage": "This is a hospital drama, but every episode is one real hour, and it is funny",';
  const about = arm === 'nothing' ? '' : `\nlineage says outright what it comes from${arm === 'no_twist' ? '' : ', what is changed, and the tone'}, in one plain sentence, without naming any existing show.`;
  return `${task}\n\n${FORMAT(n)}${cells.length ? `\n\n${cells.map((c, i) => line(c, i, arm)).join('\n')}` : ''}\n\n${OUTPUT_LAYERS(n, lin, about)}\n`;
}

const index = {};
function add(id, arm, run, cells) {
  mkdirSync(join(OUT, 'prompts'), { recursive: true });
  writeFileSync(join(OUT, 'prompts', `${id}.md`), text(arm, cells));
  index[id] = { arm, run, prompt: `prompts/${id}.md`, cells: cells.length ? cells : null };
}
let turn = 0;
const toned = l => l.map(c => ({ ...c, tone: TONES[turn++ % TONES.length].id }));
const test = toned(take(PER_BATCH));
// Wrong twist: the same parents, each with the twist of another line, not its own, not a cell some real show fills, and no line twice.
let wrong, tries = 0; do { const t = shuffle(test.map(c => c.twist)); wrong = test.map((c, i) => ({ ...c, given: t[i] })); } 
while (++tries < 20000 && (wrong.some(c => c.given === c.twist || full.has(`${c.kind}/${c.given}`)) || new Set(wrong.map(c => `${c.kind}/${c.given}`)).size < wrong.length));
if (tries >= 20000) console.log('note: some wrong-twist lines repeat or are real cells');
for (let run = 1; run <= RUNS; run++) {
  add(`cell-${run}`, 'cell', run, test.map(c => ({ ...c, given: c.twist })));
  add(`no-twist-${run}`, 'no_twist', run, test.map(c => ({ ...c, given: null })));
  add(`wrong-twist-${run}`, 'wrong_twist', run, wrong);
  add(`nothing-${run}`, 'nothing', run, []);
}
add('other-tone-1', 'other_tone', 1, test.map(c => ({ ...c, given: c.twist, tone: N[c.tone].opposite })));
for (let i = 1; i <= EXTRA; i++) add(`fill-${i}`, 'cell', 1, toned(take(PER_BATCH)).map(c => ({ ...c, given: c.twist })));
writeFileSync(join(OUT, 'prompts', 'batches.json'), JSON.stringify({ standin: !!src.standin, vocabulary: src.source, arms: ARMS, batches: index }, null, 1) + '\n');
console.log(`${Object.keys(index).length} batches; ${emptyCells(src).length} empty cells of ${src.kinds.length * src.twists.length}`);
