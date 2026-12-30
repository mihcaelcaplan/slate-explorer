// Myths as parents for scripts/propose, and a small pilot.
//   node scripts/myths/parents.mjs file             data/myths/parents.json: entries shaped like `shows` in scripts/propose/source.mjs
//   node scripts/myths/parents.mjs match            a prompt: which of four moves has something to start from in each story?
//   node scripts/myths/parents.mjs prompt           the pilot's writer prompts: 12 myth parents, 12 show parents, same moves and tones
//   node scripts/myths/parents.mjs collect          answers -> data/myths/pilot/pitches.json (for voice.py) and one reader sheet with disguised real shows
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join } from 'node:path';
import { ROOT, TONES } from '../propose/plan.mjs';
import { source } from '../propose/source.mjs';
import { premise } from '../propose/premise.mjs';
import { FORMAT, OUTPUT_LAYERS } from '../propose/format.mjs';
const OUT = join(ROOT, 'data/myths'), PILOT = join(OUT, 'pilot'), ANS = join(process.env.MYTHS_WORK || join(ROOT, 'scripts/myths/.cache/work'), 'answers'), N = 12;
const json = f => JSON.parse(readFileSync(f, 'utf8')), save = (f, d) => writeFileSync(f, JSON.stringify(d, null, 1) + '\n'), h = t => createHash('sha1').update(t).digest('hex');
mkdirSync(PILOT, { recursive: true });
// Stories held by particular peoples, clans or custodians: there to be read and compared, not to be turned into a show without asking them.
const ASK = new Set(['aboriginal-australian', 'navajo', 'pacific-northwest', 'pueblo-plains-woodlands', 'maori', 'hawaiian', 'ainu-ryukyuan']);
const REAL = new Set(['igbo-landing', 'flying-africans']); // the remembered deaths of real, enslaved people: a record to read, not material
const dirs = readdirSync(OUT, { withFileTypes: true }).filter(d => d.isDirectory() && !['asked', 'pilot'].includes(d.name)).map(d => d.name);
const myths = () => dirs.flatMap(d => readdirSync(join(OUT, d)).filter(f => f.endsWith('.json')).map(f => json(join(OUT, d, f))));
const full = p => ['who', 'where', 'wants', 'obstacle', 'repeats'].map(k => p[k].trim().replace(/[.]?$/, '.')).join(' ');

function file() {
  const G = existsSync(join(OUT, 'regions.json')) ? json(join(OUT, 'regions.json')) : null, at = {};
  for (const r of G?.list || []) for (const id of r.members) at[id] = r;
  const shows = {};
  for (const m of myths()) {
    const r = at[m.id];
    shows[`myth/${m.id}`] = { title: m.title, platform: null, year: null, studio: null, url: m.wikipedia_url, text: full(m.pilot.named), masked: full(m.pilot.masked), opening: m.pilot.masked.opening, seasons: null, status: null, cast: [], own_kind: 'myth', kind: null, twist: null, parents: [],
      myth: { tradition: m.tradition, region: r ? { id: r.region, name: r.name, state: r.state } : null, care: m.care, ask_first: ASK.has(m.tradition) || REAL.has(m.id) || /secret|restricted|initiat/i.test(m.evidence.care && m.care || '') },
      evidence: { tag: 'judged', reason: `The story restated as the opening situation of a series by a language model, from ${m.page.url}` } };
  }
  save(join(OUT, 'parents.json'), { note: 'Merge `shows` into source().shows in scripts/propose/source.mjs. `text` is what premise() reads. ask_first: stories held by particular peoples or partly restricted; leave them out of proposals unless someone has asked.', evidence: { ask_first: { tag: 'judged', reason: "The lane's caution, by tradition and by what the page says; not a ruling by any community." } }, shows });
  const v = Object.values(shows); console.log(v.length, 'parents;', v.filter(x => x.myth.ask_first).length, 'to ask first');
}

