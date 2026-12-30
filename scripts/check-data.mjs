// Reads data/** and checks shapes and evidence. Errors name the file and the field.
//   npm run check        exit code 1 if anything is wrong
import { readFileSync, readdirSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { TAGS, ELEMENTS, LAYERS, evidenceFor } from '../src/core/evidence.js';

export const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
// SLATE_DATA points the scripts at another data folder, for trying things out without touching data/.
const DATA = process.env.SLATE_DATA || join(ROOT, 'data');
const PER_SHOW = ['shows', 'seasons', 'feelings', 'characters', 'ties'];
const PER_LANE = ['people', 'relations', 'claims'];
const STATUS = ['running', 'ended', 'cancelled', 'limited'];
const RELATIONS = ['resembles', 'substitutes', 'complements', 'hands_over_to', 'extends', 'shares_maker_with'];
const CHARACTER = ['name', 'who', 'wants', 'lacks', 'contradiction', 'job_in_engine', 'change', 'summary'];

const isObj = v => v !== null && typeof v === 'object' && !Array.isArray(v);
const empty = v => v == null || v === '' || (Array.isArray(v) && !v.length);
const day = v => typeof v === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(v) && !Number.isNaN(Date.parse(v)) && new Date(v).toISOString().startsWith(v);
const month = v => typeof v === 'string' && /^\d{4}(-\d{2}(-\d{2})?)?$/.test(v);
const int = (v, a, b) => Number.isInteger(v) && v >= a && v <= b;
const url = v => /^https?:\/\/\S+$/.test(v || '');

export function readData() {
  const errors = [], warnings = [], files = {};
  for (const kind of [...PER_SHOW, 'worlds', ...PER_LANE]) {
    files[kind] = {};
    const dir = join(DATA, kind);
    if (!existsSync(dir)) continue;
    for (const f of readdirSync(dir).filter(f => f.endsWith('.json')).sort()) {
      try { files[kind][f.slice(0, -5)] = JSON.parse(readFileSync(join(dir, f), 'utf8')); }
      catch (e) { errors.push({ file: `data/${kind}/${f}`, field: '(whole file)', msg: `not valid JSON: ${e.message}` }); }
    }
  }
  const rules = JSON.parse(readFileSync(join(ROOT, 'data/roles/rules.json'), 'utf8'));
  return { files, rules, errors, warnings };
}

// Characters, ties, people, relations and claims may be a bare list or { <kind>: [...] }.
export const listOf = (file, kind) => (Array.isArray(file) ? file : Array.isArray(file?.[kind]) ? file[kind] : null);

export function validate({ files, errors, warnings }) {
  let file = '';
  const err = (field, msg) => errors.push({ file, field, msg });
  const warn = (field, msg) => warnings.push({ file, field, msg });
  const ids = new Set(Object.keys(files.shows));
  const need = (ok, field, msg) => { if (!ok) err(field, msg); return ok; };

  function checkEv(ev, field, claims) {
    if (!isObj(ev)) return err(field, 'evidence is not an object');
    if (!TAGS.includes(ev.tag)) return err(field, `evidence tag is ${JSON.stringify(ev.tag)}, expected one of ${TAGS.join(', ')}`);
    if (ev.tag === 'fact' && !url(ev.source)) err(field, 'fact without a source URL');
    if (ev.tag === 'judged' && empty(ev.reason)) err(field, 'judged without a reason');
    if (ev.tag === 'judged' && /^first draft\W*(needs review\W*)?$/i.test(ev.reason || '')) warn(field, 'the reason only says “first draft”');
    if (ev.tag === 'calculated' && empty(ev.method)) err(field, 'calculated without a method');
    if (ev.tag === 'said' && !(ev.claim && claimIds.has(ev.claim)) && !(ev.by && ev.date && url(ev.source)))
      err(field, 'said needs a known claim id, or by, date and a source URL');
  }
  const checkAllEv = (rec, at) => { for (const [k, v] of Object.entries(rec?.evidence || {})) checkEv(v, `${at}evidence.${k}`); };
  // Every filled field needs an entry on the record, or on one of the records around it.
  const covered = (field, at, ...recs) => { if (!recs.some(r => evidenceFor(r, field))) err(at + field, 'no evidence tag'); };

  const claimIds = new Set(Object.values(files.claims).flatMap(f => (listOf(f, 'claims') || []).map(c => c.id)));
  const worldIds = new Set(Object.keys(files.worlds));
  const personIds = new Set([
    ...Object.values(files.people).flatMap(f => (listOf(f, 'people') || []).map(p => p.id)),
    ...Object.values(files.shows).flatMap(x => (Array.isArray(x.people) ? x.people : []).map(p => p.id))]);

  for (const [name, x] of Object.entries(files.shows)) {
    file = `data/shows/${name}.json`;
    need(x.id === name, 'id', `is ${JSON.stringify(x.id)}, expected the file name`);
    for (const f of ['title', 'platform', 'first_release', 'status', 'status_kind', 'concept']) need(!empty(x[f]), f, 'missing');
    need(x.first_release == null || month(x.first_release), 'first_release', 'expected YYYY-MM');
    need(x.status_kind == null || STATUS.includes(x.status_kind), 'status_kind', `is ${JSON.stringify(x.status_kind)}, expected ${STATUS.join(', ')}`);
    for (const f of ['studios', 'people', 'bets', 'slates']) need(Array.isArray(x[f]), f, 'expected a list');
    for (const f of ['seasons', 'episodes']) need(x[f] == null || int(x[f], 0, 999), f, 'expected a whole number');
    for (const [i, sl] of (Array.isArray(x.slates) ? x.slates : []).entries())
      need(sl?.owner && ['platform', 'studio'].includes(sl.kind), `slates.${i}`, 'needs an owner, and kind platform or studio');
    if (Array.isArray(x.slates)) need(x.slates.some(sl => sl?.kind === 'platform' && sl.owner === x.platform), 'slates', 'no platform slate matching “platform”');
    for (const [i, p] of (Array.isArray(x.people) ? x.people : []).entries()) need(p?.id && p.name && p.role, `people.${i}`, 'needs id, name and role');
    need(x.world == null || worldIds.has(x.world), 'world', `no file data/worlds/${x.world}.json`);
    for (const l of LAYERS) {
      need(!empty(x.layers?.[l]), `layers.${l}`, 'missing');
      const text = x.layer_texts?.[l];
      if (!need(!empty(text), `layer_texts.${l}`, 'missing')) continue;
      const leaks = [x.title, x.platform, ...(x.studios || []), ...(x.people || []).map(p => p?.name)]
        .filter(n => n && new RegExp(`(^|\\W)${n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(\\W|$)`).test(text));
      if (leaks.length) err(`layer_texts.${l}`, `names ${leaks.join(', ')}; the embedded text must not`);
    }
    for (const k of ['strange', 'size', 'repeatable']) need(x.scores?.[k] == null || int(x.scores[k], 1, 5), `scores.${k}`, 'expected 1 to 5, or null');
    checkAllEv(x, '');
    for (const [k, v] of Object.entries(x)) {
      if (['id', 'evidence'].includes(k) || empty(v)) continue;
      if (isObj(v)) { for (const sub in v) if (!empty(v[sub])) covered(`${k}.${sub}`, '', x); } else covered(k, '', x);
    }
  }

  const perShow = (kind, fn) => {
    for (const [name, x] of Object.entries(files[kind])) {
      file = `data/${kind}/${name}.json`;
      need(ids.has(name), '(file name)', 'no show with this id');
      if (!Array.isArray(x)) need(x.show === name, 'show', `is ${JSON.stringify(x.show)}, expected the file name`);
      checkAllEv(x, '');
      fn(x, name);
    }
  };

  perShow('seasons', x => {
    if (!need(Array.isArray(x.seasons), 'seasons', 'expected a list')) return;
    let prev = null;
    x.seasons.forEach((sn, i) => {
      const at = `seasons.${i}.`;
      need(int(sn.n, 0, 99), `${at}n`, 'expected a season number');
      for (const f of ['start', 'end']) need(sn[f] == null || day(sn[f]), at + f, `is ${JSON.stringify(sn[f])}, expected a real YYYY-MM-DD or null`);
      if (sn.start && sn.end) need(sn.end >= sn.start, `${at}end`, 'before the start');
      if (sn.start && prev) need(sn.start > prev, `${at}start`, 'not after the previous season');
      if (sn.start) prev = sn.start;
      if (!sn.start && empty(sn.status)) err(`${at}status`, 'a season without a start date needs a status note');
      need(sn.size == null || int(sn.size, 1, 5), `${at}size`, 'expected 1 to 5');
      checkAllEv(sn, at);
      for (const [k, v] of Object.entries(sn)) if (!['n', 'evidence'].includes(k) && !empty(v)) {
        if (!evidenceFor(sn, k) && !evidenceFor(x, k) && !evidenceFor(x, 'seasons')) err(at + k, 'no evidence tag');
      }
    });
  });

  const today = new Date().toISOString().slice(0, 10);
  for (const [name, x] of Object.entries(files.seasons)) {
    file = `data/seasons/${name}.json`;
    const out = (Array.isArray(x.seasons) ? x.seasons : []).filter(s => s.start && s.start <= today), show = files.shows[name];
    if (show?.seasons != null && show.seasons !== out.length) warn('seasons', `${out.length} have started, but data/shows says ${show.seasons}`);
    if (show?.first_release && out[0] && !out[0].start.startsWith(show.first_release)) warn('seasons.0.start', `${out[0].start}, but first_release says ${show.first_release}`);
  }

  perShow('feelings', x => {
    if (!need(Array.isArray(x.periods) && x.periods.length, 'periods', 'expected a list')) return;
    x.periods.forEach((p, i) => {
      const at = `periods.${i}.`;
      need(/^(all|\d+(-\d+)?)$/.test(p.seasons ?? ''), `${at}seasons`, 'expected "all", "1" or "2-3"');
      for (const e of ELEMENTS) {
        const v = p.elements?.[e];
        if (!need(isObj(v), `${at}elements.${e}`, 'missing')) continue;
        need(int(v.score, 0, 3), `${at}elements.${e}.score`, 'expected 0 to 3');
        need(!empty(v.reason), `${at}elements.${e}.reason`, 'missing');
      }
      for (const e of Object.keys(p.elements || {})) need(ELEMENTS.includes(e), `${at}elements.${e}`, 'not one of the ten');
      for (const f of ['lead', 'counter']) {
        if (need(ELEMENTS.includes(p[f]), at + f, `is ${JSON.stringify(p[f])}, expected one of the ten`) && p.elements?.[p[f]]?.score === 0) warn(at + f, `${p[f]} is the ${f} feeling but scores 0`);
      }
      need(p.lead !== p.counter, `${at}counter`, 'same as the lead');
      const top = Math.max(...ELEMENTS.map(e => p.elements?.[e]?.score || 0));
      if ((p.elements?.[p.lead]?.score ?? 0) < top) warn(`${at}lead`, `${p.lead} scores below another element`);
      checkAllEv(p, at);
      for (const [k, v] of Object.entries(p)) if (!['seasons', 'evidence'].includes(k) && !empty(v)) {
        if (!evidenceFor(p, k) && !evidenceFor(x, k) && !evidenceFor(x, 'periods')) err(at + k, 'no evidence tag');
      }
    });
  });

  perShow('characters', (x) => {
    const l = listOf(x, 'characters');
    if (!need(l, 'characters', 'expected a list')) return;
    need(l.length >= 4 && l.length <= 6, 'characters', `${l.length} characters, expected four to six`);
    l.forEach((c, i) => {
      const at = `characters.${c.id || i}.`;
      need(c.id, `${at}id`, 'missing');
      for (const f of CHARACTER) { if (need(!empty(c[f]), at + f, 'missing')) covered(f, at, c, x, { evidence: { [f]: x.evidence?.characters } }); }
      checkAllEv(c, at);
      for (const [f, n] of Object.entries(c.spoiler || {})) need(int(n, 0, 99), `${at}spoiler.${f}`, 'expected a season number, 0 for none');
      for (const f of CHARACTER.slice(1)) if (c.spoiler?.[f] == null) err(`${at}spoiler.${f}`, 'missing, so the app cannot hide it');
    });
  });

  perShow('ties', (x, name) => {
    const l = listOf(x, 'ties');
    if (!need(l, 'ties', 'expected a list')) return;
    const cast = new Set((listOf(files.characters[name], 'characters') || []).map(c => c.id));
    l.forEach((t, i) => {
      const at = `ties.${i} (${t.from} to ${t.to}).`;
      for (const f of ['from', 'to']) need(cast.has(t[f]), at + f, `no character ${JSON.stringify(t[f])}`);
      need(t.from !== t.to, `${at}to`, 'a tie needs two characters');
      need(t.show == null || t.show === name, `${at}show`, 'not this show');
      for (const f of ['bond', 'from_feels', 'to_feels', 'power', 'open_question', 'shape']) need(!empty(t[f]), at + f, 'missing');
      for (const f of ['from_elements', 'to_elements']) {
        need(isObj(t[f]), at + f, 'missing');
        for (const [e, n] of Object.entries(t[f] || {})) need(ELEMENTS.includes(e) && int(n, 0, 3), `${at}${f}.${e}`, 'expected one of the ten, 0 to 3');
      }
      need(int(t.spoiler_season, 0, 99), `${at}spoiler_season`, 'missing, so the app cannot hide it');
      if (t.shift) need(int(t.shift.season, 0, 99) && t.shift.how, `${at}shift`, 'needs a season and how');
      if (t.tag) checkEv(t, at + 'tag'); else { checkAllEv(t, at); for (const f of ['bond', 'from_feels', 'to_feels', 'power']) covered(f, at, t, x, { evidence: { [f]: x.evidence?.ties } }); }
    });
  });

  for (const [name, w] of Object.entries(files.worlds)) {
    file = `data/worlds/${name}.json`;
    need(w.id === name, 'id', 'expected the file name');
    need(!empty(w.name), 'name', 'missing');
    if (need(Array.isArray(w.shows), 'shows', 'expected a list')) for (const id of w.shows) {
      if (!ids.has(id)) warn('shows', `${id} is not in this dataset`);
      else need(files.shows[id].world === name, 'shows', `${id} does not point back to this world`);
    }
    checkAllEv(w, '');
    for (const [k, v] of Object.entries(w)) if (!['id', 'evidence'].includes(k) && !empty(v)) covered(k, '', w);
  }

  const seen = {};
  const perLane = (kind, fn) => {
    for (const [name, x] of Object.entries(files[kind])) {
      file = `data/${kind}/${name}.json`;
      const l = listOf(x, kind);
      if (need(l, '(whole file)', 'expected a list')) l.forEach((r, i) => fn(r, `${r.id || i}.`));
    }
  };
  perLane('people', (p, at) => {
    need(p.id && p.name, at + 'id', 'needs an id and a name');
    if (need(Array.isArray(p.shows), at + 'shows', 'expected a list')) p.shows.forEach((x, i) => {
      need(ids.has(x.show), `${at}shows.${i}`, `no show ${JSON.stringify(x.show)}`); need(x.role, `${at}shows.${i}.role`, 'missing');
    });
    for (const r of p.repeat_collaborators || []) need(personIds.has(r), at + 'repeat_collaborators', `no person ${JSON.stringify(r)}`);
    for (const c of p.claims || []) need(claimIds.has(c), at + 'claims', `no claim ${JSON.stringify(c)}`);
    checkAllEv(p, at);
    for (const [k, v] of Object.entries(p)) if (!['id', 'evidence', 'claims'].includes(k) && !empty(v)) covered(k, at, p);
  });
  perLane('relations', (r, at) => {
    need(RELATIONS.includes(r.type), at + 'type', `is ${JSON.stringify(r.type)}`);
    for (const f of ['from', 'to']) need(ids.has(r[f]), at + f, `no show ${JSON.stringify(r[f])}`);
    if (r.type === 'resembles') need(LAYERS.includes(r.layer), at + 'layer', 'resembles must name one layer');
    checkEv(r, at + 'tag');
  });
  perLane('claims', (c, at) => {
    for (const f of ['id', 'speaker', 'paraphrase', 'outlet']) need(!empty(c[f]), at + f, 'missing');
    if (c.id) { need(!seen[c.id], at + 'id', 'used twice'); seen[c.id] = true; }
    need(c.date == null || month(c.date), at + 'date', 'expected YYYY, YYYY-MM or YYYY-MM-DD');
    if (c.date == null) warn(at + 'date', 'undated claim');
    need(url(c.source_url), at + 'source_url', 'missing');
    need(c.tag === 'said', at + 'tag', 'expected said');
    if (c.quote) need(c.quote.trim().split(/\s+/).length < 15, at + 'quote', 'fifteen words or more');
    for (const a of c.about || []) need(ids.has(a) || /^slate:[a-z-]+$/.test(a), at + 'about', `unknown ${JSON.stringify(a)}`);
  });
  for (const id of ids) for (const kind of ['seasons', 'feelings']) if (!files[kind][id]) { file = `data/${kind}/${id}.json`; warn('(whole file)', 'missing'); }
  return { errors, warnings };
}

// data/corpus/<source>/<show>.json: text we did not write. Kept out of the bundle; checked here all the same.
export function checkCorpus({ files, errors }) {
  const dir = join(DATA, 'corpus');
  let n = 0;
  for (const source of existsSync(dir) ? readdirSync(dir) : []) for (const f of readdirSync(join(dir, source)).filter(f => f.endsWith('.json'))) {
    const file = `data/corpus/${source}/${f}`, need = (ok, field, msg) => { if (!ok) errors.push({ file, field, msg }); };
    let x;
    try { x = JSON.parse(readFileSync(join(dir, source, f), 'utf8')); } catch (e) { need(false, '(whole file)', `not valid JSON: ${e.message}`); continue; }
    need(files.shows[x.show] && `${x.show}.json` === f, 'show', 'no show with this id, or not the file name');
    need(x.source === source, 'source', 'expected the folder name');
    need(!empty(x.licence), 'licence', 'missing');
    if (!Array.isArray(x.passages) || !Array.isArray(x.pages)) { need(false, 'passages', 'expected lists of pages and passages'); continue; }
    x.pages.forEach((p, i) => need(url(p.url) && p.revid && day(p.fetched), `pages.${i}`, 'needs url, revid and fetched'));
    if (x.passages.length) need(x.evidence?.passages?.tag === 'fact' && url(x.evidence.passages.source), 'evidence.passages', 'expected a fact with a source URL');
    const seen = new Set(), count = {};
    for (const p of x.passages) {
      need(p.id && !seen.has(p.id), p.id || 'passages', 'id missing or used twice'); seen.add(p.id);
      need(!empty(p.text) && x.pages[p.page], p.id, 'needs text and a page');
      count[p.season] = (count[p.season] || 0) + 1; n++;
    }
    for (const [k, c] of Object.entries(x.coverage || {})) need((count[k] || 0) === c.passages, `coverage.${k}`, `says ${c.passages} passages, found ${count[k] || 0}`);
  }
  return n;
}

export function report({ files, errors, warnings }) {
  const p = (l, w) => l.forEach(e => console.log(`${w}  ${e.file}  ${e.field}: ${e.msg}`));
  p(warnings, 'warning'); p(errors, 'ERROR  ');
  console.log(`${Object.entries(files).map(([k, v]) => `${Object.keys(v).length} ${k}`).join(', ')}. ${errors.length} errors, ${warnings.length} warnings.`);
}

if (import.meta.url === pathToFileURL(process.argv[1] || '').href) {
  const d = readData();
  validate(d);
  const passages = checkCorpus(d);
  report(d);
  console.log(`${passages} corpus passages.`);
  process.exit(d.errors.length ? 1 : 0);
}
