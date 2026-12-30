// One rewrite of every proposal in answer to the reader's objection, then judged by readers who know nothing of it.
//   rewrite.mjs write <folder>             sheets for the writers
//   rewrite.mjs collect <folder>           their answers -> data/proposals/second/pitches.json
//   rewrite.mjs read <folder>              sheets for fresh readers, and for judges of the old objection
//   rewrite.mjs keep <folder>              their answers -> second/read.json
// Two arms: "answered" (the writer is told the objection) and "polished" (40 of the same pitches, told only to improve them).
// The first versions are read again too, by the same fresh readers, on other sheets than their rewrites: an objection that
// goes away when nothing was changed was never much of one. second/ has the same shape as data/proposals, so readback.py and
// voice.py run on it with PROPOSALS_DIR=data/proposals/second.
//
// ROUND=third is the way to do it from now on: the writer must keep the change and the parent, and a rewrite that loses either is
// not used. No "polished" arm (second/ showed what it shows). The first versions go through the read-back once more, untouched, so we
// know how often a change is \"lost\" when nothing was done.
import { mkdirSync, readFileSync, writeFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { OUT, TONES } from './plan.mjs';
import { ASK } from './ask.mjs';
import { LAYERS } from '../../src/core/evidence.js';
import { source } from './source.mjs';
import { premise } from './premise.mjs';

const [, , step, dir] = process.argv, ROUND = process.env.ROUND || 'third', GUARD = ROUND !== 'second', TWO = join(OUT, ROUND);
const read = f => JSON.parse(readFileSync(join(OUT, f), 'utf8')), save = (f, d) => writeFileSync(join(TWO, f), JSON.stringify(d, null, 1) + '\n');
const answer = n => JSON.parse(readFileSync(join(dir, n, 'answer.json'), 'utf8'));
const src = await source(), T = Object.fromEntries(src.twists.map(t => [t.id, t])), N = Object.fromEntries(TONES.map(t => [t.id, t]));
const first = read('checked.json').pitches.filter(p => ['cell', 'other_tone'].includes(p.arm)), open = first.filter(p => p.checks.why_empty && p.checks.why_empty.kind !== 'none');
let s = 31337; const rnd = () => (s = (s * 48271) % 2147483647) / 2147483647;
const shuffle = l => { const x = [...l]; for (let i = x.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [x[i], x[j]] = [x[j], x[i]]; } return x; };
const words = t => t.split(/\s+/).length, chunk = (l, n) => { const k = Math.max(1, Math.ceil(l.length / n)); return Array.from({ length: k }, (_, i) => l.filter((_, j) => j % k === i)); };
const FREE = `Keep three things: the kind of show it comes from, the one change, and the tone, which must be plain from what happens. Do not
move closer to the known show or to any other existing show; if in doubt, move away. Names may stay or change.`;
const KEEP = `Three things must survive, and are checked by readers who see only your text:
- The one change drives the story. Somebody who reads the known show and then yours must name this change first, before anything
  else that differs. If your answer to the objection brings in a second new idea, make that idea small or find another answer.
- Where it comes from still shows: the same kind of people in the same kind of situation. Yet nobody may take it for that show.
- The tone, plain from what happens.
So change as little as the objection needs, and nothing else. Names may stay or change.`;
function sheet(name, text) { for (const d of [join(dir, name), join(TWO, 'prompts')]) mkdirSync(d, { recursive: true }); writeFileSync(join(dir, name, 'task.md'), text); writeFileSync(join(TWO, 'prompts', `${name}.md`), text); }

if (step === 'write') {
  const key = {}, polished = shuffle(open).slice(0, 40);
  const make = (arm, list) => chunk(list, 16).forEach((l, k) => {
    const name = `${arm}-${k + 1}`, told = arm === 'answered'; key[name] = l.map(p => p.id);
    sheet(name, `Below are ${l.length} pitches for television series. Each came from a known show with one change and one tone. ${told
      ? 'With each is the objection of a reader who saw only the pitch.\n\nRewrite each pitch once so that the objection no longer holds. Answer it in the story: change who, where, what drives each episode,\nor what is at stake. Do not argue with it, mention it, or hide the weak spot.'
      : '\n\nRewrite each pitch once to make it a stronger pitch, in whatever way you see fit. Do it in the story: who, where, what drives\neach episode, or what is at stake.'}
${GUARD ? KEEP : FREE}

Write as before: one plain paragraph like the "Premise" section of a Wikipedia article, third person, present tense, the story
only, flat and factual. At most 20 words longer than the pitch you were given. Invented names only, never a real person. No
title, channel, seasons or episodes.

Answer with a JSON list of exactly ${l.length} objects, in the same order, and nothing else:
[ { "text": "the new premise", "lineage": "one plain sentence: what kind of show it comes from, what is changed, and the tone; name no existing show",
    "answer": "what you changed in the story, and why that helps, at most 20 words",
    "answered": true, "layers": { "hook": "", "genre": "", "engine": "", "character_question": "", "theme": "" } } ]
"answered" is false if ${told ? 'the objection cannot be met without giving up the change or the tone' : 'you see nothing to improve'}; still give your best version.

${l.map((p, i) => `${i + 1}. Known show: ${premise(src.shows[p.parent], 60)}
   The one change: ${T[p.twist].name}. ${T[p.twist].says}
   Tone: ${N[p.tone].says}
   Pitch (${words(p.text)} words): ${p.text}${told ? `\n   Objection: ${p.checks.why_empty.text}` : ''}`).join('\n\n')}\n`);
  });
  make('answered', open); if (!GUARD && process.env.CONTROL !== 'off') make('polished', polished);
  save('prompts/writers.json', key); console.log(Object.entries(key).map(([k, v]) => `${k}: ${v.length}`).join(', '));
}

if (step === 'collect') {
  const key = JSON.parse(readFileSync(join(TWO, 'prompts/writers.json'), 'utf8')), of = Object.fromEntries(first.map(p => [p.id, p])), out = [], bad = [];
  for (const [name, ids] of Object.entries(key)) {
    const l = answer(name), arm = name.replace(/-\d+$/, '');
    if (l.length !== ids.length) { bad.push(`${name}: ${l.length} answers for ${ids.length}`); continue; }
    ids.forEach((id, i) => {
      const p = of[id], a = l[i], n = words(a.text || ''), by = 'a language model, fresh for this sheet', reason = `Rewritten from ${id} (second/prompts/${name}.md)${arm === 'answered' ? ', told the objection' : ', not told the objection'}. Fiction.`;
      if (n < 18 || n > words(p.text) + 35) bad.push(`${id}: ${words(p.text)} -> ${n} words`);
      if (!a.lineage || !a.answer) bad.push(`${id}: no lineage or answer`);
      out.push({ id: `${id}~${arm === 'answered' ? 'a' : 'p'}`, of: id, batch: `${arm}:${p.batch}`, arm, run: p.run, kind: p.kind, parent: p.parent, twist: p.twist, tone: p.tone, aimed_twist: p.aimed_twist, lineage: a.lineage, text: a.text.trim(), answer: a.answer, answered: a.answered !== false,
        layers: Object.fromEntries(LAYERS.map(k => [k, a.layers?.[k] || null])), evidence: Object.fromEntries(['text', 'lineage', 'layers', 'answer'].map(k => [k, { tag: 'judged', by, reason }])) });
    });
  }
  if (bad.length) console.log(bad.join('\n'));
  if (bad.some(b => /answers for|no lineage/.test(b))) process.exit(1);
  if (GUARD) for (const p of open) out.push({ id: `${p.id}~1`, of: p.id, batch: `first_again:${p.batch}`, arm: 'first_again', run: p.run, kind: p.kind, parent: p.parent, twist: p.twist, tone: p.tone, aimed_twist: p.aimed_twist, lineage: p.lineage, text: p.text, layers: p.layers, evidence: p.evidence });
  save('pitches.json', { pitches: out });
  const grow = a => { const l = out.filter(p => p.arm === a); return Math.round(l.reduce((x, p) => x + words(p.text) - words(of[p.of].text), 0) / l.length); };
  console.log(`${out.length} rewrites; words added on average: answered ${grow('answered')}, ${GUARD ? '' : `polished ${grow('polished')}`}; writers said it could not be met: ${out.filter(p => p.arm === 'answered' && !p.answered).length}`);
}

if (step === 'read' || step === 'keep') {
  const two = JSON.parse(readFileSync(join(TWO, 'pitches.json'), 'utf8')).pitches, plants = read('plants.json').plants, keyFile = join(TWO, 'prompts/readers.json');
  const all = [...open.map(p => ({ id: `${p.id}~1`, of: p.id, text: p.text })), ...two.filter(p => p.arm !== 'first_again').map(p => ({ id: p.id, of: p.of, text: p.text }))];
  const objection = Object.fromEntries(open.map(p => [p.id, p.checks.why_empty.text]));
  // Versions of one pitch never share a sheet: walk the pitches in a shuffled order and deal each one's versions to sheets in turn.
  const deal = (n, all) => { const sheets = Array.from({ length: n }, () => []); let at = 0; for (const p of shuffle(open)) for (const v of shuffle(all.filter(x => x.of === p.id))) sheets[at++ % n].push(v); return sheets.map(shuffle); };
  if (step === 'read') {
    const key = {};
    // Under the guard the readers need only the rewrites; the judges get both versions either way.
    (GUARD ? deal(4, all.filter(x => !x.id.endsWith('~1'))) : deal(10, all)).forEach((l, k) => { const old = Array.from({ length: 4 }, (_, i) => plants[(k * 4 + i) % plants.length]).map(p => ({ id: `plant:${p.id}`, text: p.text })), list = shuffle([...l, ...old]), name = `reader-${String(k + 1).padStart(2, '0')}`;
      key[name] = list.map(x => x.id); sheet(name, `${ASK}\n${list.map((p, i) => `${i + 1}. ${p.text}`).join('\n\n')}\n`); });
    deal(GUARD ? 3 : 4, all).forEach((l, k) => { const name = `judge-${k + 1}`; key[name] = l.map(x => x.id);
      sheet(name, `Below are ${l.length} pitches for television series, each with one objection somebody raised. For each, read the pitch and say whether the
objection holds for this pitch as it is written. It may hold fully, or the pitch may already deal with it. Judge the pitch, not the wording
of the objection; if the objection speaks of something that is not in the pitch, it does not hold.

Answer with a JSON list of exactly ${l.length} objects, in the same order, and nothing else:
[ { "n": 1, "holds": "yes, partly or no", "because": "at most 15 words" } ]

${l.map((x, i) => `${i + 1}. Pitch: ${x.text}\n   Objection: ${objection[x.of]}`).join('\n\n')}\n`); });
    writeFileSync(keyFile, JSON.stringify(key, null, 1) + '\n'); console.log(Object.entries(key).map(([k, v]) => `${k}: ${v.length}`).join(', '));
  } else {
    const key = JSON.parse(readFileSync(keyFile, 'utf8')), readers = {}, judges = {}, seen = [];
    for (const [name, ids] of Object.entries(key)) { const l = answer(name); if (l.length !== ids.length) throw new Error(`${name}: ${l.length} answers for ${ids.length}`);
      ids.forEach((id, i) => { if (name.startsWith('judge')) judges[id] = { holds: String(l[i].holds).toLowerCase().trim(), because: l[i].because, by: name }; else if (id.startsWith('plant:')) seen.push({ id, title: l[i].title, sure: +l[i].sure || 0 }); else readers[id] = { ...l[i], n: undefined, by: name }; }); }
    save('read.json', { readers, judges, plants: seen }); console.log(`${Object.keys(readers).length} read, ${Object.keys(judges).length} judged, ${seen.length} plants`);
  }
}
