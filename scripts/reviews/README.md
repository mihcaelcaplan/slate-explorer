# Reviews: what critics wrote before anyone knew the outcome

First-season reviews dated from 30 days before to 31 days after the premiere, for the 24 shows,
plus 17 linked shows in `extra.json` (a shared world, or a parent a critic named). **No review text is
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
| `truth.py` | the same parents as a scoring set, with ids in the pools (`meant.txt`), beside what Wikipedia states (`stated.txt`) | `parent_truth.json` |
| `alike.py` | is a child nearer to its parent than to other shows, in their reviews? 23 links | `alike.json` |
| `cast.py`, `credits.py`, `dump.py`, `hours.py` | what each lead had done before the premiere, and the kind of casting that makes. 312 shows | `data/cast/` |

**What is read.** Not paid outlets, not pages marked as not free, and not outlets whose robots file bars this script or
`Claude-User`, or reserves text and data mining. One request at a time per outlet, 4 seconds apart. A refusal is remembered
and final. `seeds.txt` lists addresses found by one web search per show over the same outlets, because Wikipedia cites
many reviews of hits and few of quiet shows.

**What the numbers mean.** `shares`: what a review's sentences are about. `judging`: share of sentences that say good or
bad. `performers`: who is discussed, with words from a fixed list found near the name; the words are not always praise, and
not always about the performer. `mentions_renewal` marks reviews that already knew of another season. `panel`: the eight
open outlets that cover most shows; clusters use only those, so The Last of Us does not outweigh the rest.

**The 17 linked shows** are used only by `alike.py`. `findings.json`, `control.json` and `coverage.json` stay on the 24, and
adding shows cannot move them. That had to be made true: at first the extra shows changed which words counted as names, and
those few changed words were enough to turn one holding cluster into two. Do not build on the number of clusters.

**Does a child play like its parent?** In whole passages, yes: the parent is nearer than about 84% of other shows (50% by
chance), and still 82% with the pair's shared subject words blanked. In the ten feelings, no: 47% on one model and 61% on the other.
So critics write about the pair in like terms, but it is not a tone we can name. Critics chose many of these links
themselves, often in the same outlets, which flatters the result; passages that name the other show are left out.

**Parents that critics name** (`parents.json`, 106 rows from 215 reviews). In the 24, 38% of reviews compare the show to an
earlier work and 17% describe it as an earlier work with a change; in the 17 linked shows, 46% and 16%. Give the first set more
weight, since the second was partly chosen because critics had named it. 17 parents were named by two or more outlets on their own.

**Casting** (`data/cast/`). Pages come from Wikipedia's bulk dump of 1 December 2026 (`dump.py`), not the rate-limited API.
`profiles.json` is the file for a proposer: a kind of casting per show, no names. It is judged by the rules in `cast.py`; the
facts are in `<show>.json`. Limits: billing order is not always who leads (alphabetical billing is marked); a page that does
not mark seasons can list later regulars; `calling` uses today's words; a main part is only counted where the page says so,
or for 8 or more episodes a year, so "first main part" can miss an unlabelled miniseries; stage work is not counted.
Readers are an estimate from one bulk hourly file a month (`hours.py`): against 43 exact counts it correlates 0.99, runs 10%
low and gives the same band 36 times. There are no counts before July 2015, so 56 older shows have no `shape`.
Seven shows, mostly anthologies, list no regular cast and have no file.

**Known limits.** Labels were given by a language model and await a person. The held-out set was scored a few times as
name matching was fixed; no setting was chosen on it. A sentence with a verdict in it usually also describes something, so
verdicts cannot be cut out sentence by sentence; the praise direction is removed from the vectors instead.
