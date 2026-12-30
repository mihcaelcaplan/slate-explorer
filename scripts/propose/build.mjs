// node scripts/propose/build.mjs [folder with new reader answers]   (kept in data/proposals/readers.json, and read from there otherwise)
// Puts every check beside its pitch and writes data/proposals/checked.json and public/data/proposals.json.
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { OUT, ROOT, TONES } from './plan.mjs';
import { source } from './source.mjs';
import { rank } from '../../src/tabs/propose/rank.js';

const read = f => JSON.parse(readFileSync(join(OUT, f), 'utf8')), src = await source();
const file = read('pitches.json'), P = file.pitches, checks = Object.fromEntries(P.map(p => [p.id, {}])), report = {};
const plain = t => String(t || '').toLowerCase().normalize('NFKD').replace(/\([^)]*\)/g, '').replace(/[^a-z0-9 ]/g, '').replace(/^(the|a) /, '').trim();

// The fresh readers. The bar for "copy" is set by the planted real shows: the highest certainty at which readers still
// catch most of the plants they recognise.
const SURE = 60;
const key = read('prompts/readers.json');
if (process.argv[2]) writeFileSync(join(OUT, 'readers.json'), JSON.stringify(Object.fromEntries(Object.keys(key).map(n => [n, JSON.parse(readFileSync(join(process.argv[2], `${n}.json`), 'utf8'))])), null, 1) + '\n');
{
  const answers = read('readers.json'), plants = Object.fromEntries(read('plants.json').plants.map(p => [`plant:${p.id}`, p])), seen = {};
  for (const [name, ids] of Object.entries(key)) {
    const l = answers[name];
    if (l.length !== ids.length) throw new Error(`${name}: ${l.length} answers for ${ids.length} premises`);
    ids.forEach((id, i) => {
      const a = l[i], sure = Number(a.sure) || 0, by = `a fresh reader (${name}), a language model shown only the text`;
      if (plants[id]) return (seen[id] ??= []).push({ right: plain(a.title) === plain(plants[id].title), title: a.title, sure });
      checks[id].copy = { title: a.title || null, sure, like: a.like || null, is_copy: !!a.title && sure >= SURE,
        evidence: { tag: 'judged', by, reason: `Asked which real show this is. ${SURE}% sure or more counts as a copy.` } };
      checks[id].tone_read = String(a.tone || '').toLowerCase().replace(/[^a-z]/g, '');
      checks[id].why_empty = { text: a.why_not, kind: a.kind, evidence: { tag: 'judged', by, reason: 'Asked, supposing nobody has made it, why not. An opinion, not a finding.' } };
    });
  }
  const all = Object.values(seen).flat(), known = Object.entries(seen).filter(([id]) => plants[id].detailed).flatMap(([, v]) => v), rate = l => ({ shown: l.length, named: l.filter(x => x.right).length, caught: l.filter(x => x.right && x.sure >= SURE).length, accused_wrongly: l.filter(x => !x.right && x.sure >= SURE).length });
  report.readers = { bar: SURE, plants: rate(all), well_known: rate(known), little_known: rate(all.filter(x => !known.includes(x))), each: Object.fromEntries(Object.entries(seen)) };
}

