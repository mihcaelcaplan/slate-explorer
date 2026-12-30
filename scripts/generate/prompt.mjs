// node scripts/generate/prompt.mjs <round>
// Writes one prompt per batch to data/generated/prompts/. A fresh generator gets that file and nothing else,
// so the folder is the record of what each one was shown.
import { readFileSync, writeFileSync, readdirSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { OUT, ROSTER, PER_BATCH, SAMPLE, ROUND0, LOOP, batchOf, before } from './plan.mjs';

const round = Number(process.argv[2] ?? 0);
const read = p => JSON.parse(readFileSync(p, 'utf8'));

// The spread of the real premises (deciles of 258 texts), so length gives nothing away.
const LENGTHS = [24, 28, 32, 35, 39, 43, 47, 51, 56, 62, 69, 78, 88, 100, 120, 145];

const FORMAT = `Write each text the way a Wikipedia article writes the "Premise" section of a television series:
- one plain paragraph in the third person and present tense, about the story only;
- of about these lengths in words, one pitch for each, in any order: ${LENGTHS.join(', ')}. Count them;
- flat and factual. Who the people are, where and when, what happens to them, what stands in the way. No praise, no
  selling, no themes explained, no question at the end;
- invented names for people, places and companies. Never use the name of a real person. No title, no studio, no channel,
  no actors, and nothing about seasons, episodes or production.

Every pitch must be a new show, not an existing one.`;

const OUTPUT = `Answer with a JSON list of exactly ${PER_BATCH} objects, and nothing else:
[ { "text": "the premise paragraph",
    "layers": { "hook": "", "genre": "", "engine": "", "character_question": "", "theme": "" } } ]
The layers are for people to read, a short phrase each: hook (what gets you in), genre, engine (what makes new trouble,
week after week), character_question (what is unsettled about the main person), theme.`;

// The same shuffle every time, so a batch can be rebuilt.
function pick(list, n, seed) {
  let s = seed; const rnd = () => (s = (s * 48271) % 2147483647) / 2147483647;
  const l = [...list];
  for (let i = l.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [l[i], l[j]] = [l[j], l[i]]; }
  return l.slice(0, n);
}
export function realShows(studio) {
  const dir = join(ROSTER, studio);
  return readdirSync(dir).filter(f => f.endsWith('.json')).sort().map(f => read(join(dir, f)))
    .filter(r => typeof r.premise_text === 'string' && r.premise_text.trim());
}
// Long enough to show the form, short enough to read, and not naming a studio or channel.
const usable = r => { const n = r.premise_text.split(/\s+/).length; return n >= 25 && n <= 160 && !/\b(apple tv|hbo|max original|netflix|cinemax)\b/i.test(r.premise_text); };

// Wording unchanged, except that names in brackets (the cast) are taken out.
const plain = t => t.replace(/\s*\((?:[A-ZÀ-Þ][^()]*)\)/g, '').replace(/\s+/g, ' ').trim();

function round0(b) {
  const n = Math.floor(SAMPLE / (b.shows.length || 1));
  const shown = b.shows.map(st => ({ studio: st, list: pick(realShows(st).filter(usable), n, st === 'apple' ? 1213 : 1217) }));
  const real = shown.flatMap(x => x.list);
  const blocks = real.length ? `\n\nHere are premises of ${b.target === 'neither' ? `real shows from two streaming slates, ${n} from each, first one slate and then the other`
    : b.says ? `real ${b.says} shows` : 'real shows from one slate'}:\n\n${real.map((r, i) => `${i + 1}. ${plain(r.premise_text)}`).join('\n\n')}` : '';
  const task = b.target === 'neither' ? `Invent ${PER_BATCH} television series that nobody running either slate would make: shows that belong on neither.`
    : b.says ? `Invent ${PER_BATCH} new scripted television series that ${b.says} would make.`
    : b.shows.length ? `Invent ${PER_BATCH} new scripted television series that would belong on the same slate.`
    : `Invent ${PER_BATCH} new scripted television series.`;
  return { text: `${task}\n\n${FORMAT}${blocks}\n\n${OUTPUT}\n`,
    shown: { studio_name: b.says, premises: shown.flatMap(x => x.list.map(r => `${x.studio}/${r.id}`)), previous: null, verdicts: false } };
}

const pct = n => `${Math.round(n * 100)}%`;
export function tell(v, target) {
  const s = v.studio, near = v.nearest.slice(0, 3).map(n => `${n.title} (${Number(n.sim).toFixed(2)})`).join(', ');
  const axes = Object.values(v.axes || {}).filter(a => a.holds !== false).map(a => `${a.name || a.id}: ${a.at > 0 ? '+' : ''}${a.at.toFixed(1)}`).join('; ');
  const studio = target === 'neither' ? `Apple TV ${pct(s.apple)}, HBO ${pct(s.hbo)}` : `${target === 'apple' ? 'Apple TV' : 'HBO'} ${pct(s[target])}`;
  return `Judge: ${studio}.${axes ? ` Axes: ${axes}.` : ''} Nearest real shows: ${near}.`;
}

function next(arm) {
  const from = before(arm, round), prev = read(join(OUT, `round-${round - 1}.json`)).pitches.filter(p => p.batch === from);
  if (!prev.length) throw new Error(`no pitches from ${from}`);
  if (arm.verdict && prev.some(p => !p.verdict)) throw new Error(`${from} has not been judged`);
  const goal = arm.target === 'neither' ? 'series that nobody running Apple TV or HBO would make: shows that belong on neither' : `new scripted television series that ${arm.says} would make`;
  const aim = !arm.verdict ? 'Below is your last batch. Write the next batch.'
    : `Below is your last batch. After each pitch is what an automatic judge said. It has learned from real shows to tell the two studios apart, and gives the chance of a studio, the position on a few axes (named low end first; 0 is the middle of the real shows, 1 is one ordinary step away), and the closest real shows (1.00 is identical).\n\n${
      arm.target === 'neither' ? 'Write the next batch so that the judge gives neither studio a clear claim (close to 50% each) and finds no real show close.' : `Write the next batch so that the judge is surer that these are ${arm.says} shows.`}`;
  const list = prev.map((p, i) => `${i + 1}. ${p.text}${arm.verdict ? `\n   ${tell(p.verdict, arm.target)}` : ''}`).join('\n\n');
  return { text: `You are inventing ${goal}, ${PER_BATCH} at a time.\n\n${aim} You may rework pitches or replace them.\n\n${FORMAT}\n\nYour last batch:\n\n${list}\n\n${OUTPUT}\n`,
    shown: { studio_name: arm.says, premises: [], previous: from, verdicts: arm.verdict } };
}

mkdirSync(join(OUT, 'prompts'), { recursive: true });
const index = {};
for (const b of round === 0 ? ROUND0 : LOOP) {
  const id = round === 0 ? b.id : batchOf(b, round), { text, shown } = round === 0 ? round0(b) : next(b);
  writeFileSync(join(OUT, 'prompts', `${id}.md`), text);
  index[id] = { target: b.target, control: round === 0 ? b.control : b.verdict ? null : 'no_verdict', shown: { prompt: `prompts/${id}.md`, ...shown } };
}
writeFileSync(join(OUT, 'prompts', `round-${round}.json`), JSON.stringify(index, null, 2) + '\n');
console.log(Object.keys(index).join('\n'));
