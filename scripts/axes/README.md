# Axes: which studio would make this show?

- `npm run axes` trains on `data/roster/{apple,hbo}/*.json` and writes `public/data/axes.json` (the tab) and
  `scripts/axes/model.npz` (the judge). Options: `-- --roster dir`, `-- --draft`, `-- --shuffles 1000`.
- `npm run -s judge -- pitches.json --out judged.json` judges new texts. Without `--out` it prints JSON.

The first run makes a Python environment and downloads three models; after that a few pitches take a few seconds.

## The judge

**In:** a JSON list of `{ "id", "text" }`, or `{ "pitches": [...] }`. Other fields are passed through. Write the text like a
Wikipedia premise: one or two plain paragraphs, 30 to 150 words, story only. Names, years, brands and sentences about
production are removed before judging, exactly as for the real shows.

**Out:** `{ draft, trained_on, trust, studio_supported, judged: [...] }`, and for every pitch:

| Field | Meaning |
|---|---|
| `masked` | What the judge read. Check it when a score surprises you. |
| `studio.apple`, `studio.hbo` | Chance of each studio, calibrated on real shows the model had not seen, as if both made equally many shows. They sum to 1. |
| `studio.above_real_shows` | Share of real shows that look less like Apple than this pitch. |
| `axes.<id>.at` | Position on the axis; real shows have mean 0 and spread 1. `holds` says whether the axis passed its tests. |
| `nearest` | The five closest real shows, with cosine similarity of the masked texts. |
| `collapse.closer_than` | Share of real shows that are less close to their own nearest show than this pitch is to its nearest. |
| `collapse.onto_real_show` | True above 95%: the pitch is nearly an existing show. |
| `collapse.nearest_pitch` | The closest other pitch in the same file: shows a generator repeating itself. |
| `notes` | Reasons to doubt the scores: too short, or unlike anything real. |

**Read `trust` first.** If `studio_supported` is false (it needs the premise to beat luck after the plain facts are taken out, by both language
models), the studio score is not backed by held-out evidence, and a
generator that climbs it is climbing noise. The nearest shows and collapse fields do not depend on the classifier.
A generator can also learn to please the classifier without being more like the studio: high scores with a low
`closer_than` deserve suspicion, not celebration.

## How the test works
A ridge classifier on the text vectors, trained on four fifths of the shows and tested on the rest, six times over with
different splits. Shows of one world stay on the same side. AUC is the chance that a random Apple show scores above a
random HBO show: 0.5 is a coin. `p` comes from dealing the labels out again, up to a thousand times, through the same
procedure. The regularisation is chosen inside the training shows only.

| Result | What it asks |
|---|---|
| `text_masked`, `text_second_model` | Can the masked premise tell? Does a second language model agree? |
| `text_as_written`, `text_no_genre_words` | How much do names and brands give away? How much do genre words? |
| `only_year`, `only_length`, `only_genre`, `only_wording` | Can a boring fact alone do it? Wording means small words and punctuation. |
| `only_format`, `only_all_facts` | Animated, not in English, miniseries, where on the page the premise came from; and all plain facts together. |
| `text_minus_facts`, `second_minus_facts` | Is anything left once year, length, genre and format are taken out of the vectors? What they predict is learned from the training shows only. |
| `text_minus_facts_and_wording` | The same with small words and punctuation taken out as well. |
| `text_opening`, `opening_minus_facts` (and `_second`) | The first 35 words, without sentences about seasons or what came later. Wikipedia pages are edited after a show succeeds or fails, so the full text partly knows the outcome. For cancelled and one season, believe these rows and not the full premise. |
| `strict`, `strict_*` | The same tests on English, live-action shows from 2019 on only. |
| `text_same_years` | Counting only pairs first released within a year of each other. |

Two more targets run through the same tests: cancelled, and one season against three or more. They also use the HBO
shows from 2005 to 2014, which the studio question, the axes and the judge leave out. For those, the studio is
one of the boring facts.

**Axes** are the main directions left when the studio direction is taken out. One holds if it is found again when a
quarter of the shows is dropped (0.8) and a second language model orders the shows alike (0.5). Names are `judged` and
live in `data/axes/names.json` with the shows that were read; a name is dropped when those shows leave the ends.

`python scripts/axes/check.py` runs the test on made-up shows where the answer is known. Taking the facts out of all
shows at once, the tempting way, scores 0.45 where the truth is 0.50; the way used here scores 0.52 and still finds
real signals.

**Do not run two judges at once** in one checkout: they share a cache file. Give a whole round in one file when you can;
one run of 160 pitches takes about 7 seconds.
