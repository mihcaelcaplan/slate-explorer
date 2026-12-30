# Layer texts for the wide pool
Five short texts per show (hook, genre, engine, character question, theme), as the 24 have, so that every show can sit on the Meaning map.
Keyed by Wikipedia address. All `judged`: written by the model named in `evidence.by`, from the Wikipedia opening, premise and genre
labels only, with title and credits withheld (`scripts/layers/source.py`, `BRIEF.md`). The writer may still have recognised a show.
A layer the text says nothing about is empty.

## Does it work? (`check.json`, `scripts/layers/test.py`)
151 shows: 31 makers with 3 or 4 unrelated shows each, and 19 sequel or spin-off pairs. Same-maker shows found among a show's nearest 20:

| compared by | same maker | related pair |
|---|---|---|
| chance | 13% | 13% |
| first 35 words | 16% | 42% |
| genre labels | 35% | 58% |
| genre labels, read as text | 40% | 66% |
| five layer texts, joined | 39% (30 to 47%) | 76% |
| **five layer texts and genre labels (what the app does)** | **44%** (37 to 52%) | 84% |

- The layer texts clearly beat the first 35 words: 22 points more (15 to 30).
- Alone they do **not** clearly beat genre labels: 4 points more (-6 to 14). Together the two beat labels alone by 9 (4 to 15).
- Most of it comes from the genre layer, which also holds setting and tone: 50% by itself. That is the best of five, picked after the fact.
- Two writers were tried. They score alike; the second filled more gaps with things the text does not say, so the first is used.

A shared maker stands in for taste here. No person's taste has been tested. The percentages are for 151 shows and will be lower in a larger pool.

## Build
`scripts/layers/collect.py` checks and files a batch; `scripts/map/build.py` writes the map and the pool vectors.
