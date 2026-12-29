# Embeddings and layouts

`npm run embed` (or `node scripts/embed/index.mjs`) rebuilds `public/data/layouts.json`. About 30 seconds after the
first run, which makes a Python virtualenv in `.venv/` and downloads two small models to `.models/` (about 220 MB,
both ignored by git). Options: `--data dir`, `--out file`. Versions and model revisions are pinned; the same input
gives the same file on the same machine. Another processor may turn or shift the picture slightly.

Rerun it whenever `layer_texts` or the feeling scores change.

## What happens
1. Each of the five `layer_texts` is embedded alone, and the five joined as `whole`, with all-MiniLM-L6-v2.
   The script warns if a text names its own title, platform, studio or maker.
2. A `feeling` space is built from the ten 0-3 scores (mean over a show's periods), with no language model.
3. **Neighbours** come from the full vectors. For the six text spaces closeness is cosine; for feeling it is
   1 minus the scaled distance between scores.
4. A second model, bge-small-en-v1.5, reads the same texts. It draws nothing; it only checks.
5. UMAP from 30 random starts, in 3D and 2D, plus PCA. The seed shown is the one that agrees most with the rest.

## What each number means
| Field (per space) | Meaning |
|---|---|
| `neighbours[].pct` | Share of all pairs that are less close than this one. Use this, not `sim`, to compare layers. |
| `neighbours[].shared_layer` | The layer where the pair ranks highest, if it is in the closest fifth there. `null`: no single layer explains it. |
| `neighbours[].second_model_pct` | The same rank according to the second model. |
| `stability`, `stability2` | How many of a show's 4 nearest dots stay the same from seed to seed, 3D and flat. |
| `faithful`, `faithful2`, `faithful_pca*` | How many of its 4 true neighbours are among its 4 nearest dots in the picture shown. |
| `groups[].kept_in_seeds` | Share of seeds where the whole group lands in one cluster. |
| `groups[].kept_when_shows_removed` | The same when a random quarter of the shows is taken out. |
| `groups[].beats_shuffled` | Closer together than 95% of the groups the method finds in shuffled numbers. |
| `groups[].stable` | All of: both `kept` at 0.8 or more, close in both models, and beats shuffled. |
| `shuffled` | What the method finds when the numbers are dealt to the wrong shows. |

**Seed stability alone proves very little.** UMAP on shuffled numbers still gives several groups that survive
every seed, because the seed only changes the drawing, not the vectors. That is why `stable` asks for more.

`same_slate` compares how often neighbours share a platform with chance. A high value may be a real difference
between slates, or only that two people wrote the two sets of texts. The number cannot tell which.
