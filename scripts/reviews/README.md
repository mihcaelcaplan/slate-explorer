# Reviews: what critics wrote before anyone knew the outcome

First-season reviews dated from 30 days before to 31 days after the premiere, for the 24 shows. **No review text is
committed.** Fetched pages stay in `.cache/` (ignored by git); `data/reviews/` holds dates, addresses, hashes and numbers.

Run in this order, with Python and `scripts/embed/requirements.txt` plus `lxml`:

| Step | Does | Writes |
|---|---|---|
| `find.py` | review citations on the shows' Wikipedia pages | cache |
| `pull.py` | reads pages that may be read | cache, a log of every refusal |
| `sample.py` | draws sentences to label by hand | cache; labels are in `data/reviews/labels.json` |
| `sort.py --final` | trains the sorter, scores it on sentences it never saw | `separation.json` |
| `measure.py` | measures, vectors, clusters and their tests | `shows/`, `pulled.json`, `vectors.npz`, `findings.json` |
| `control.py` | the same reading made from plot summaries instead | `control.json` |
| `coverage.py` | counts by studio side, outcome and year | `coverage.json` |
| `parents.py` | checks and counts the earlier works critics name (`pairs.txt`) | `parents.json` |
| `alike.py` | do linked shows read alike in tone? five pairs so far | `alike.json` |
| `cast.py` | what each lead had done before the premiere | `data/cast/` |

**What is read.** Not paid outlets, not pages marked as not free, and not outlets whose robots file bars this script or
`Claude-User`, or reserves text and data mining. One request at a time per outlet, 4 seconds apart. A refusal is remembered
and final. `seeds.txt` lists addresses found by one web search per show over the same outlets, because Wikipedia cites
many reviews of hits and few of quiet shows.

**What the numbers mean.** `shares`: what a review's sentences are about. `judging`: share of sentences that say good or
bad. `performers`: who is discussed, with words from a fixed list found near the name; the words are not always praise, and
not always about the performer. `mentions_renewal` marks reviews that already knew of another season. `panel`: the eight
open outlets that cover most shows; clusters use only those, so The Last of Us does not outweigh the rest.

**Known limits.** Labels were given by a language model and await a person. The held-out set was scored a few times as
name matching was fixed; no setting was chosen on it. A sentence with a verdict in it usually also describes something, so
verdicts cannot be cut out sentence by sentence; the praise direction is removed from the vectors instead.
