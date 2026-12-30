// node scripts/propose/prompt.mjs   From lines.json (wide.mjs) to one prompt per arm in prompts/. A fresh writer gets that file and
// nothing else. 12 pitches an arm, the same lengths in each, so the arms can be compared.
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { OUT, ROOT, TONES } from './plan.mjs';
import { records, story, year } from './pool.mjs';
import { premise } from './premise.mjs';
import { FORMAT, OUTPUT_LAYERS } from './format.mjs';

const N = 12, T = f => JSON.parse(readFileSync(join(ROOT, 'data/twists', f), 'utf8')), R = records(), V = T('vocabulary.json').twists;
const move = Object.fromEntries(V.map(t => [t.id, t])), tone = Object.fromEntries(TONES.map(t => [t.id, t])), { lines } = JSON.parse(readFileSync(join(OUT, 'lines.json'), 'utf8'));
let s = 8086; const rnd = () => (s = (s * 48271) % 2147483647) / 2147483647, shuffle = l => l.map(x => [rnd(), x]).sort((a, b) => a[0] - b[0]).map(x => x[1]);
const text = (id, n) => premise({ ...R[id], text: story(R[id]), cast: R[id].cast_names }, n);

// One line for each parent, arms in turn; two lines of a move or a cell only when there is no other.
const used = new Set(), fit = lines.filter(l => l.parent && l.parent_tone);
function take(l, n) { const seen = {}, out = []; for (let round = 0; out.length < n && round < 9; round++) for (const x of l) { const k = `${x.kind}/${x.move}`; if (out.length >= n || out.includes(x) || used.has(x.parent) || (seen[k] || 0) > round) continue; used.add(x.parent); seen[k] = (seen[k] || 0) + 1; out.push(x); } return out; }
const lead = take(fit.filter(l => l.arm === 'lead'), N), rare = [...take(fit.filter(l => l.slate === 'apple'), N / 2), ...take(fit.filter(l => l.slate === 'hbo'), N / 2)], recipe = take(fit.filter(l => l.arm === 'recipe'), N);
// The controls draw on rare and recipe, six and six: their parents without a move, their moves with a parent nobody chose.
const base = [...rare.filter((_, i) => i % 2 === 0), ...recipe.filter((_, i) => i % 2 === 0)].slice(0, N);
const any = shuffle(Object.values(R).filter(r => !r.childrens && !r.animated && !r.non_english && (r.seasons || 0) >= 2 && (story(r) || '').split(/\s+/).length >= 30 && !used.has(r.key)).sort((a, b) => (a.key < b.key ? -1 : 1)));
const arms = { lead, rare, recipe, no_move: base.map(l => ({ ...l, move: null, aimed: l.move })), random: base.map((l, i) => ({ ...l, parent: any[i].key, has: null })) };

// Two real shows that made this move, from pairs that are really related: a stated parent, or one the blind reader called
// \"that show with a change\" or closer.
const url = Object.fromEntries(Object.values(R).filter(r => r.wikipedia_url).map(r => [r.key, r.wikipedia_url])), near = {};
for (const e of T('graph.json').edges) if (e.how === 'stated' || e.confidence >= 2) near[e.child] = e.parent;
const real = {}; for (const x of T('shows.json').shows) { const p = x.parents?.[0]; if (x.twist?.clear && p && url[x.id] && near[url[x.id]] === url[p.id] && R[x.id] && R[p.id] && story(R[x.id]) && story(R[p.id])) (real[x.twist.id] ??= []).push({ child: x.id, parent: p.id, move: x.twist.move }); }
const examples = l => (real[l.move] || []).filter(e => ![l.parent].includes(e.parent) && ![l.parent].includes(e.child)).slice(0, 2);

const index = {};
for (const [arm, l] of Object.entries(arms)) {
  const first = arm === 'no_move' ? `Invent ${N} new scripted television series, one for each known show below, in the same order. Each is a new show of the same kind, in the tone named, with its own people, place and story.`
    : `Invent ${N} new scripted television series, one for each known show below, in the same order. Each keeps what makes the known show work and makes the one change named. The change must drive the story in every episode, and nothing else about it should be odd. People, place and names are new: someone who knows the first show should see where it came from, but not take it for the same show.`;
  const body = l.map((x, i) => { const ex = x.move ? examples(x) : [];
    return `${i + 1}. Known show: ${text(x.parent, 100)}${x.move ? `\n   The one change: ${move[x.move].name}. ${move[x.move].description.split(/(?<=\\.)\\s+(?=[A-Z])/)[0]}` : ''}${ex.length ? `\n   Shows that made this change to another: ${ex.map((e, j) => `(${j + 1}) from “${text(e.parent, 28)}” to “${text(e.child, 28)}”`).join(' ')}` : ''}\n   Tone: ${tone[x.parent_tone].says}`; }).join('\n\n');
  const lin = arm === 'no_move' ? '\n    "lineage": "A hospital drama",' : '\n    "lineage": "A hospital drama, but every episode is one real hour, and it is funny",';
  writeFileSync(join(OUT, 'prompts', `${arm}.md`), `${first} The tone must be plain from what happens, not from adjectives.\n\n${FORMAT(N)}\n\n${body}\n\n${OUTPUT_LAYERS(N, lin, `\nlineage says outright what kind of show it comes from${arm === 'no_move' ? '' : ', what is changed, and the tone'}, in one plain sentence, without naming any existing show.`)}\n`);
  index[arm] = { arm, run: 1, prompt: `prompts/${arm}.md`, cells: l.map(x => ({ kind: x.kind, parent: x.parent, given: x.move, twist: x.aimed || x.move, tone: x.parent_tone, slate: x.slate || null, from_arm: x.arm, counts: x.counts, has: x.has, examples: x.move ? examples(x).map(e => [e.parent, e.child]) : [] })) };
}
writeFileSync(join(OUT, 'prompts', 'batches.json'), JSON.stringify({ vocabulary: { from: 'data/twists', pool: T('vocabulary.json').pool }, batches: index }, null, 1) + '\n');
for (const [a, l] of Object.entries(arms)) console.log(a.padEnd(8), l.length, l.map(x => `${R[x.parent].title} (${year(R[x.parent])}) ${x.move || '-'}${x.slate ? ` [${x.slate}]` : ''} ex${x.move ? examples(x).length : 0}`).join('; '));
