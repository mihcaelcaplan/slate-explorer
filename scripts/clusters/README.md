# Clusters: what keeps happening, found without our labels

`npm run clusters` reads `data/corpus/` and writes `public/data/clusters.json` for the Patterns tab. The first run
downloads five models (about 1.2 GB, into `scripts/embed/.models`) and takes some minutes; later runs embed only new text
and take about 15 seconds. The same input gives the same file on the same machine.

1. **Mask** (`mask.py`). Names become "someone", "somewhere", "a group" or "something", by a name recogniser plus every
   word with a capital inside a sentence. Then words with 70% of their uses in one show or world (4 uses or more) go too:
   dragon, patient, yakuza. Titles, platforms and our labels are never used. Show and world ids are used for this
   masking and for the tests, not for finding clusters.
2. **Embed** (`vectors.py`) every passage. all-MiniLM-L6-v2 finds the clusters, bge-small-en-v1.5 checks them: the pair
   from round one. mpnet and bge-base are larger witnesses that decide nothing.
3. **Cluster** with k-means on 25 dimensions, for 3 to 12 clusters, and keep the cut with most passages in clusters that hold.
4. **Test.** A cluster holds if all of these are true (overlap is Jaccard: shared passages over all passages in either):

| Test | Bar |
|---|---|
| `reseed`: found again from 10 other random starts | 0.6 |
| `second_model`: found by the second model on its own | 0.5, and above `show_only` |
| `show_only`: the same with the second model's answers shuffled inside each show, so only "which show" is left | sets the bar |
| `quarter_dropped`: found again with a quarter of the shows gone, 12 times | 0.5 |
| `worlds`: spread over shows, counted as an equal split over so many worlds | 5 |

Also saved: `ladder` (how much closeness is "which show is this" after each masking step), `sweep` (every cut tried),
`sweep_show_removed` (the same with each show's average taken out), `shuffled` (the whole search on dealt-out numbers).

**Names** live in `data/clusters/names.json`, tagged `judged`, with the passages that were read. If a rebuild moves the
clusters so those passages are no longer central, the name is dropped and the tab shows the typical words instead.

`feelings` compares the clusters with the hand scores in `data/feelings/`, across shows. The p values are corrected for
looking at every pair at once.
