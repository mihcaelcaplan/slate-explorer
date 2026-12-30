// node scripts/propose/match.mjs            writes data/proposals/prompts/match-<n>.md
// node scripts/propose/match.mjs <folder>   stores the answers in data/proposals/match.json
// A move needs something to change: a show with no danger in it cannot give its danger up. For each empty cell a fresh reader
// sees up to eight premises of that parent kind, without titles, and says which has what the move changes, or that none has.
// "None" is an answer too: the cell is empty because it cannot be filled from what we know.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { OUT } from './plan.mjs';
import { source, emptyCells } from './source.mjs';
import { premise } from './premise.mjs';

const src = await source(), T = Object.fromEntries(src.twists.map(t => [t.id, t])), PER = 45, SHOWN = 8;
const cells = emptyCells(src).sort((a, b) => (b.state === 'empty') - (a.state === 'empty') || b.expected - a.expected || (a.kind + a.twist < b.kind + b.twist ? -1 : 1));
// Shows people know first: the more seasons, the better known. The start of the list turns from cell to cell.
const known = kind => Object.entries(src.shows).filter(([, x]) => x.own_kind === kind && x.text && x.text.split(/\s+/).length >= 25)
  .sort(([a, x], [b, y]) => (y.fame ?? Math.min(6, y.seasons || 0)) - (x.fame ?? Math.min(6, x.seasons || 0)) || (a < b ? -1 : 1)).slice(0, 24).map(([id]) => id);
const seen = {}, list = cells.map(c => { const k = known(c.kind), at = (seen[c.kind] = (seen[c.kind] ?? -SHOWN) + SHOWN); return { ...c, options: Array.from({ length: Math.min(SHOWN, k.length) }, (_, i) => k[(at + i) % k.length]) }; }).filter(c => c.options.length);
const sheets = []; for (let i = 0; i < list.length; i += PER) sheets.push(list.slice(i, i + PER));

if (process.argv[2]) {
  const out = [];
  sheets.forEach((sh, k) => {
    const l = JSON.parse(readFileSync(join(process.argv[2], `match-${k + 1}.json`), 'utf8'));
    if (l.length !== sh.length) throw new Error(`match-${k + 1}: ${l.length} answers for ${sh.length} lines`);
    sh.forEach((c, i) => { const pick = l[i].pick; out.push({ kind: c.kind, twist: c.twist, state: c.state, expected: c.expected, options: c.options, parent: Number.isInteger(pick) && pick >= 1 ? c.options[pick - 1] : null, has: l[i].has || null,
      evidence: { tag: 'judged', by: 'a language model, fresh for this sheet', reason: `Chosen from ${c.options.length} premises without titles (prompts/match-${k + 1}.md).` } }); });
  });
  writeFileSync(join(OUT, 'match.json'), JSON.stringify({ cells: out }, null, 1) + '\n');
  console.log(`${out.length} cells: ${out.filter(c => c.parent).length} with a parent that fits, ${out.filter(c => !c.parent).length} where none does`);
} else {
  const ids = [...new Set(list.flatMap(c => c.options))], code = Object.fromEntries(ids.map((id, i) => [id, `S${i + 1}`]));
  mkdirSync(join(OUT, 'prompts'), { recursive: true });
  sheets.forEach((sh, k) => writeFileSync(join(OUT, 'prompts', `match-${k + 1}.md`), `Someone wants to make a new show by taking a known one and changing one thing. A change only makes sense if the known show has
what is to be changed: a show with no crime in it has no investigator to put on trial.

First come premises, each with a code. Then ${sh.length} lines, each with one change and numbered codes to choose from. For each line pick
the show that most clearly HAS what the change starts from ("From ..."), so that making the change would be a real and
interesting change. If none of them has it, answer 0. Do not stretch: 0 is a good answer.

Answer with a JSON list of exactly ${sh.length} objects, in the same order, and nothing else:
[ { "line": 1, "pick": 3, "has": "what this show has that would be changed, at most 12 words; empty if 0" } ]

${[...new Set(sh.flatMap(c => c.options))].map(id => `${code[id]}. ${premise(src.shows[id])}`).join('\n\n')}

Lines:
${sh.map((c, i) => `${i + 1}. ${T[c.twist].name}. ${T[c.twist].says} Choose from: ${c.options.map((id, j) => `${j + 1} = ${code[id]}`).join(', ')}`).join('\n')}\n`));
  console.log(`${sheets.length} sheets, ${list.length} cells`);
}