async function match() {
  const src = await source(), P = json(join(OUT, 'parents.json')).shows, T = src.twists.filter(t => t.form === 'story'), used = {}, usedR = {};
  // One story from each of twelve traditions, from the regions shows gather around least, open to use.
  const G = json(join(OUT, 'regions.json')), pull = Object.fromEntries(G.list.map(r => [r.region, r.pull]));
  const M = Object.entries(P).filter(([, x]) => !x.myth.ask_first && !['greek', 'folk-tale-types', 'arthurian', 'hebrew-bible', 'norse', 'roman'].includes(x.myth.tradition)).sort((a, b) => pull[a[1].myth.region.id] - pull[b[1].myth.region.id] || (h(a[0]) < h(b[0]) ? -1 : 1));
  const pick = []; for (const [id, x] of M) if (pick.length < N && !used[x.myth.tradition] && (usedR[x.myth.region.id] || 0) < 3) { used[x.myth.tradition] = 1; usedR[x.myth.region.id] = (usedR[x.myth.region.id] || 0) + 1; pick.push(id); }
  const shows = Object.keys(src.shows).filter(id => src.shows[id].text && src.shows[id].text.split(' ').length > 50 && src.shows[id].parents.length).sort((a, b) => (h('c' + a) < h('c' + b) ? -1 : 1)).slice(0, N);
  const rows = [...pick, ...shows].sort((a, b) => (h('o' + a) < h('o' + b) ? -1 : 1)).map((id, i) => ({ n: i + 1, id, moves: [...T].sort((a, b) => (h(id + a.id) < h(id + b.id) ? -1 : 1)).slice(0, 6).map(t => t.id) }));
  const name = Object.fromEntries(T.map(t => [t.id, `${t.name}. ${t.says}`]));
  writeFileSync(join(PILOT, 'match.md'), `For each story below, choose the one change from its list that has something to start from: the story must really have what the change
moves away from (a change from one lead to a group needs a story carried by one person). If several do, take the one that would change the story most.
Write a JSON list to the file you were told to write: [ { "n": 1, "move": "the-id", "why": "a few words" } ]

${rows.map(r => `${r.n}. ${P[r.id] ? P[r.id].masked : premise(src.shows[r.id])}\n${r.moves.map(m => `   - ${m}: ${name[m]}`).join('\n')}`).join('\n\n')}\n`);
  save(join(PILOT, 'match-key.json'), rows); console.log(rows.length);
}

async function prompt() {
  const src = await source(), P = json(join(OUT, 'parents.json')).shows, T = Object.fromEntries(src.twists.map(t => [t.id, t])), key = json(join(PILOT, 'match-key.json')), a = Object.fromEntries(json(join(ANS, 'match.json')).map(x => [x.n, x.move])), B = {};
  for (const arm of ['myth', 'show']) {
    const cells = key.filter(r => (arm === 'myth') === r.id.startsWith('myth/')).map((r, i) => ({ parent: r.id, twist: a[r.n], tone: TONES[i % 3].id }));
    const w = arm === 'myth' ? 'story' : 'show';
    const extra = arm === 'myth' ? ' The known story is an old one: move it to a time, place and people of your own, and keep nothing that belongs to its tradition (no gods, creatures, rites or objects of it), only what the people in it want and what stands in the way.' : '';
    writeFileSync(join(PILOT, `${arm}-1.md`), `Invent ${N} new scripted television series, one for each known ${w} below, in the same order. Each keeps what makes the known ${w} work and makes one change to it, of the kind named; the examples show such changes made to other shows, so make your own. The change must drive the story in every episode, and nothing else about it should be odd. People, place and names are new: someone who knows the first ${w} should see where it came from, but not take it for the same ${w}.${extra} The tone must be plain from what happens, not from adjectives.

${FORMAT(N)}

${cells.map((c, i) => `${i + 1}. Known ${w}: ${premise(arm === 'myth' ? P[c.parent] : src.shows[c.parent])}\n   The one change: ${T[c.twist].name}. ${T[c.twist].says} For example: ${T[c.twist].moves.slice(0, 3).join(' ')}\n   Tone: ${TONES.find(t => t.id === c.tone).says}`).join('\n\n')}

${OUTPUT_LAYERS(N, '\n    "lineage": "A hospital drama, but every episode is one real hour, and it is funny",', '\nlineage says outright what kind of story it comes from, what is changed, and the tone, in one plain sentence, without naming any existing work.')}\n`);
    B[`${arm}-1`] = { arm, cells };
  }
  save(join(PILOT, 'batches.json'), B); console.log(Object.keys(B));
}

function collect() {
  const B = json(join(PILOT, 'batches.json')), pitches = [];
  for (const [batch, b] of Object.entries(B)) {
    const l = json(join(ANS, `${batch}.json`)); if (l.length !== N) throw new Error(`${batch}: ${l.length}`);
    l.forEach((p, i) => pitches.push({ id: `${batch}-${String(i + 1).padStart(2, '0')}`, batch, arm: b.arm, kind: null, ...b.cells[i], lineage: p.lineage, text: p.text.trim(), layers: p.layers, evidence: { tag: 'judged', by: 'a language model, fresh for this batch', reason: `Invented from data/myths/pilot/${batch}.md. Fiction: not a real or planned show.` } }));
  }
  save(join(PILOT, 'pitches.json'), { note: 'Fiction, invented to test the method. Not real or planned shows.', pitches });
  const ask = readFileSync(join(ROOT, 'data/proposals/prompts/reader-01.md'), 'utf8').split('} ]\n')[0] + '} ]\n'; // the same questions the app lane's readers get
  const L = [...pitches, ...json(join(ROOT, 'data/proposals/plants.json')).plants.slice(0, 8).map(p => ({ id: `plant:${p.id}`, text: p.text }))].sort((a, b) => (h('r' + a.id) < h('r' + b.id) ? -1 : 1));
  writeFileSync(join(PILOT, 'reader.md'), `${ask}\n${L.map((p, i) => `${i + 1}. ${p.text}`).join('\n\n')}\n`); save(join(PILOT, 'reader-key.json'), L.map(p => p.id)); console.log(pitches.length, L.length);
}
await ({ file, match, prompt, collect })[process.argv[2]]();
