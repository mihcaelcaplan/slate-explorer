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

## The full run
3,746 shows are on the map: the 24, 245 more from the Apple and HBO rosters, 3,477 others. Best known first; as nothing records how known a show
is, the order comes from seasons, being named as a parent, page length and a judged list (`scripts/layers/well-known.txt`).
`run-5`, `run-7`, `run-10` and `run-15` hold shows whose pool record says too little; they were written from longer sections of the dump of 1 December 2026.
62 shows with fewer than three layers are left off. The checks below were made at 1,709 shows and not repeated since.

`run-17` and `run-18` (792 shows) are the rest of the Netflix folder with at least 30 words of story, Pluto among them. The figures above are from before
them. Shows that share a page with their manga or novel (`shares_page_with` in the pool) are described from that work's story.

`run-19` holds 138 thin Netflix shows, written from longer sections of their pages (`scripts/layers/longer.py`); 10 of them have fewer than three layers.
56 Netflix shows remain without texts because their pages do not say what the story is.

**The same show written twice** (`the-24-again.json`). The 24 have texts from an earlier round, by another writer (model sessions too), so this run's writer wrote them again. 19 of 24 land nearest to
their own first text among 1,709. The writer had seen three of the 24 as finished examples, so 19 is a little flattered.
**Style shows.** On one of the three axes the first writer's texts sit 0.8 of a standard deviation from the rest; the same shows by the second
writer 0.3. So about half of that gap is the writing. The 24 are also nearer to each other for it: 0.6 of their nearest 10 are among the 24,
0.2 with the second texts, 0.2 by chance.

**Near by taste** (`npm run check:taste`, stand-in taste sets): of a maker's hidden shows 20% are in the nearest 20, against 4% for a draw from the same genres;
text without genre labels finds 8%.

**The picture is loose.** Three axes hold 18% of the differences, and 9% of a show's true nearest 10 are nearest on the map too (chance 0.6%).

**Myths** (`public/data/map-myths.json`, from `data/myths/map.json`). On all five layers myths and shows form two crowds, because their settings differ. They
meet on engine, question and theme (`data/myths/map-check.json`), so nearness is taken there, each kind measured from its own middle. A region or a
single myth is drawn at the middle of its nearest shows; single myths only on those layers. The 88 stories marked `ask_first` are left out.

## Build
`scripts/layers/collect.py` checks and files a batch; `scripts/map/build.py` writes the map (PCA and UMAP, whole and per layer), the myths layer, the
extra lines of the pinned card and the pool vectors; about 40 seconds.

## Names of the axes (`axis-names.json`)

`scripts/map/axes.py` lists, for each PCA axis of the map, nine well-known shows from the far end on each side and the words more common there. A model proposed one word per end. A second model, given only the two words and twelve other shows without titles (six from the outer tenth at each end, drawn at random), had to say which end each belongs to. An axis keeps its name when at least nine of twelve were right: 54 of 56 did. The two others say "no clear contrast". The words name the ends; a show lying that way need not be what the word says (Pachinko lies far towards "fantastical"). UMAP axes have no names.
