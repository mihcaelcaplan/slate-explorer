# Parents and twists: files for the proposer lane

**Second version, still from the roster alone (278 usable shows, Apple and HBO).** The method is settled; ids, counts and
cells will change when the wider pool lands. Read them from the files, do not copy them.

| File | What is in it |
|---|---|
| `vocabulary.json` | `twists[]`: `id`, `name`, `description`, `axis` (moves come in opposed pairs), `kind` (`story` or `format`), `holds`, `tests`, `examples` (both sorters agreed first). `plain_facts`: can genre, year and format predict the move? |
| `shows.json` | `shows[]`: `parents[]` (best first; `how` is `stated: ...` or `found`), `plain_changes` (format, language, decade, genre: kept apart from the twist), `twist`: `id`, `clear` (both readers agree), `sentence` ("Like A, but ..."), `move`, `keeps`. `id` is `unlisted` when no move fits |
| `grid.json` | `cells[]`: `parent_kind` by `twist`, with `shows`, `expected`, `p`, `state`. **Use only `empty`**, not `empty, perhaps impossible`: a comedy with no investigator cannot have its investigator accused |
| `tone.json` | is there a tone half to a twist? Tests, below |
| `studios.json` | per studio: share of each twist and parent kind, against the same years in the pool |
| `reliable.json` | do two sorters, and two writers, see the same twist? |
| `tests.json` | clustering of every twist representation, against random parents and dealt-out numbers |
| `statements.json`, `statements-second-writer.json`, `books.json`, `codes.json`, `asked/` | the raw judged material: what was written, by whom, from exactly which prompt |

**For a new pitch:** `npm run -s twist -- pitches.json [--out file]`, with
`[{ "id", "text", "genres"?, "parent"?, "move"?, "twist_id"? }]`. You get `parents`, `nearest` and `twist`.
A twist can only be read by comparing in words, so it takes a language model twice: without `move` you get `to_write` (ask a fresh
model, keep its `move`); with `move` you get `to_sort` (ask a fresh model, keep the id as `twist_id`) and a quick guess that is right
only about 3 times in 10. When you built the pitch from a parent, pass its id as `parent`.

## What the roster says so far
- Subtracting the parent's vector does not work: the differences cluster worse than against a random show.
- In words it works better. Two sorters agree on the move 81% of the time (9% by chance). Two writers who never saw each other
  agree on it 69% of the time for the found parent and 55% for a random earlier show (15% and 8% by chance).
- Against the found parent, moves come in another mix than against a random show, and fewer of them are changes of sheer scale.
- About three in ten real twists are on no list. The list will be redrawn from the wide pool.

- **Tone does not form twists of its own.** Only `wonder` and `dread` can be read (maps lane), and a clear change in either shows in
  about 5 of 248 pairs. The changes are one smooth cloud, not groups, and no story move brings one with it. `tone_change` in
  `shows.json` is there to describe a pair; do not build on it. "A comedy now" comes from the listed genre: a plain fact.

## What cannot count yet
- A parent can only be an earlier Apple or HBO show, so most real parents are missing.
- Four shows have a stated origin in the pool: too few to say how often the parent finder is right.
- Both empty cells of note are `perhaps impossible`. No studio differs from the other in its twists beyond chance.
- Every writer, list-maker and sorter is a language model of one family. Agreement between them is not agreement with people.
