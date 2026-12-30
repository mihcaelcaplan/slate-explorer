// The wide set: arms that can be compared, not a refill of empty cells.
//   wide.mjs design            the lines of each arm, and two sheets for a reader who picks a parent for each -> lines.json
//   wide.mjs parents <folder>  the picks -> chosen.json
// Arms:
//   lead      the three cells of the grid that are empty and usable. Leads: luck alone leaves about one.
//   rare      a kind of parent and a move that other networks have used and Apple (or HBO) has not. New to them, not to the world.
//   recipe    a move with many real examples, on a strong parent from networks neither slate has drawn on; real pairs as examples.
//   no_move   control: the parents of rare and recipe, and no move.
//   random    control: the moves of rare and recipe, and a parent drawn at random.
//   flipped   the recipe pitches with the opposite tone. Rare in real descent.
// The other arms keep the parent's tone, because real children do. Nothing is chosen by run length or by what a studio "prefers":
// the twist lane found that neither says anything about moves.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { OUT, ROOT } from './plan.mjs';
import { records, year, story } from './pool.mjs';
import { premise } from './premise.mjs';

const T = f => JSON.parse(readFileSync(join(ROOT, 'data/twists', f), 'utf8')), [, , step, dir] = process.argv;
const save = (f, d) => { mkdirSync(join(OUT, 'prompts'), { recursive: true }); writeFileSync(join(OUT, f), JSON.stringify(d, null, 1) + '\n'); };
const R = records(), V = T('vocabulary.json').twists, move = Object.fromEntries(V.map(t => [t.id, t])), shows = T('shows.json').shows, grid = T('grid.json');
let s = 60607; const rnd = () => (s = (s * 48271) % 2147483647) / 2147483647, shuffle = l => l.map(x => [rnd(), x]).sort((a, b) => a[0] - b[0]).map(x => x[1]);
const long = (r, n) => (story(r) || '').split(/\s+/).length >= n;

// "The same setup, new people or place" is a remake by definition: it can only make copies.
const usable = id => move[id]?.holds && id !== 'same-setup-moved';

