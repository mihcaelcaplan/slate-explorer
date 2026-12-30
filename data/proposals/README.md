# Proposals: fiction

New shows invented by a language model from **one actual show, one change and one tone**. None is real or planned. They are
never mixed into `data/shows`, `data/roster` or `data/pool`, and no real person is attached to any of them.

| File | What is in it |
|---|---|
| `pitches.json` | every pitch: `parent` (show id), `kind`, `twist`, `tone`, `lineage`, `text`, `layers`, and its `arm` |
| `checked.json` | the same with `checks`, and `report`: the numbers below |
| `match.json` | for each empty cell, the parent a blind reader chose, or that none has what the change starts from |
| `plants.json` | twenty real premises with every name changed. They test the readers. **Not proposals** |
| `readback.json`, `found.json`, `tone.json`, `voice.json` | what each check returned |
| `readers.json` | the readers' raw answers |
| `casting-test.json` | do close stories cast the same kind of lead? |
| `prompts/` | exactly what every writer and reader was shown |
| `pilot/` | a first round on the twist lane's rough vocabulary, since replaced |
| `public/data/proposals.json` | for the Propose tab: the 80 empty-cell pitches with their checks, the grid and the shows |

`arm`: `cell` (parent and twist of an empty cell), `other_tone` (same cells, opposite tone), and the controls `no_twist`,
`wrong_twist` (a twist dealt from another cell) and `nothing` (no parent, twist or tone).

## The checks, and what each rests on
- **Copy.** A fresh reader, told nothing, says which real show it is and how sure. 60% or more is a copy.
- **Distance.** Closest of the pool's shows by three language models; too close is closer than 95% of real shows are to theirs.
- **Parent.** The reader names it, or the twist lane's finder has it in its first three.
- **Twist.** One model words the change from parent to pitch, another sorts it into the vocabulary. Neither knows what was asked.
- **Tone.** The same reader, in one word. Read from text alone, tone mostly cannot be told (`data/tone`).
- **Why nobody has made it.** The reader's opinion, kept beside the pitch. Not a score.

**Casting** is a description, not a check: the kind of work the first-billed lead of the five nearest real shows had done before,
from `data/cast/profiles.json`. Kinds only. The files with names are never read here, and nobody is attached to a proposal.
Close stories share film-or-series a little more than chance (59% against 53%, comedy held fixed, p = 0.004); the finer kinds do not
(24% against 22%, p = 0.11).

No combined score: the tab counts checks passed. Writers and readers are one family of model. They agree more easily with
each other than with people, and a reader cannot recognise a show it has never heard of.

## What came out (30 December 2026; vocabulary from 278 Apple and HBO shows)
| | nothing | parent, no twist | parent, wrong twist | parent and twist | real shows |
|---|---|---|---|---|---|
| Voice: closeness to the unprompted batch, less closeness to real shows | 0.085 | 0.066 | 0.056 | 0.053 | -0.03 |
| Variety within 16 | 0.64 | 0.63 | 0.64 | 0.64 | 0.65 |
| Place on the Apple side | 0.80 | 0.70 | 0.69 | 0.70 | 0.50 |
| Wanted twist read back | | 1 of 32 | 13 of 32 (the one given) | 36 of 64 | |

- **The one voice is loosened, not broken.** About a quarter of the distance to real shows is closed, most of it by the parent.
  Two runs of one prompt differ by about 0.015, so parent alone against parent and twist is within noise.
- **Copies.** Readers named all 20 disguised shows both times (40 of 40), with no false alarm. 2 of 80 proposals are copies
  (from *Run* and *Silo*); 5 more sit too close to their parent. 73 are left. 27 pass every check.
- **Twists that come through** change what happens (something impossible, danger, separate stories, who is guilty). Those that
  change emphasis (coping, a private matter, another moment) mostly do not.
- **Empty for a reason.** For 23 of 117 empty cells no parent has what the change starts from. Readers saw an obstacle in 78 of
  80 proposals: no engine beyond one season (25), already tried (17), cost (16), nobody to root for (9), unclear (6), taboo (5).
  They saw none in 12 of 32 unprompted pitches: a twist makes a pitch more distinct and easier to object to.

## Run it again (when `data/twists` changes)
`node scripts/propose/match.mjs` → answers → `match.mjs <folder>` · `prompt.mjs 2` → fresh writers → `collect.mjs <folder>` ·
`readback.py parents`, `write`, `sort`, `keep` (Python from `scripts/embed/.venv`) · `reader.mjs <folder>` → fresh readers ·
`npm run -s tone` into `tone.json` · `voice.py` · `casting.py` · `npm run propose -- <folder of reader answers>`. Each script's first lines say what it needs.
