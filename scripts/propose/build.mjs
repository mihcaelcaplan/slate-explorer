// node scripts/propose/build.mjs [folder with new reader answers]   (kept in data/proposals/readers.json, and read from there otherwise)
// Puts every check beside its pitch and writes data/proposals/checked.json and public/data/proposals.json.
import { existsSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { OUT, ROOT, TONES } from './plan.mjs';
import { source } from './source.mjs';
import { rank, standing } from '../../src/tabs/propose/rank.js';

if (!existsSync(join(OUT, 'pitches.json'))) { console.error(`No pitches in ${OUT}. The app shows the Apple and HBO set (data/proposals/archive/roster-rewritten.json), which is finished and not rebuilt: its move ids are from an older data/twists.`); process.exit(1); }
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
const casting = (p, where = found) => {
  const near = where.found[p.id].nearest.map(n => ({ id: n.id, title: n.title, kind: kindOf(n.id), shape: cast[n.id]?.shape || null })), known = near.filter(n => n.kind);
  return { film: known.filter(n => /film/.test(n.kind)).length, known: known.length, usual_film: held.share_film, parent: kindOf(p.parent), parent_shape: cast[p.parent]?.shape || null, examples: known,
    evidence: { tag: 'judged', by: 'fixed rules', reason: `The kind of work the first-billed lead had done before the premiere (data/cast/profiles.json). First billing is not always the lead. Shows with close stories agree on film or not ${Math.round(100 * held.film_or_not_with_comedy_held_fixed.same_kind)}% of the time, against ${Math.round(100 * held.film_or_not_with_comedy_held_fixed.by_chance)}% by chance; the finer kinds are no closer than chance. The shape of the cast (how well known it was, before the premiere) agrees ${Math.round(100 * held.shape_of_cast.same_kind)}% of the time, against ${Math.round(100 * held.shape_of_cast.by_chance)}% by chance.` } };
};

// A lead for slate fit, not a finding: who uses casts of little-known players. English-language live action only, because players in a
// Polish or Spanish series look little known to a count that reads English.
const ENSEMBLE = 'little-known ensemble', SINCE = 2019;
const ensembles = Object.fromEntries([['apple', 'apple-tv'], ['hbo', 'hbo']].map(([dir, id]) => {
  const l = readdirSync(join(ROOT, 'data/roster', dir)).filter(f => f.endsWith('.json')).map(f => JSON.parse(readFileSync(join(ROOT, 'data/roster', dir, f), 'utf8')))
    .filter(r => !r.non_english && !r.language && !r.animated && !/animat/i.test(`${r.genres} ${r.list_genre || ''}`)).map(r => cast[r.id]).filter(c => c?.shape && c.year >= SINCE);
  return [id, { of: l.length, n: l.filter(c => c.shape === ENSEMBLE).length }];
}));
report.casting_lead = { ...ensembles, since: SINCE, evidence: { tag: 'judged', by: 'fixed rules', reason: `Counts of data/cast/profiles.json, first seasons from ${SINCE}, English-language live action. How well known a cast was is judged by rule. One difference picked out of many, so a lead to follow, not a finding.` } };
// What the maps lane says about tone from parent to child, once its file says there is enough of it.
const lineageTone = existsSync(join(ROOT, 'data/tone/lineage.json')) ? JSON.parse(readFileSync(join(ROOT, 'data/tone/lineage.json'), 'utf8')) : null;
const enough = !!lineageTone && (lineageTone.enough === true || ['wonder', 'dread'].every(f => lineageTone.feelings?.[f]?.clear_pairs >= 20));
report.tone_change = { enough, wonder: enough ? lineageTone.feelings.wonder : null, dread: enough ? lineageTone.feelings.dread : null,
  evidence: enough ? lineageTone.evidence : { tag: 'judged', by: 'the maps lane', reason: 'Reported from 287 pairs of a show and its stated parent. The numbers are not in data/tone/lineage.json yet, so none are shown here.' } };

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
const failed = c => ({ copy: c.copy.is_copy, close: c.nearest.too_close, parent: !c.readback.parent_hit, twist: !c.readback.twist_hit, tone: !c.tone.hit });
const missed = c => Object.entries(failed(c)).filter(([, v]) => v).map(([k]) => k);
// Rewrites are made in rounds (second/, third/), all held to the same brake. For each proposal the app shows the best of them: one that
// stands, then one whose objection is gone, then the one that misses fewest checks. The report keeps the rounds apart.
const ROUNDS = ['second', 'third'].filter(r => existsSync(join(OUT, r, 'read.json')) && existsSync(join(OUT, r, 'readback.json')));
const tries = {};
for (const r of ROUNDS) report[r] = rewritten(done, r, tries);
if (ROUNDS.length) report.rewrite = choose(done, tries);
// How steady the read-back is, said wherever one is shown.
const steady = ROUNDS.map(r => report[r].first_read_again).filter(Boolean).at(-1) || null;
if (steady) { const say = ` One reading, and not a steady one: of ${steady.read_back_before} changes read back once, ${steady.read_back_before - steady.still} were not when the same untouched texts were read again.`;
  for (const p of done) for (const v of [p, p.second]) if (v?.checks?.readback) v.checks.readback = { ...v.checks.readback, evidence: { ...v.checks.readback.evidence, reason: v.checks.readback.evidence.reason + say } }; }
report.steady = steady;

// The rewrite that answers the reader's objection (rewrite.mjs), checked by other readers. Beside the first version, never over it.
// A second reading of the same texts, if there is one (readback2.json, read2.json, by other models that were told nothing), has to agree
// before a change or a parent counts as lost: with nothing changed, one reading loses about one twist in five.
// The brake: the first version stands if the rewrite is a copy or too close, or if the change or the parent, read back from the first
// version, no longer reads back.
function rewritten(list, folder, tries) {
  const get = f => read(`${folder}/${f}`), rw = get('pitches.json').pitches.filter(p => p.arm !== 'first_again'), { readers, judges } = get('read.json'), near = get('found.json'), rb = get('readback.json'), rb2 = existsSync(join(OUT, folder, 'readback2.json')) ? get('readback2.json') : null, again2 = existsSync(join(OUT, folder, 'read2.json')) ? get('read2.json').readers : null, voice = get('voice.json');
  const by = Object.fromEntries(list.map(p => [p.id, p])), fresh = n => ({ tag: 'judged', by: `a fresh reader (${folder} round, ${n}), a language model shown only the text` });
  const check = (p, id) => { const a = readers[id], n = near.found[id].nearest[0], f = near.found[id].parents, b = rb.read[id], named = !!a.title && plain(a.title) === plain(title(p.parent)), j = judges[id], sure = +a.sure || 0, tone = String(a.tone || '').toLowerCase().replace(/[^a-z]/g, '');
    return { copy: { title: a.title || null, sure, is_copy: !!a.title && sure >= SURE, evidence: { ...fresh(a.by), reason: `Asked which real show this is. ${SURE}% sure or more counts as a copy.` } },
      nearest: { id: n.id, title: n.title, sim: n.score, too_close: n.score > near.real_nearest.p95, is_parent: n.id === p.parent, evidence: by[p.of].checks.nearest.evidence },
      readback: { parent_hit: named || f.some(x => x.id === p.parent), found: f.map(x => x.title), twist: b.twist, move: b.move, twist_hit: b.twist === p.twist, evidence: rb.evidence },
      tone: { read: tone, hit: tones[tone] === p.tone, evidence: { ...fresh(a.by), reason: 'Asked for the tone in one word.' } },
      why_empty: { text: a.why_not, kind: a.kind, evidence: { ...fresh(a.by), reason: 'Asked, supposing nobody has made it, why not. Had not seen the first version or its objection.' } },
      objection: { holds: j.holds, because: j.because, evidence: { tag: 'judged', by: `a judge (${j.by}), a language model shown the pitch and the old objection, not which version it was`, reason: 'Asked whether the objection holds for the pitch as written.' } } }; };
  const all = rw.map(p => ({ ...p, checks: check(p, p.id) })), told = all.filter(p => p.arm === 'answered');
  const braked = {};
  for (const { id, of, batch, arm, run, kind, parent, twist, tone, aimed_twist, ...v } of told) {
    const p = by[of], x = failed(v.checks);
    const y = failed(p.checks), twistLost = x.twist && !y.twist && (!rb2 || rb2.read[id].twist !== twist), parentLost = x.parent && !y.parent && (!again2 || plain(again2[id]?.title) !== plain(title(parent))), why = [x.copy && 'it became a copy', x.close && 'it came too close to an existing show', twistLost && 'its change no longer reads back', parentLost && 'its parent no longer reads back'].filter(Boolean);
    braked[of] = why; // the brake: a rewrite that loses what made the pitch does not replace anything
    (tries[of] ??= []).push({ ...v, round: folder, braked: why, casting: casting({ id, parent }, near) });
  }
  const holds = l => ({ n: l.length, gone: l.filter(j => j.holds === 'no').length, partly: l.filter(j => j.holds === 'partly').length }), part = s => Object.entries(judges).filter(([id]) => id.endsWith(s)).map(([, j]) => j);
  const none = s => { const l = Object.entries(readers).filter(([id]) => id.endsWith(s)); return { n: l.length, no_objection: l.filter(([, r]) => r.kind === 'none').length }; };
  const keys = ['copy', 'close', 'parent', 'twist', 'tone'], moved = l => Object.fromEntries(keys.map(k => [k, { fails_before: l.filter(p => failed(by[p.of].checks)[k]).length, fails_after: l.filter(p => failed(p.checks)[k]).length, newly: l.filter(p => failed(p.checks)[k] && !failed(by[p.of].checks)[k]).length }]));
  const mean = (v, ok) => { const l = Object.entries(v.batches).filter(([b, x]) => ok(b, x)).map(([, x]) => x); return { voice: +(l.reduce((a, x) => a + x.voice, 0) / l.length).toFixed(3), variety: +(l.reduce((a, x) => a + x.variety, 0) / l.length).toFixed(3) }; };

  // What a reader of the tab gets after the brake: the rewrite where it stands, the first version where not.
  function standingNumbers() { const l = told.map(p => (braked[p.of].length ? by[p.of] : p)); return { n: l.length, twist: l.filter(p => p.checks.readback.twist_hit).length, parent: l.filter(p => p.checks.readback.parent_hit).length, tone: l.filter(p => p.checks.tone.hit).length, objection_gone: told.filter(p => !braked[p.of].length && p.checks.objection.holds === 'no').length }; }
  // The untouched first versions through the same read-back once more: how much of a lost change is only the reading.
  function again() { const l = get('pitches.json').pitches.filter(p => p.arm === 'first_again'); if (!l.length) return null; const hit = p => rb.read[p.id].twist === p.twist, was = l.filter(p => by[p.of].checks.readback.twist_hit), not = l.filter(p => !by[p.of].checks.readback.twist_hit);
    return { read_back_before: was.length, still: was.filter(hit).length, now_too: not.filter(hit).length, n: l.length }; }

  return { objection: { rewritten_with_it: holds(part('~a')), rewritten_without_it: holds(part('~p')), left_alone: holds(part('~1')) }, fresh_readers: { rewritten_with_it: none('~a'), rewritten_without_it: none('~p'), left_alone: none('~1') },
    checks: moved(told), checks_without_it: moved(all.filter(p => p.arm === 'polished')), stopped_by_the_brake: { n: Object.values(braked).filter(w => w.length).length, copy_or_close: Object.values(braked).filter(w => w.some(x => /copy|close/.test(x))).length, twist: Object.values(braked).filter(w => w.some(x => /change/.test(x))).length, parent: Object.values(braked).filter(w => w.some(x => /parent/.test(x))).length, ids: Object.keys(braked).filter(id => braked[id].length) },
    standing: standingNumbers(), first_read_again: again(),
    voice: { first: mean(read('voice.json'), (b, x) => ['cell', 'other_tone'].includes(x.arm)), rewritten_with_it: mean(voice, b => b.startsWith('answered')), ...(rw.some(p => p.arm === 'polished') ? { rewritten_without_it: mean(voice, b => b.startsWith('polished')) } : {}) }, pass_everything: told.filter(p => !braked[p.of].length && !missed(p.checks).length && p.checks.objection.holds === 'no').length };
}

function choose(list, tries) {
  const held = v => ['no', 'partly', 'yes'].indexOf(v.checks.objection.holds), could = [];
  for (const p of list) if (tries[p.id]) {
    const [best] = [...tries[p.id]].sort((a, b) => !!a.braked.length - !!b.braked.length || held(a) - held(b) || missed(a.checks).length - missed(b.checks).length || (a.round < b.round ? 1 : -1));
    p.second = best; p.braked = best.braked; p.stands = best.braked.length ? 'first' : 'second'; could.push(p);
  }
  // The shortlist: rewrites that stand and whose objection is gone. Those that pass all five checks come first, then those that miss
  // one, a lost parent before a lost change. Within that, first where a fresh reader sees no objection at all, then by distance from
  // existing shows. One for each parent and two for each change at most, or one good idea fills it.
  const can = could.filter(p => p.stands === 'second' && p.second.checks.objection.holds === 'no' && missed(p.second.checks).length <= 1), usedP = {}, usedT = {}, ten = [];
  const cost = p => { const m = missed(p.second.checks); return m.length ? (m[0] === 'parent' ? 1 : 2) : 0; };
  for (const p of [...can].sort((a, b) => cost(a) - cost(b) || (b.second.checks.why_empty.kind === 'none') - (a.second.checks.why_empty.kind === 'none') || a.second.checks.nearest.sim - b.second.checks.nearest.sim)) {
    if (ten.length === 10 || usedP[p.parent] || (usedT[p.twist] || 0) >= 2) continue;
    usedP[p.parent] = 1; usedT[p.twist] = (usedT[p.twist] || 0) + 1; ten.push(p.id);
  }
  const st = could.map(p => (p.stands === 'second' ? p.second : p));
  return { n: could.length, stands: could.filter(p => p.stands === 'second').length, from: Object.fromEntries(ROUNDS.map(r => [r, could.filter(p => p.stands === 'second' && p.second.round === r).length])),
    objection_gone: could.filter(p => p.stands === 'second' && p.second.checks.objection.holds === 'no').length, twist: st.filter(p => p.checks.readback.twist_hit).length, parent: st.filter(p => p.checks.readback.parent_hit).length, tone: st.filter(p => p.checks.tone.hit).length,
    pass_everything: can.filter(p => !missed(p.second.checks).length).length, shortlist: ten };
}
writeFileSync(join(OUT, 'checked.json'), JSON.stringify({ ...file, report, pitches: done }, null, 1) + '\n');
// The app gets the proposals for empty cells. The control batches stay in data/proposals.
const proposals = rank(done.filter(p => ['cell', 'other_tone'].includes(p.arm)).map(p => ({ ...p, casting: casting(p) }))).map(({ batch, run, aimed_twist, ...p }) => p);
// Earlier sets, so that a kept note still opens its proposal. An id that is in the current set is not repeated.
const now = new Set(proposals.map(p => p.id)), archive = existsSync(join(OUT, 'archive')) ? readdirSync(join(OUT, 'archive')).filter(f => f.endsWith('.json')).map(f => read(`archive/${f}`)) : [];
const archived = archive.flatMap(a => a.proposals.filter(p => !now.has(p.id)).map(p => ({ ...p, set: a.name })));
const kinds = src.kinds, twists = src.twists;
writeFileSync(join(ROOT, 'public/data/proposals.json'), JSON.stringify({ vocabulary: src.source, pool: src.pool, evidence: src.evidence, kinds, twists, tones: TONES, cells: src.cells, match: read('match.json').cells.filter(c => !c.parent).map(c => `${c.kind}/${c.twist}`), report: { casting_lead: report.casting_lead, tone_change: report.tone_change, steady: report.steady, second: report.second, rewrite: report.rewrite }, shows: Object.fromEntries(Object.entries(src.shows).map(([id, { cast, ...x }]) => [id, x])), shortlist: report.rewrite?.shortlist || [], proposals, archived }, null, 1) + '\n');
console.log(JSON.stringify(report, (k, v) => (k === 'each' || k === 'voice' ? undefined : v), 1));
console.log(`${proposals.length} proposals, ${proposals.filter(p => standing(p).checks.copy?.is_copy).length} copies among the versions that stand`);
