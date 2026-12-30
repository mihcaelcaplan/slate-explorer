# Proposals: where this stands (30 December 2026)

**Finished, not running.** The person steering found the proposals themselves of little use, so generation stopped. The Propose tab stays as it is.

- The Apple and HBO set (80 pitches, rewritten twice) is what the app shows. Its working files are in `roster/`, and
  `archive/roster-rewritten.json` has the set with both versions. It uses the move ids of an older `data/twists`, so `npm run propose` does not rebuild it.
- `for-map.json`: the 80 pitches in a stable shape for the Meaning map.
- `wide/`: a probe for the wide pool that was designed but **never written**: the lines of each arm (`lines.json`) and the sheets for choosing parents.
  No pitch exists and there are no numbers. `scripts/propose/wide.mjs` and `prompt.mjs` hold the design: lead cells, new to a slate, proven
  recipe, and two controls. One fact from the design is worth keeping: Apple has only 72 usable pairs of parent kind and move and HBO 98, so a
  pair missing there was expected about once anyway. "New to them" can be said; "a surprising gap" cannot.

What follows describes the Apple and HBO set. Paths in it are now under `roster/`.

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
The shape of the cast (how well known it was) is on the card too, judged; close stories share it 29% of the time against 27% by chance
(p = 0.08). Slate fit shows one lead, not a finding: casts of little-known players at HBO and Apple since 2019, English-language live action
only. Most of HBO's others are Polish, Spanish or Portuguese series, whose players look little known to a count that reads English.

**Opposite tone** is marked as a rare move in real descent. The figures appear by themselves once `data/tone/lineage.json` has enough pairs.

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

## Second round: one rewrite that answers the objection (30 December 2026)
`second/` has the same shape as this folder. `rewrite.mjs write`, `collect`, `read`, `keep` make and judge it; `readback.py` and `voice.py`
run on it with `PROPOSALS_DIR=data/proposals/second`; `npm run propose` puts both versions into the app file. It works unchanged on a
new set. `archive/` keeps earlier sets, and a kept note still opens a proposal from them. A set from the wide pool gets ids that start with `w-`.

A rewrite replaces the first version only if it is no copy and not too close to an existing show. Its readers had not seen the first
version or the objection. A separate judge was shown each version with the old objection, not told which version it was.

| | told the objection | rewritten, not told | left alone, read again |
|---|---|---|---|
| Objection gone / partly / holds | 56 / 22 / 0 of 78 | 1 / 12 / 27 of 40 | 0 / 11 / 67 of 78 |
| A fresh reader sees no objection at all | 15 of 78 | 2 of 40 | 1 of 78 |

| Fails, of the 78 told | before | after | newly |
|---|---|---|---|
| Copy | 2 | 0 | 0 |
| Too close | 5 | 3 | 1 |
| Tone | 7 | 2 | 0 |
| Parent not read back | 24 | 46 | 25 |
| Twist not read back | 33 | 52 | 23 |

- **The objection does the work**, not the rewriting and not the change of reader.
- **The price is the lineage.** The wanted change reads back in 26 of 78, down from 45, and the voice moves back towards the generator's
  own: 0.055 to 0.073 (0.067 when not told; unprompted 0.085). Without the objection the twist suffers as well (21 to 14 of 40).
- **An objection answered is often replaced by another:** 63 of 78 rewrites still get one, though rarely "already tried" (2, from 17).

## Third round: keep the change and the parent (30 December 2026)
`third/`. The writer is told that the change must drive the story and the parent must show, and to change as little as the objection needs.
The brake is stricter: the first version also stands if the change or the parent, read back from it, no longer reads back. Both rounds are
held to it now.

| Of 78 | second round | third round | best of both, in the app |
|---|---|---|---|
| Objection gone (partly) | 56 (22) | 29 (48) | |
| Twist reads back (first versions: 45) | 26 | 35 | |
| Parent reads back (first versions: 54) | 32 | 45 | |
| Voice (first versions 0.055) | 0.073 | 0.063 | |
| Stopped by the strict brake | 43 | 33 | 28 |
| ... for a lost twist / a lost parent / copy or too close | 23 / 25 / 3 | 19 / 12 / 5 | |
| Rewrite in use and objection gone | 22 | 17 | 29 |
| ... and all five checks passed | 6 | 10 | 12 |

- **Protecting the twist costs answers.** The careful writer keeps more of the pitch and removes half as many objections.
- **The brake is partly noise.** The untouched first versions went through the same read-back again: 10 of the 45 twists that had been read
  back were "lost" with nothing changed, and 3 of the other 33 appeared. So about half of the 19 lost twists may be the reading. One reading
  is too few to reject a rewrite on; two that agree would be fairer.
- **Two tries beat one stricter try.** `npm run propose` takes, for each proposal, the best rewrite that stands from either round. Choosing the
  better of two also favours lucky readings, so the last column flatters a little.
- **Shortlist.** All ten now pass the five checks with the objection gone: eight from the third round, two from the second.

## The rewrite step on a new set
Two rewrites for each pitch, the best that stands is used: `ROUND=second CONTROL=off` (free) and `ROUND=third` (keeps the change and the parent),
each `rewrite.mjs write`, `collect`, `read`, `keep`, then `readback.py write`, `sort`, `keep`. **Read twice:** give the same `write-*` sheets and one
more set of reader sheets to other fresh models and keep the answers as `readback2.json` and `read2.json` in the round's folder. A change or a parent
counts as lost only when both readings lose it. Without those files one reading decides, as in the rounds above.
