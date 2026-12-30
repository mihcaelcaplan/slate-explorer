# Round one: working contract

Read `docs/build-guide.txt` in full first (the PDF beside it is the same guide). This file says how four
parallel lanes build round one without stepping on each other. The guide's "fixed" rules always win.
Everything else here is a starting point: if it is wrong, change it in your lane and say why in your report.

**Source of truth.** The build guide and `docs/sources.md` are snapshots of documents the person steering keeps
elsewhere. Do not edit them. Propose changes in your report; the orchestrator carries them back.

## Lanes

| Lane | Branch | Owns (only this lane writes here) |
|---|---|---|
| data-apple | `lane/data-apple` | `data/**/<id>.json` for the 12 Apple TV shows, `data/relations/apple.json`, `data/claims/apple.json`, `data/people/apple.json` |
| data-hbo | `lane/data-hbo` | the same for the 12 HBO shows, with `hbo` file names |
| app | `lane/app` | `package.json`, `index.html`, `src/core/**`, `src/tabs/index.js`, `src/tabs/{roster,feeling,people}/**`, `scripts/build-data.mjs`, `scripts/check-data.mjs` |
| maps | `lane/maps` | `scripts/embed/**`, `src/tabs/{meaning,time}/**`, `src/lib3d/**` |

The orchestrator owns `CONTRACT.md`, `docs/**`, `data/roles/rules.json`, `data/relations/cross.json`, `log.md` and merges.
Need something in another lane's files? Do not edit them: say what you need in your report, and work around it meanwhile.

Commit small and **push early and often** to your branch: other lanes fetch your branch to build against real
data and real interfaces. Stage explicit paths, never `git add -A`. No pull requests.

## Rules for everyone

- Do not invent facts about shows. A value you cannot source stays empty (`null`) or is tagged `judged` with a reason.
- Every value carries an evidence tag: `fact` (with `source` URL), `said` (person, date, source), `judged`
  (one-line `reason`; for first drafts use a real reason, not just "first draft"), `calculated` (`method`).
- Makers are real people: record work and sourced statements only. No personality, no private life.
- Quotes: at most one short quote (under 15 words) per claim, and only if you saw the wording on the page. Otherwise paraphrase.
- Rough sketches. Do not polish visuals. The app must work on a phone.
- If the network blocks a site you need, do not work around it. Carry on with the rest and list what was blocked.
- End with a short report: what is done, what is not, what you would change in the ontology, what was blocked.

## The 24 shows

Scripted only. A mix of hits, quiet shows and cancellations. Ids are fixed kebab-case. A data lane may swap a show
if Wikipedia shows it does not fit (not scripted, not an original), keeping the mix, and must say so in its report.

**Apple TV:** `severance`, `ted-lasso`, `shrinking`, `slow-horses`, `for-all-mankind`, `star-city`, `pluribus`,
`the-studio`, `silo`, plus three cancelled or quiet shows chosen by the lane. Suggested: `sunny`, `constellation`, and
one from the December 2026 non-renewals in `docs/sources.md`.
Characters and ties for: `slow-horses`, `severance`, `shrinking`.

**HBO** (HBO and HBO Max originals; record the real platform): `succession`, `house-of-the-dragon`,
`a-knight-of-the-seven-kingdoms`, `the-pitt`, `the-white-lotus`, `the-last-of-us`, `industry`, `the-penguin`,
`somebody-somewhere`, `winning-time`, `perry-mason`, `the-idol`.
Characters and ties for: `succession`, `the-pitt`, `house-of-the-dragon`.

## Data files

