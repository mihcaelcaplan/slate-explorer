# Does a parent show's run say anything about its child's?

Parents here are the ones stated in the pool records, on Wikipedia pages (dump of 1 December 2026) or in Wikipedia's lists of spin-offs, revivals and remakes. Numbers and ids only.

## Answers

| Question | Answer |
|---|---|
| Does the original's run predict the remake's? | No link found (n 44). Only a link of about 0.43 or stronger would show. |
| Do remakes do worse than the network's usual? | Perhaps: 21% long against 32% expected, n 48, p 0.07. Not established. |
| Do spin-offs do better? | Yes: 48% long against 29% expected, n 100, p 0.0001, q 0.0008. Clear in the US, weaker in the UK. |
| Does the parent's run predict the spin-off's? | No (0.11, p 0.36). |
| Is there a best gap in years? | None found. |
| Do later children do worse? | Too few to say: 38 children of 16 parents. |
| Does keeping the same makers help? | No difference found. |

"Long" means three seasons or more. Correlations run from -1 to 1.

## Method

- **Children:** shows in the pools first released 1980 to 2021 with a known season count. Limited series, children's, animated and unscripted shows are out. 2,680 shows qualify.
- **Expected share:** shows on the same network in the same five years, leaving the child out, pulled towards all networks in those years by the weight of 10 shows. Over all 2,680 it gives 29.3% against 29.5% actual.
- **Rates:** each child is swapped for a random show of its own network and period, 10,000 times.
- **Links with the parent:** parents are dealt out again at random, a whole parent at a time.
- **Order of children:** order is shuffled within each parent.
- **q** corrects p for all the tests in the file, on both outcomes (long run, and log2 of seasons).
- One parent per child and kind, the most recent. "Based on" counts as a remake if the parent is from another country, a revival if the title is the same, and otherwise a spin-off.
- These rules were fixed before the outcomes were looked at. The rows marked `check` in `tests.json` were added after the first run.

## a. Remakes

| Test | n | Result |
|---|---|---|
| Long runs, all remakes | 48 | 20.8% against 31.9%, p 0.067, q 0.17 |
| From another country | 47 | 21.3% against 32.2%, p 0.067 |
| US networks | 37 | 18.9% against 31.5%, p 0.052 |
| UK networks | 11 | 27.3% against 33.2%, p 0.75 |
| Original's seasons and remake's run | 44 | 0.10, p 0.52 (log2 0.19, p 0.21) |
| Original's seasons when the remake began | 44 | 0.13, p 0.38 (log2 0.24, p 0.10) |

Originals with 3+ seasons gave 27.6% long remakes (n 29), shorter ones 6.7% (n 15), p 0.13. That is 8 shows against 1.

## b. Spin-offs, revivals, sequels

| Kind | n | Long | Expected | p |
|---|---|---|---|---|
| Spin-offs | 100 | 48.0% | 28.6% | 0.0001 |
| Spin-offs, first child of each parent only | 84 | 45.2% | 28.6% | 0.0003 |
| Spin-offs, US networks | 64 | 48.4% | 25.5% | 0.0001 |
| Spin-offs, UK networks | 36 | 47.2% | 34.1% | 0.15 |
| Reboots and revivals | 23 | 34.8% | 28.4% | 0.46 |
| Sequels and prequels | 18 | 38.9% | 32.1% | 0.61 |
| All three | 140 | 45.0% | 29.0% | 0.0001 |

Parent's seasons against the child's run:

- Spin-offs 0.11 (p 0.36), and 0.00 using the parent's seasons when the child began.
- Revivals 0.40 (n 21, p 0.09).
- Sequels and prequels 0.65 on log2 seasons (n 18, p 0.003, q 0.019) but 0.03 on long runs. Eighteen shows and two outcomes that disagree: a lead, not a finding.
- All three, parent measured against its own network's usual: 0.34 on log2 seasons (n 64, p 0.007, q 0.035), 0.29 on long runs (p 0.028, q 0.11). Weak support that parents who beat their network have children who do.

Gap between the parent's end and the child's start, all three kinds (test for any difference: p 0.53):

| Gap | n | Long | Expected |
|---|---|---|---|
| Parent still running | 48 | 50.0% | 28.9% |
| 0 to 2 years | 30 | 36.7% | 31.5% |
| 3 to 10 years | 24 | 41.7% | 30.1% |
| 11 years or more | 36 | 44.4% | 26.1% |

## c. Parents with many children

Most children in the pools: Star Trek 9, The Walking Dead 7, The Story of Tracy Beaker 5, NCIS 5, then Lonesome Dove, Super Friends, The Office (UK), Comedy Playhouse and Law & Order with 4 each. This counts only children on the networks the pools cover, and includes children too recent or of the wrong type for the tests.

- Each later place goes with a long-run share 13 points lower (n 38, 16 parents, p 0.105). For spin-offs alone, 12 points (n 28, 12 parents, p 0.25). The direction fits a parent being used up, but the sample is too small.
- Children of parents with more children run longer (0.22 on log2 seasons, n 189, p 0.007, q 0.035). This is circular: a child that does well gets siblings.

## d. Same makers or different

Spin-offs, revivals, sequels and prequels:

| Shared with the parent | Yes | No | p |
|---|---|---|---|
| Creator, developer or showrunner | 44.4% (n 72) | 56.1% (n 41) | 0.26 |
| Any writer or producer | 43.1% (n 102) | 53.3% (n 30) | 0.23 |
| Network | 45.9% (n 85) | 42.9% (n 56) | 0.97 |

Adding remakes makes the same network look better (46.5% against 32.0%, p 0.053), because remakes are nearly all on another network.

## Limits

- Spin-offs are ordered from shows that already did well, by networks inclined to keep them. The higher rate is not proof that being a spin-off causes a longer run.
- Season counts may include seasons announced but not aired. UK series are counted as seasons.
- Pairs that nobody has written down as such are missing.
- Shows without a season count are left out. Counting them as short runs changes little: spin-offs 46.6% (n 103), remakes 20.0% (n 50).

## Running it

`collect.py` writes `data/lineage/pairs.json` (449 pairs) and `tests.py` writes `data/lineage/tests.json`. Use the Python in `scripts/embed/.venv`; the dump is read through `scripts/pool/b/lookup.py`.