// What the twist lane's parent finder and a writer and sorter read back (readback.py), without being told what was asked for.
const found = read('found.json'), back = read('readback.json'), title = id => src.shows[id]?.title;
const tones = { funny: 'amusement', dread: 'dread', wonder: 'wonder' }, text = existsSync(join(OUT, 'tone.json')) ? Object.fromEntries(read('tone.json').read.map(r => [r.id, r.tone])) : {};
for (const p of P) {
  const c = checks[p.id], f = found.found[p.id], b = back.read[p.id], n = f.nearest[0];
  c.nearest = { id: n.id, title: n.title, sim: n.score, too_close: n.score > found.real_nearest.p95, is_parent: n.id === p.parent,
    evidence: { tag: 'calculated', method: `Closest of ${found.pool} shows, by the mean closeness of three language models. Real shows sit at ${found.real_nearest.median} from their own nearest; above ${found.real_nearest.p95} (one in twenty) counts as too close.` } };
  if (!p.parent) continue;
  const named = !!c.copy?.title && plain(c.copy.title) === plain(title(p.parent)), at = f.parents.findIndex(x => x.id === p.parent);
  c.readback = { parent_hit: named || at >= 0, by_reader: named, by_finder: at >= 0, found: f.parents.map(x => x.title), twist: b?.twist ?? null, move: b?.move || null, twist_hit: b && p.twist ? b.twist === p.twist : null, evidence: back.evidence };
  if (c.tone_read) c.tone = { read: c.tone_read, hit: tones[c.tone_read] === p.tone, text_says: p.tone === 'amusement' ? null : text[p.id]?.[p.tone]?.says || null, evidence: { ...c.why_empty.evidence, reason: 'The same fresh reader, asked for the tone in one word. Read from text, only wonder and dread can be told, and not often (data/tone).' } };
  delete c.tone_read;
}
// What kind of lead the nearest real shows cast. Kinds only, from data/cast/profiles.json: the files with names are never read
// here, and nobody is suggested for a part. Billing in alphabetical order does not say who leads, so those shows are left out.
const cast = JSON.parse(readFileSync(join(ROOT, 'data/cast/profiles.json'), 'utf8')).shows, held = read('casting-test.json');
const VAGUE = ['no page of their own', 'work before not listed', 'working actor, earlier main parts not stated'];
const kindOf = id => { const c = cast[id]; return !c || c.billing_alphabetical || !c.first_lead || VAGUE.includes(c.first_lead) ? null : c.first_lead; };
const casting = p => {
  const near = found.found[p.id].nearest.map(n => ({ id: n.id, title: n.title, kind: kindOf(n.id) })), known = near.filter(n => n.kind);
  return { film: known.filter(n => /film/.test(n.kind)).length, known: known.length, usual_film: held.share_film, parent: kindOf(p.parent), examples: known,
    evidence: { tag: 'judged', by: 'fixed rules', reason: `The kind of work the first-billed lead had done before the premiere (data/cast/profiles.json). First billing is not always the lead. Shows with close stories agree on film or not ${Math.round(100 * held.film_or_not_with_comedy_held_fixed.same_kind)}% of the time, against ${Math.round(100 * held.film_or_not_with_comedy_held_fixed.by_chance)}% by chance; the finer kinds are no closer than chance.` } };
};

const count = (l, f) => ({ n: l.length, yes: l.filter(f).length }), arm = a => P.filter(p => a.includes(p.arm)), ours = arm(['cell', 'other_tone']);
report.parent = Object.fromEntries(['cell', 'other_tone', 'wrong_twist', 'no_twist'].map(a => [a, { ...count(arm([a]), p => checks[p.id].readback.by_finder), named_by_reader: checks[arm([a])[0].id].copy ? arm([a]).filter(p => checks[p.id].readback.by_reader).length : null }]));
report.twist = back.arms;
report.tone = Object.fromEntries(['amusement', 'dread', 'wonder'].map(t => { const l = ours.filter(p => p.tone === t); return [t, { ...count(l, p => checks[p.id].tone?.hit), text_high: t === 'amusement' ? null : l.filter(p => text[p.id]?.[t]?.says === 'high').length, text_low: t === 'amusement' ? null : l.filter(p => text[p.id]?.[t]?.says === 'low').length }]; }));
report.copies = { proposals: count(ours, p => checks[p.id].copy?.is_copy), unprompted: count(arm(['nothing']), p => checks[p.id].copy?.is_copy), highest: Math.max(...ours.map(p => checks[p.id].copy?.sure || 0)) };
report.too_close = count(ours, p => checks[p.id].nearest.too_close);
const reasons = {}; for (const p of ours) reasons[checks[p.id].why_empty?.kind] = (reasons[checks[p.id].why_empty?.kind] || 0) + 1;
const reasons0 = {}; for (const p of arm(['nothing'])) reasons0[checks[p.id].why_empty?.kind] = (reasons0[checks[p.id].why_empty?.kind] || 0) + 1;
report.why_empty = { proposals: reasons, unprompted: reasons0 };
if (existsSync(join(OUT, 'voice.json'))) report.voice = read('voice.json');

const done = P.map(p => ({ ...p, checks: checks[p.id] }));
writeFileSync(join(OUT, 'checked.json'), JSON.stringify({ ...file, report, pitches: done }, null, 1) + '\n');
// The app gets the proposals for empty cells. The control batches stay in data/proposals.
const proposals = rank(done.filter(p => ['cell', 'other_tone'].includes(p.arm)).map(p => ({ ...p, casting: casting(p) }))).map(({ batch, run, aimed_twist, ...p }) => p);
const kinds = src.kinds, twists = src.twists;
writeFileSync(join(ROOT, 'public/data/proposals.json'), JSON.stringify({ vocabulary: src.source, pool: src.pool, evidence: src.evidence, kinds, twists, tones: TONES, cells: src.cells, match: read('match.json').cells.filter(c => !c.parent).map(c => `${c.kind}/${c.twist}`), report: { ...report, readers: undefined, voice: undefined }, shows: Object.fromEntries(Object.entries(src.shows).map(([id, { cast, ...x }]) => [id, x])), proposals }, null, 1) + '\n');
console.log(JSON.stringify(report, (k, v) => (k === 'each' || k === 'voice' ? undefined : v), 1));
console.log(`${proposals.length} proposals, ${proposals.filter(p => p.checks.copy?.is_copy).length} copies`);
