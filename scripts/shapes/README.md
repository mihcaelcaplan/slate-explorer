# Shapes: how a story moves, not where it sits

`npm run shapes` writes `public/data/shapes.json` for the Patterns tab. About 35 seconds once the first run has fetched
650 MB of word vectors (only our words are kept), the labMT word list and a small sentiment model.
`python scripts/shapes/check.py` checks the path measures against exact solutions.

## The papers, read in full, against this corpus

| | What they did | What we have |
|---|---|---|
| Toubia, Berger, Eliashberg, PNAS 2021 | Full text: subtitles of 4,118 films, captions of 12,401 TV **episodes**, 29,300 papers. 250-word windows, each the mean of 300-dimension word vectors. Lasso on ratings with year, genre, channel, length and 100 topics as controls. | Summaries, not the text. About 175 words an episode, so one episode is less than one of their windows. A **season** of about 1,570 words is the shortest thing with a path. |
| Reagan et al., 2016 | 1,327 whole books of 20,000 to 100,000 words. A 10,000-word window slides through each; they call that the minimum for a meaningful score, and warn that word lists do worse than chance on single sentences. Compared with shuffled words and with nonsense text. | Our longest **show** in full is 8,379 words. No window fits. |
| Iyyer et al., NAACL 2016 | Raw text of 1,383 novels: 20,013 pairs, 380,408 spans of 200 tokens naming exactly two characters, at least five spans a pair, names found with coreference. A recurrent network learns descriptors and a path through them. | 38 hand-written pairs, 618 sentences naming both. Too little to train anything. |

The supporting information of the first paper was not read, only the article: details it leaves to the SI (the exact
handling of flat ellipsoids, the trend and end effects) are ours.

## Measures
- **Speed**: mean distance between neighbours. **Circuitousness**: distance travelled over the shortest route with the
  same first and last point. **Volume**: geometric mean of the axes of the smallest ellipsoid around the points.
- Volume ignores order, so shuffling cannot test it. With so few points the ellipsoid has a closed form (`paths.py`).
- **Order ratio**: a season's value over the mean of its own shuffles. Subject, vocabulary and length cancel out, which
  is the point: it does not depend on where a show sits.

## Shuffles
`all` moves every passage. `inside` moves passages only within their episode. `episodes` moves whole episodes, and is
the one that asks about the season: the first two are easily beaten, because pieces of one summary belong together.
A measure beats shuffling if it does so in the paper's word vectors and in both sentence models.

## Fields of `shapes.json`
`tests` every reading, unit and shuffle; `lags` how far likeness reaches, 1 to 5 episodes apart (1 is average);
`kinds` whether a measure depends on length, agrees between readings, and belongs to a show; `outcomes` first seasons
only, held-out shows; `arcs`, `ties` how thin the text is for the other two methods; `seasons`, `view` for the tab.
