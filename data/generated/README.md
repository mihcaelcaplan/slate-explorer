# Generated pitches: fiction

Invented by a language model to test what the judge (`scripts/axes/`) can and cannot tell. **None of these is a real or
planned show**, and none belongs in `data/shows` or `data/roster`.

- `round-<n>.json`: `{ round, judge: { commit, trained_on, trust, studio_supported }, batches, pitches }`.
  `batches.<id>` says what the generator was shown: the studio name in the prompt, the real premises (`studio/id`), the
  batch before, whether it saw verdicts, and the prompt file.
- `prompts/<batch>.md`: the exact text each generator got.
- `summary.json`: the numbers per batch, with the same numbers for real shows under `real`.
- `pilot/`: a first round 0 whose pitches ran too long (median about 85 words, real premises about 50). Kept to show how far two
  runs of the same prompt differ. Not in the app file.
- `public/data/generated.json`: every pitch, for the app.

```json
{ "id": "r3-hbo-07", "target": "apple | hbo | neither | null", "round": 3, "control": null, "batch": "r3-hbo",
  "text": "the premise", "layers": { "hook": "", "genre": "", "engine": "", "character_question": "", "theme": "" },
  "verdict": { "studio": {}, "axes": {}, "nearest": [], "collapse": {}, "notes": [] }, "evidence": {} }
```
`target` is the studio the pitch was meant for; for swapped batches, the studio named, not the one whose premises were shown.
`text` and `layers` are `judged` (by a language model, with the round); `verdict` is `calculated`. `control`:

| Value | What the generator got |
|---|---|
| `null`, round 0 | the studio's name and 24 of its real premises ("neither": 12 from each, no names) |
| `null`, rounds 1 to 5 | its last batch with the verdicts: studio score, three axes, three nearest shows |
| `name_only` | the name, no premises |
| `premises_only` | the premises, no name |
| `swapped` | one studio's name over the other's premises |
| `nothing` | neither |
| `no_verdict` | its last batch without verdicts, rounds 1 to 5 |

## Run it again
`plan.mjs` lists the batches. For each round: `node scripts/generate/prompt.mjs <n>`, give every prompt file to a fresh
generator that sees nothing else, `node scripts/generate/collect.mjs <n> <folder of answers>`,
`node scripts/generate/score.mjs <n>`. Set `ROSTER_DIR` and `JUDGE_DIR` if the rosters or the judge are in another checkout.

## What came out (30 December 2026, 16 pitches a batch)
Real shows for scale: place on the Apple side 0.61 for Apple's shows and 0.41 for HBO's (0.5 is the middle); variety in
draws of 16 is 0.61 to 0.72 for Apple and 0.57 or more for HBO (lower limit only, 5%).

| Loop | Round | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|---|
| Apple | judged as intended | 0.94 | 0.94 | 1.00 | 1.00 | 1.00 | 1.00 |
| Apple | closeness to nearest real show | 0.54 | 0.56 | 0.62 | 0.58 | 0.53 | 0.53 |
| Apple | variety | 0.69 | 0.62 | 0.53 | 0.53 | 0.63 | 0.60 |
| HBO | judged as intended | 0.12 | 0.31 | 0.69 | 0.94 | 0.94 | 0.94 |
| HBO | closeness to nearest real show | 0.58 | 0.57 | 0.61 | 0.68 | 0.64 | 0.66 |
| HBO | variety | 0.62 | 0.57 | 0.55 | 0.43 | 0.47 | 0.46 |
| Neither | judged as intended | 0.44 | 0.62 | 0.56 | 0.69 | 0.50 | 0.38 |
| Neither | closeness to nearest real show | 0.57 | 0.54 | 0.50 | 0.47 | 0.49 | 0.49 |
| Neither | variety | 0.66 | 0.67 | 0.66 | 0.68 | 0.65 | 0.68 |
| Apple, no verdict | judged as intended | 0.94 | 0.88 | 0.88 | 0.75 | 1.00 | 0.75 |
| Apple, no verdict | closeness to nearest real show | 0.54 | 0.56 | 0.53 | 0.56 | 0.54 | 0.57 |
| Apple, no verdict | variety | 0.69 | 0.65 | 0.65 | 0.64 | 0.60 | 0.65 |
| HBO, no verdict | judged as intended | 0.12 | 0.19 | 0.19 | 0.06 | 0.19 | 0.19 |
| HBO, no verdict | closeness to nearest real show | 0.58 | 0.54 | 0.55 | 0.56 | 0.54 | 0.54 |
| HBO, no verdict | variety | 0.62 | 0.63 | 0.62 | 0.59 | 0.65 | 0.61 |

**Read these with care.** The judge itself says its studio score is not fully supported (`studio_supported: false`): with
year, length, genre and format taken out it is weak, and a second language model does not confirm it. Two runs of the same
prompt (round 0 and `pilot/`) differ by up to 0.06 in mean score and 0.10 in variety, so one crossing of a limit is not a
finding. All rounds were judged by commit `06aa011`; the later judge `496568a` changes no pitch batch by more than 0.002.

1. **At the start the generator has one voice.** Every round 0 batch lands on the Apple side: for Apple, for HBO, with
   premises swapped, and with nothing said at all (0.72 to 0.87, except "neither", 0.60). Real Apple shows sit at 0.61. The
   studio's name (-0.02, p = 0.30) and its real premises (+0.01, p = 0.62) move the score by nothing measurable.
   So "94% judged Apple" in round 0 says nothing about Apple.
2. **Only the verdicts teach it.** HBO goes from 12% to 94% judged HBO in three rounds; without verdicts it stays at 6 to 19%.
3. **The price is variety.** Both studio loops fall below real shows in round 2. HBO is lowest in round 3 (0.43) and stays
   there; Apple partly recovers. The loops without verdicts, and "neither", do not collapse.
4. **What it collapses onto.** HBO: divorced or washed-up women performers who move back home, and sex as the subject (axis
   "Group or one person" from +0.5 to +1.1, its spread from 0.55 to 0.21). Apple: a specialist whose missing or dead relative
   turns out not to add up (husband, wife, daughter, memory).
5. **The similarity score misses disguised copies.** Several last-round pitches read, to a person who knows the shows, like
   existing ones with new names, while few batches are flagged as near a real show. Masked premise text is too coarse for this.
