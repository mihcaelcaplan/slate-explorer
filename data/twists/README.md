# Parents and twists: files for the proposer lane

**Rough version, from the roster alone (278 usable shows, Apple and HBO).** Ids, clusters and cells will change when the
wider pool lands: read them from the files, do not copy them. What cannot count yet is listed at the bottom.

| File | What is in it |
|---|---|
| `vocabulary.json` | `twists[]`: `id`, `name`, `description` (judged), `holds` and `tests` (calculated), `examples` (clearest first: child, parent, the worded twist), how much of it is one genre or decade |
| `shows.json` | `shows[]`: `parents[]` (best first; `how` is `stated: ...` or `found`), and `twist`: `id`, `clear`, `sentence` ("Like A, but ..."), `move` ("Instead of ..., ..."), `keeps` |
| `grid.json` | `cells[]`: `parent_kind` by `twist`, with `shows`, `expected`, `p` and `state`: `empty`, `crowded`, `thin`, `as expected`, `too few to say` |
| `studios.json` | per studio: share of each twist and each parent kind, against the same years' shows in the pool |
| `statements.json` | every worded comparison, real and random pairs, with who wrote it |
| `asked/` | exactly what each writer was shown; `*-key.json` says which pair was real and which random |
| `tests.json` | the tests of the twist representations |

**For a new pitch:** `npm run -s twist -- pitches.json [--out file]`, with `[{ "id", "text", "genres"?, "parent"?, "move"? }]`. It returns
`parents`, `nearest` and `twist`. A twist can only be read from a worded comparison: without `move` you get `to_write`, the
question to give a fresh language model; put its `move` back in and ask again. When you built the pitch from a parent, pass
its id as `parent`.

## What cannot count yet
- A parent can only be an earlier Apple or HBO show, so most real parents are missing and many "parents" are only the least bad match.
- Four shows have a stated origin in the pool: far too few to say how often the finder is right.
- **A random earlier show gives about as good a twist cluster as the found parent.** Treat the vocabulary as a list of ways two
  shows can differ, not yet as proof that shows descend by these moves.
