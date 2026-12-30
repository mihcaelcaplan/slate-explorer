# Tone: what can be read from a text, and how far to trust it

**Two coordinates for every show: `wonder` and `dread`.** `shame` can be read only where there are reviews and episode
summaries (22 shows). The other seven feelings did not pass and are not published, so that nobody builds on them.

**For comedy use the listed genre.** Amusement read from text says no more than the comedy label does.

## Files
| File | What is in it |
|---|---|
| `shows.json` | `shows.<id>.from_opening.{wonder,dread}`, and `from_full_text` for the 22. Pool shows are named `network/id` |
| `lineage.json` | parent and child pairs, with the same-show yardstick; not enough pairs yet |
| `tests.json` | every test behind the choice, and the rule in words |
| `review_closeness.npz` | closeness numbers per review passage, no text; lets the tests run without the reviews |

A reading: `z` where the text falls on the roster's scale (mean 0, spread 1); `above` share of roster shows below it;
`likely` where a reading from full reviews would probably fall, with `likely_low` and `likely_high` holding it four times
in five; `sure` how sure the side is; `says` is `high`, `low` or `cannot say`.

**Use `says`, not `z`.** Two openings in three come back `cannot say`, and that is the honest answer for 35 words.

## Parents and children (`lineage.json`)
**There is no base rate yet.** The pools state a parent that is also a readable show for only 29 pairs so far; about 160 to
260 are needed before the share of tone a child keeps is known within 0.3. `enough` says whether that point is reached.
Until then, do not feed the proposer a rate from this file. `python scripts/tone/lineage.py` reruns it as the pools grow
(`POOL_DIRS` points it at pool folders that are not merged yet).

Two different 35-word stretches about the **same** show agree at only 0.44 on wonder and 0.34 on dread. So one parent and
one child that read differently may well have the same tone; only many pairs together can say.

## Reading a new text
```
npm run -s tone -- pitches.json --out tone.json
```
`[{ "id", "text", "title"? }]`, or `{ "pitches": [...] }`. Names, years, brands and production facts are taken out and the
first 35 words of story are read, for real shows and pitches alike. `read_text` shows what was read. Do not run two at once.

## What it does and does not mean
- It reads the **subject**, not the treatment. *Los Espookys*, a comedy about people who love horror, reads as the most
  dreadful show on the roster. "Dread, but played for laughs" is dread here.
- `wonder` is close to "science fiction or fantasy": with the listed genre held fixed, less of it is left.
- `dread` passes narrowly from an opening in one of the two models, and does not pass from the whole premise.
- A generator told to raise a score can do it with the right nouns. Use these to describe pitches, not to reward them.

## How the tests work
Seven plain sentences per feeling (`scripts/tone/probes.json`), written before any was tried. A text's reading is its
closeness to them, less its own mean over all ten feelings. Two language models, each on its own.

1. Does the reading from a show's premiere reviews agree with the reading from its episode summaries? **Any** sentence
   agrees somewhat, because both are about one show ("It is set in a city" does), so a feeling has to beat nine in ten
   of 30 neutral sentences, not zero.
2. Still so with the comedy label held fixed? Does it pick out the genres predicted beforehand on 280 roster shows, with
   the genre words cut from the text? Does one half of a show's reviews agree with the other half?
3. Does the opening agree with the full reading, again better than nine in ten neutral sentences?

`npm run tone` rebuilds the table; `python scripts/tone/test.py` reruns the tests.
