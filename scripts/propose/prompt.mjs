// node scripts/propose/prompt.mjs
// Picks the cells, deals them to arms and batches, and writes one prompt per batch to data/proposals/prompts/.
// A fresh proposer gets that file and nothing else.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { OUT, PER_BATCH, ARMS, RUNS, TONES } from './plan.mjs';
import { source, emptyCells } from './source.mjs';
import { premise } from './premise.mjs';
import { FORMAT, OUTPUT_LAYERS } from './format.mjs';

const src = await source(), EXTRA = Number(process.argv[2] ?? 2); // batches of empty cells beyond the test
const T = Object.fromEntries(src.twists.map(t => [t.id, t]));
let s = 90210; const rnd = () => (s = (s * 48271) % 2147483647) / 2147483647;
const shuffle = l => { const x = [...l]; for (let i = x.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [x[i], x[j]] = [x[j], x[i]]; } return x; };

// The order of the empty cells: first those empty beyond chance, then those where most shows were to be expected. Few cells
// can be called empty with any confidence; the state goes with the proposal. Within that, spread over parents and twists.
const usedK = {}, usedT = {}, usedP = {}, 
  // Only cells where a reader found a parent that has what the move changes (match.mjs).
  pool = shuffle(JSON.parse(readFileSync(join(OUT, 'match.json'), 'utf8')).cells.filter(c => c.parent));
function take(n) {
  const out = [];
  while (out.length < n && pool.length) {
    const cost = c => 4 * (usedP[c.parent] || 0) + 2 * (usedK[c.kind] || 0) + 2 * (usedT[c.twist] || 0) - (c.state === 'empty' ? 6 : 0) - c.expected;
    let best = 0; pool.forEach((c, i) => { if (cost(c) < cost(pool[best])) best = i; });
    const [c] = pool.splice(best, 1); usedK[c.kind] = (usedK[c.kind] || 0) + 1; usedT[c.twist] = (usedT[c.twist] || 0) + 1;
    usedP[c.parent] = (usedP[c.parent] || 0) + 1;
    out.push({ kind: c.kind, twist: c.twist, state: c.state, parent: c.parent });
  }
  return out;
}
const N = Object.fromEntries(TONES.map(t => [t.id, t]));
const line = (c, i, arm) => `${i + 1}. Known show: ${premise(src.shows[c.parent])}\n${arm === 'no_twist' ? '' : `   The one change: ${T[c.given].name}. ${T[c.given].says} For example: ${T[c.given].moves.slice(0, 3).join(' ')}\n`}   Tone: ${N[c.tone].says}`;
function text(arm, cells) {
  const n = cells.length || PER_BATCH;
  const task = arm === 'nothing' ? `Invent ${n} new scripted television series.`
    : arm === 'no_twist' ? `Invent ${n} new scripted television series, one for each known show below, in the same order. Each is a new show of the same kind, in the tone named, with its own people, place and story. The tone must be plain from what happens, not from adjectives.`
    : `Invent ${n} new scripted television series, one for each known show below, in the same order. Each keeps what makes the known show work and makes one change to it, of the kind named; the examples show such changes made to other shows, so make your own. The change must drive the story in every episode, and nothing else about it should be odd. People, place and names are new: someone who knows the first show should see where it came from, but not take it for the same show. The tone must be plain from what happens, not from adjectives.`;
  const lin = arm === 'nothing' ? '' : arm === 'no_twist' ? '\n    "lineage": "A hospital drama",' : '\n    "lineage": "A hospital drama, but every episode is one real hour, and it is funny",';
  const about = arm === 'nothing' ? '' : `\nlineage says outright what kind of show it comes from${arm === 'no_twist' ? '' : ', what is changed, and the tone'}, in one plain sentence, without naming any existing show.`;
  return `${task}\n\n${FORMAT(n)}${cells.length ? `\n\n${cells.map((c, i) => line(c, i, arm)).join('\n\n')}` : ''}\n\n${OUTPUT_LAYERS(n, lin, about)}\n`;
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
// Wrong twist: the same parents, each with the twist of another line, not its own, not a cell with more than two real shows, and no line twice.
let wrong, tries = 0; do { const t = shuffle(test.map(c => c.twist)); wrong = test.map((c, i) => ({ ...c, given: t[i] })); } 
while (++tries < 20000 && (wrong.some(c => c.given === c.twist || src.cells[`${c.kind}/${c.given}`]?.ids.length > 2) || new Set(wrong.map(c => `${c.kind}/${c.given}`)).size < wrong.length));
if (tries >= 20000) console.log('note: some wrong-twist lines repeat or are crowded cells');
for (let run = 1; run <= RUNS; run++) {
  add(`cell-${run}`, 'cell', run, test.map(c => ({ ...c, given: c.twist })));
  add(`no-twist-${run}`, 'no_twist', run, test.map(c => ({ ...c, given: null })));
  add(`wrong-twist-${run}`, 'wrong_twist', run, wrong);
  add(`nothing-${run}`, 'nothing', run, []);
}
add('other-tone-1', 'other_tone', 1, test.map(c => ({ ...c, given: c.twist, tone: N[c.tone].opposite })));
for (let i = 1; i <= EXTRA; i++) add(`fill-${i}`, 'cell', 1, toned(take(PER_BATCH)).map(c => ({ ...c, given: c.twist })));
writeFileSync(join(OUT, 'prompts', 'batches.json'), JSON.stringify({ vocabulary: { from: src.source, pool: src.pool }, arms: ARMS, batches: index }, null, 1) + '\n');
console.log(`${Object.keys(index).length} batches; ${emptyCells(src).length} empty cells of ${Object.keys(src.cells).length}`);