Plain JSON, two-space indent, editable by hand. One file per show per kind, so lanes never touch the same file.
`evidence` maps a field name to `{ "tag", "source" | "reason" | "method", "date"?, "by"? }`. Every field except `id`
and `show` needs an entry (one entry may cover a whole object, as in the guide's example).

Order of work for data lanes, pushing after each step: **1** shows with layers and scores (this unblocks the maps
lane), **2** seasons, **3** feelings, **4** characters and ties, **5** relations, worlds, people, claims.

### `data/shows/<id>.json`
As in the guide, plus:
```json
{
  "id": "the-pitt", "title": "The Pitt",
  "platform": "HBO Max",
  "slates": [ { "owner": "HBO Max", "kind": "platform" }, { "owner": "Warner Bros. Television", "kind": "studio" } ],
  "studios": ["Warner Bros. Television"],
  "world": null,
  "people": [ { "id": "r-scott-gemmill", "name": "R. Scott Gemmill", "role": "creator", "seasons": "1-2" } ],
  "first_release": "2025-01", "seasons": 2, "episodes": 30, "status": "renewed",
  "status_kind": "running",
  "bets": ["maker", "format"],
  "layers": { "hook": "", "genre": "", "engine": "", "character_question": "", "theme": "" },
  "layer_texts": { "hook": "", "genre": "", "engine": "", "character_question": "", "theme": "" },
  "concept": "one sentence for the tooltip",
  "scores": { "strange": 2, "size": 3, "repeatable": 5 },
  "evidence": { }
}
```
- `status_kind`: `running`, `ended` (by its makers), `cancelled`, `limited`.
- `bets`: any of `maker`, `world`, `format`, `star`, or a new word with a note in your report.
- `scores` are 1 to 5. `size` is the rough budget band: `judged` unless a reported figure exists.
- `layer_texts` is what gets embedded: one or two sentences per layer in the same plain template for every show,
  **without titles, character or actor names, studios or awards**. `layers` is the short label people read.
- `world`: id of a file in `data/worlds/` when the show shares a franchise or setting, else `null`.

### `data/seasons/<id>.json`
`{ "show": id, "seasons": [ { "n": 1, "start": "2022-02-18", "end": "2022-04-08", "episodes": 9, "size": 3, "evidence": {} } ] }`
Announced seasons without dates: `start: null` and a `status` note. Dates are facts, with the link.

### `data/feelings/<id>.json`
```json
{ "show": id, "periods": [ {
  "seasons": "all",
  "elements": { "warmth": { "score": 0, "reason": "" }, "amusement": {}, "wonder": {}, "hope": {}, "longing": {},
                "grief": {}, "shame": {}, "anger": {}, "dread": {}, "tension": {} },
  "lead": "dread", "counter": "amusement",
  "movement": "", "what_stays": "", "tone": "", "characters_feel": ""
} ], "evidence": {} }
```
Scores 0 to 3 for what the show wants the viewer to feel. Split into periods (`"1"`, `"2-3"`) only where the mix
changes. All `judged`, unless a maker said it (then `said`, with the claim id).

### `data/characters/<id>.json` and `data/ties/<id>.json`
Four to six characters: `{ id, name, who, wants, lacks, contradiction, job_in_engine, change, summary, spoiler: { field: season }, evidence }`.
`summary` is two sentences for the tooltip. `spoiler` gives the season each line gives away (0 for none).
Ties follow the guide's example, plus `from_elements` / `to_elements` (`{ element: 0-3 }`, same ten elements),
`shape` (the tie with names stripped, e.g. "damaged mentor, stubborn student"), `shift: { season, how }`, `spoiler_season`.

### `data/worlds/<id>.json`, `data/people/<lane>.json`, `data/relations/<lane>.json`, `data/claims/<lane>.json`
- World: `{ id, name, shows: [ids], evidence }`.
- Person (maker): `{ id, name, shows: [ { show, role, seasons } ], repeat_collaborators: [ids], claims: [claim ids], evidence }`.
- Relation: `{ type, from, to, layer?, note, tag, source | reason }`. Types: `resembles` (must name a `layer`),
  `substitutes`, `complements`, `hands_over_to`, `extends`, `shares_maker_with`. Only within your own slate;
  cross-slate relations go to the orchestrator. Any "passes viewers on" link is `judged`.
- Claim: `{ id, speaker, role, org, date, outlet, source_url, paraphrase, quote?, about: [show ids or "slate:apple-tv" / "slate:hbo"], tag: "said" }`.

### Roles (`data/roles/rules.json`)
Roles are **calculated** by `scripts/build-data.mjs` per show, per slate, per year from the rules file, never typed by
hand. The output keeps every rule that matched and the inputs used, so the tooltip can show the rule.

## App interface

Vite, plain JavaScript modules, no framework. Three.js for 3D, SVG or canvas for flat. `npm run data` builds
`public/data/bundle.json` (validated; fails loudly on a missing evidence tag). `npm run embed` builds
`public/data/layouts.json`. `npm run dev` starts the app. Generated files are committed so the app opens instantly.

```js
// src/tabs/<id>/index.js
export const meta = { id, title, question, guess, status: 'sketch', verdict: null, covers: ['show'] };
export function mount(el, ctx) { /* draw */ return () => { /* clean up */ }; }
```
`ctx = { data, layouts, store, tooltip, notes }`

- `data`: the bundle: `{ shows, seasons, feelings, characters, ties, worlds, people, relations, claims, roles, meta }`,
  each keyed by id (lists for relations and claims).
- `layouts`: `{ model, seeds, spaces: { whole|hook|genre|engine|character_question|theme|feeling: {
  umap3: { id: [x,y,z] }, umap2: { id: [x,y] }, pca3, pca2,
  neighbours: { id: [ { id, sim, shared_layer } ] },   // from the original vectors, not screen positions
  stability: { id: 0..1 }, groups: [ { ids, kept_in_seeds } ] } } }`
- `store`: `get()`, `set(patch)`, `subscribe(fn)`. State: `{ tab, sel: [up to two pinned ids], hover, year, layer,
  flat, spoilers, filters }`. The store mirrors itself to the page address, so a finding can be reopened.
  **One selection:** tabs read and write `sel`, never keep their own.
- `tooltip`: `show(kind, id, anchor)`, `hide()`, `pin(kind, id)`. One shared five-line tooltip (guide: "The tooltip"),
  each line with its evidence tag; two pins compare. Kinds: `show`, `character`, `maker`.
- `notes`: `save(sentence)` stores the current address with one sentence (localStorage, with export to a file).
- The shell shows `meta.question` at the top of each tab. Every 3D view has a flat twin under `store.flat`.

The maps lane builds against this interface with a local stub until `lane/app` has pushed the real one; the app lane
pushes `src/core` first for that reason.

## Added after round one: unsupervised patterns

- `data/corpus/<source>/`: text we did not write, many passages per show (first source: Wikipedia episode
  summaries, with page revision, fetch date and licence). See `scripts/corpus/README.md`. `npm run corpus`.
- `data/clusters/` and `public/data/clusters.json`: groups found across all passages without titles, platforms or
  our labels, with the tests each group passed. See `scripts/clusters/README.md`. `npm run clusters`.
- Tab `patterns` reads them. Group names are `judged`; shares and tests are `calculated`.
- The hand-scored feelings in `data/feelings/` stay as the comparison.