if (step === 'design') {
  const lines = [];
  // lead
  for (const c of grid.cells.filter(c => c.state === 'empty')) for (let i = 0; i < 6; i++) lines.push({ arm: 'lead', list: c.parent_kind, kind: c.parent_kind, move: c.twist, counts: { expected: c.expected, shows: 0, by_luck: grid.empty_cells_against_luck.empty_by_luck } });
  // rare: pairs four or more other shows have, and none on the slate, among moves that hold
  const pair = {}, total = {};
  for (const x of shows) { const t = x.twist, k = x.parents?.[0]?.kind; if (!t || !usable(t.id) || !k) continue;
    const own = new Set([x.owner, ...(x.also || []).map(a => a.owner || a)]);
    for (const o of ['apple', 'hbo'].filter(o => own.has(o)).concat(own.has('apple') || own.has('hbo') ? [] : ['others'])) { ((pair[`${k}/${t.id}`] ??= {})[o] = (pair[`${k}/${t.id}`][o] || 0) + 1); total[o] = (total[o] || 0) + 1; } }
  for (const slate of ['apple', 'hbo']) {
    const l = Object.entries(pair).filter(([, c]) => (c.others || 0) >= 3 && !c[slate]).sort((a, b) => b[1].others - a[1].others || (a[0] < b[0] ? -1 : 1)), used = {}, take = [];
    for (const [k, c] of l) { const [kind, m] = [k.slice(0, k.lastIndexOf('/')), k.slice(k.lastIndexOf('/') + 1)]; if (take.length >= 19 || (used[m] || 0) >= 2) continue; used[m] = (used[m] || 0) + 1;
      take.push({ arm: 'rare', slate, list: kind, kind, move: m, counts: { others: c.others, of_others: total.others, slate: 0, of_slate: total[slate], expected: +(c.others / total.others * total[slate]).toFixed(1) } }); }
    lines.push(...take);
  }
  // recipe: the moves with most shows both sorters put there, twice each
  const both = {}; for (const x of shows) if (x.twist?.clear) both[x.twist.id] = (both[x.twist.id] || 0) + 1;
  const good = V.filter(t => usable(t.id)).sort((a, b) => (both[b.id] || 0) - (both[a.id] || 0)), story14 = good.filter(t => t.kind === 'story').slice(0, 15), format2 = good.filter(t => t.kind === 'format').slice(0, 3);
  for (const t of [...story14, ...format2]) for (let i = 0; i < 2; i++) lines.push({ arm: 'recipe', list: 'elsewhere', kind: null, move: t.id, counts: { examples: both[t.id] } });

  // Whom to choose from. Long runs first, then shuffled: the idea needs a parent people know.
  const kindOf = Object.fromEntries(shows.map(x => [x.id, x.kind])); for (const x of shows) for (const p of x.parents || []) kindOf[p.id] ??= p.kind;
  const lists = {}, strong = l => shuffle(l.sort((a, b) => Math.min(8, b.seasons || 0) - Math.min(8, a.seasons || 0) || (a.key < b.key ? -1 : 1)).slice(0, 60));
  for (const k of new Set(lines.map(l => l.list).filter(k => k !== 'elsewhere'))) lists[k] = strong(Object.entries(kindOf).filter(([id, x]) => x === k && R[id] && !R[id].childrens && !R[id].non_english && long(R[id], 25)).map(([id]) => R[id])).slice(0, k === 'comedy' ? 22 : 13).map(r => r.key);
  const from = (nets, ok, n) => strong(Object.values(R).filter(r => nets.includes(r.from) && ok(r) && !r.childrens && !r.animated && !r.non_english && long(r, 30))).slice(0, n).map(r => r.key);
  lists.elsewhere = [...from(['bbc', 'itv', 'channel-4', 'sky'], () => true, 20), ...from(['abc', 'cbs', 'nbc', 'syndication', 'fox'], r => year(r) && year(r) < 1980, 14), ...from(['the-wb', 'upn', 'syfy'], () => true, 14)];
  save('lines.json', { lines, lists, totals: total });
  const ask = `Someone makes new shows by taking a known show and changing one thing. Your job is to choose the known show for each line.

First come shows in lists, each with a code, its title, its year and its story. Then lines, each naming a list and one change. For each line
choose the show from that list that
- plainly HAS what the change starts from (given as "needs"); a change with nothing to change is no use;
- many people would know, or that stands for a kind of show everybody knows;
- and that you have not chosen yet for another line, as long as there is a good one left.
Answer 0 if no show on the list has what the change needs. Do not stretch: 0 is a good answer.
Then say which tone that known show has, as near as you can: funny, dread or wonder.

Answer with a JSON list, one object per line, in the same order, and nothing else:
[ { "line": 1, "pick": "C3", "has": "what this show has that would be changed, at most 12 words; empty if 0", "tone": "funny" } ]
`;
  const sheet = (name, keep) => {
    const own = lines.map((l, i) => ({ ...l, i })).filter(keep), used = [...new Set(own.map(l => l.list))], code = {};
    const text = used.map((k, a) => `LIST ${k.toUpperCase()}\n${lists[k].map((id, j) => { code[`${String.fromCharCode(65 + a)}${j + 1}`] = id; return `${String.fromCharCode(65 + a)}${j + 1}. ${R[id].title} (${year(R[id]) || '?'}). ${premise({ ...R[id], text: story(R[id]), cast: R[id].cast_names }, 45)}`; }).join('\n')}`).join('\n\n');
    writeFileSync(join(OUT, 'prompts', `${name}.md`), `${ask}\n${text}\n\nLINES\n${own.map((l, j) => `${j + 1}. List ${l.list}. ${move[l.move].name}. ${move[l.move].description.split(/(?<=\.)\s+(?=[A-Z])/)[0]} Needs: ${move[l.move].needs}.`).join('\n')}\n`);
    save(`prompts/${name}-key.json`, { lines: own.map(l => l.i), code }); return own.length;
  };
  console.log('parents-1', sheet('parents-1', l => l.arm !== 'recipe'), 'parents-2', sheet('parents-2', l => l.arm === 'recipe'), Object.fromEntries(Object.entries(lists).map(([k, l]) => [k, l.length])));
}

if (step === 'parents') {
  const { lines, lists, totals } = JSON.parse(readFileSync(join(OUT, 'lines.json'), 'utf8')), tone = { funny: 'amusement', dread: 'dread', wonder: 'wonder' };
  for (const n of ['parents-1', 'parents-2']) {
    const key = JSON.parse(readFileSync(join(OUT, 'prompts', `${n}-key.json`), 'utf8')), l = JSON.parse(readFileSync(join(dir, `${n}.json`), 'utf8'));
    if (l.length !== key.lines.length) throw new Error(`${n}: ${l.length} answers for ${key.lines.length} lines`);
    key.lines.forEach((i, j) => { const id = key.code[l[j].pick] || null; Object.assign(lines[i], { parent: id, has: id ? l[j].has : null, parent_tone: id ? tone[l[j].tone] || null : null, evidence: { tag: 'judged', by: 'a language model, fresh for this sheet', reason: `Chosen from a list by what the move needs (prompts/${n}.md). The tone of the parent is its reading too.` } }); });
  }
  save('lines.json', { lines, lists, totals });
  const ok = lines.filter(l => l.parent && l.parent_tone), by = {}; for (const l of lines) { const k = l.slate ? `${l.arm} ${l.slate}` : l.arm; (by[k] ??= [0, 0])[0]++; if (l.parent) by[k][1]++; }
  console.log(by, `${new Set(ok.map(l => l.parent)).size} different parents for ${ok.length} lines`);
}
