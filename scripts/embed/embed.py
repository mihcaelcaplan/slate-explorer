"""Embeddings, neighbours, layouts and stability for the Meaning and Time tabs.

Reads   data/shows/*.json (layer_texts), data/feelings/*.json (element scores)
Writes  public/data/layouts.json
Rerun   npm run embed (or: node scripts/embed/index.mjs) (see README.md here for what each number means)

Neighbours always come from the original vectors. The layouts are only pictures of them.
"""
import argparse, glob, json, os, re, sys, warnings
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import numpy as np

warnings.filterwarnings("ignore")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HERE = os.path.dirname(os.path.abspath(__file__))

LAYERS = ["hook", "genre", "engine", "character_question", "theme"]
ELEMENTS = ["warmth", "amusement", "wonder", "hope", "longing", "grief", "shame", "anger", "dread", "tension"]
# The first model makes the map. The second only checks it: do the neighbours survive another reader?
MODELS = [
    dict(id="sentence-transformers/all-MiniLM-L6-v2", revision="1110a243fdf4706b3f48f1d95db1a4f5529b4d41", pool="mean"),
    dict(id="BAAI/bge-small-en-v1.5", revision="5c38ec7c405ec4b44b94cc5a9bb96e735b38267a", pool="cls"),
]
SEEDS = list(range(1, 31))
K = 4                 # how many nearest shows count as "near"
UMAP_NEIGHBOURS = 6
KEPT = 0.8            # a group is stable if it holds in this share of the runs, for both tests
CLOSE = 0.8           # a layer explains closeness if the pair is in the closest fifth of all pairs in it
MAX_TOKENS = 256


# ---------- vectors ----------
class Embedder:
    def __init__(self, spec):
        from huggingface_hub import hf_hub_download
        import onnxruntime as ort
        from tokenizers import Tokenizer
        get = lambda f: hf_hub_download(spec["id"], f, revision=spec["revision"], cache_dir=os.path.join(HERE, ".models"))
        tok = Tokenizer.from_file(get("tokenizer.json"))
        tok.padding = tok.truncation = None
        self.tok = tok.compile()
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 1      # same bytes on every run
        self.sess = ort.InferenceSession(get("onnx/model.onnx"), opts, providers=["CPUExecutionProvider"])
        self.inputs = {i.name for i in self.sess.get_inputs()}
        self.pool = spec["pool"]
        self.cut = 0

    def __call__(self, text):
        ids = self.tok.encode(text).ids
        if len(ids) > MAX_TOKENS:
            self.cut += 1
            ids = ids[:MAX_TOKENS - 1] + ids[-1:]
        a = np.array([ids], dtype=np.int64)
        feed = {"input_ids": a, "attention_mask": np.ones_like(a), "token_type_ids": np.zeros_like(a)}
        h = self.sess.run(None, {k: v for k, v in feed.items() if k in self.inputs})[0][0]
        v = h.mean(0) if self.pool == "mean" else h[0]
        return v / np.linalg.norm(v)


def cosine(V):
    return np.clip(V @ V.T, -1, 1)


def feeling_sim(V):
    """1 = same ten scores, 0 = as far apart as 0-3 scores allow. Cosine would call a mild and a strong mix equal."""
    d = np.sqrt(((V[:, None] - V[None]) ** 2).sum(-1))
    return 1 - d / (3 * np.sqrt(V.shape[1]))


def percentiles(S):
    """For each pair: the share of other pairs that are less close. Comparable across layers, raw cosines are not."""
    n = len(S)
    iu = np.triu_indices(n, 1)
    vals = np.sort(S[iu])
    P = (np.searchsorted(vals, S, "left") + np.searchsorted(vals, S, "right") - 1) / 2 / max(1, len(vals) - 1)
    P = np.clip(P, 0, 1)
    np.fill_diagonal(P, 1)
    return P


# ---------- layouts ----------
def umap_layout(S, dim, seed):
    import umap
    D = np.clip(1 - S, 0, None)
    np.fill_diagonal(D, 0)
    # init="random" on purpose: the default start is nearly the same for every seed and would fake stability.
    X = umap.UMAP(n_components=dim, n_neighbors=min(UMAP_NEIGHBOURS, len(S) - 1), min_dist=0.3, metric="precomputed",
                  init="random", random_state=seed, n_jobs=1, n_epochs=500).fit_transform(D)
    return np.nan_to_num(np.asarray(X, float))


def pca_layout(V, dim):
    C = V - V.mean(0)
    U, s, Vt = np.linalg.svd(C, full_matrices=False)
    sign = np.sign(Vt[np.arange(len(Vt)), np.abs(Vt).argmax(1)])
    share = float((s[:dim] ** 2).sum() / (s ** 2).sum())
    return (U * s * sign)[:, :dim], share


def unit(X):
    X = X - X.mean(0)
    return X / max(1e-9, np.linalg.norm(X, axis=1).max())


def turn_to(X, ref):
    """Rotate or mirror X onto ref (no stretching), so switching layer moves dots no more than it must."""
    U, _, Vt = np.linalg.svd(X.T @ ref)
    return X @ (U @ Vt)


def near_sets(X, k):
    D = ((X[:, None] - X[None]) ** 2).sum(-1)
    np.fill_diagonal(D, np.inf)
    return [set(r[:k]) for r in np.argsort(D, 1, kind="stable")]


def overlap(a, b, k):
    return np.array([len(x & y) / k for x, y in zip(a, b)])


def clusters(X):
    from scipy.cluster.hierarchy import fcluster, linkage
    return fcluster(linkage(X, "average"), max(2, round(len(X) / 4)), "maxclust")


def together(layouts):
    n = len(layouts[0])
    C = np.zeros((n, n))
    for X in layouts:
        c = clusters(X)
        C += c[:, None] == c[None]
    return C / len(layouts)


def candidate_groups(C):
    from scipy.cluster.hierarchy import fcluster, linkage
    from scipy.spatial.distance import squareform
    D = 1 - C
    np.fill_diagonal(D, 0)
    lab = fcluster(linkage(squareform(D, checks=False), "average"), 0.4, "distance")
    return [np.flatnonzero(lab == g) for g in np.unique(lab) if (lab == g).sum() >= 2]


def kept(layouts, g):
    return float(np.mean([len(set(clusters(X)[g])) == 1 for X in layouts]))


def inner(S, g):
    return float(np.mean([S[a, b] for i, a in enumerate(g) for b in g[i + 1:]]))


def shuffled(V, rng):
    """The same numbers dealt out to the wrong shows: what the method finds when there is nothing to find."""
    return np.stack([rng.permutation(c) for c in V.T], 1)


def analyse(ids, V, sim, layer_pct, second_pct, own_layer):
    n = len(ids)
    k = min(K, n - 1)
    S = sim(V)
    P = percentiles(S)
    runs = {d: [umap_layout(S, d, s) for s in SEEDS] for d in (3, 2)}
    out = {}
    truth = [set(r[:k]) for r in np.argsort(-(S - 2 * np.eye(n)), 1, kind="stable")]

    # which picture to show: the seed that agrees most with the others
    for d in (3, 2):
        sets = [near_sets(X, k) for X in runs[d]]
        A = np.array([[overlap(a, b, k) for b in sets] for a in sets])          # seeds x seeds x shows
        off = ~np.eye(len(sets), dtype=bool)
        best = int(A.mean((1, 2)).argmax())
        suffix = "" if d == 3 else "2"
        out["stability" + suffix] = A[off].mean(0)
        out["faithful" + suffix] = overlap(sets[best], truth, k)
        out[f"umap{d}_seed"] = SEEDS[best]
        out[f"umap{d}"] = unit(runs[d][best])
        X, share = pca_layout(V, d)
        out[f"pca{d}"] = unit(X)
        out[f"pca{d}_share"] = share
        out["faithful_pca" + suffix] = overlap(near_sets(X, k), truth, k)

    # The same method on shuffled vectors. This comes first because it sets the bar: UMAP finds groups that
    # survive every seed in pure noise too, so a real group must also be closer than the ones found there.
    rng, base_groups, base_stab, base_sim = np.random.default_rng(1), [], {3: [], 2: []}, []
    for _ in range(8):
        Z = shuffled(V, rng)
        Z = sim(Z if sim is feeling_sim else Z / np.linalg.norm(Z, axis=1, keepdims=True))
        for d in (2, 3):         # 3D last: the groups below are looked for in 3D
            rs = [umap_layout(Z, d, s) for s in SEEDS[:10]]
            sets = [near_sets(X, k) for X in rs]
            base_stab[d].append(np.mean([overlap(a, b, k).mean() for i, a in enumerate(sets) for b in sets[i + 1:]]))
        found = [g for g in candidate_groups(together(rs)) if kept(rs, g) >= KEPT]
        base_groups.append(len(found))
        base_sim += [inner(Z, g) for g in found]
    bar = float(np.quantile(base_sim, 0.95)) if base_sim else 0.0
    out["shuffled"] = dict(stability=float(np.mean(base_stab[3])), stability2=float(np.mean(base_stab[2])), groups_kept_in_seeds=float(np.mean(base_groups)), sim_bar=bar,
                           note="Same method, same numbers dealt to the wrong shows. Seed stability at this level means nothing.")

    # groups: do they survive other seeds, and a roster with a quarter of the shows taken out?
    rng = np.random.default_rng(0)
    drops = []
    for s in SEEDS:
        keep = np.sort(rng.choice(n, n - max(1, n // 4), replace=False))
        drops.append((keep, clusters(umap_layout(S[np.ix_(keep, keep)], 3, s))))
    groups = []
    for g in candidate_groups(together(runs[3])):
        hits = []
        for keep, c in drops:
            m = np.isin(keep, g)
            if m.sum() >= 2:
                hits.append(len(set(c[m])) == 1)
        pairs = [(a, b) for i, a in enumerate(g) for b in g[i + 1:]]
        mean = lambda M: float(np.mean([M[a, b] for a, b in pairs]))
        by_layer = {l: mean(p) for l, p in layer_pct.items()}
        top = max(by_layer, key=by_layer.get) if by_layer else None
        seeds_kept, drop_kept = kept(runs[3], g), float(np.mean(hits)) if hits else 0.0
        second = mean(second_pct) if second_pct is not None else None
        close = mean(P)
        beats = bool(mean(S) > bar)
        groups.append(dict(
            ids=[ids[i] for i in g], kept_in_seeds=seeds_kept, kept_when_shows_removed=drop_kept,
            closeness=close, closeness_second_model=second, sim=mean(S), beats_shuffled=beats,
            shared_layer=own_layer or (top if top and by_layer[top] >= CLOSE else None), layer_closeness=by_layer,
            stable=bool(beats and seeds_kept >= KEPT and drop_kept >= KEPT and close >= CLOSE and (second is None or second >= CLOSE))))
    groups.sort(key=lambda g: (-g["stable"], -g["kept_in_seeds"], -g["closeness"]))
    out["groups"] = groups

    neigh = {}
    for i, a in enumerate(ids):
        rows = []
        for j in np.argsort(-S[i], kind="stable"):
            if j == i or len(rows) == 6:
                continue
            by = {l: float(p[i, j]) for l, p in layer_pct.items()}
            top = max(by, key=by.get) if by else None
            if own_layer:
                shared = own_layer if P[i, j] >= CLOSE else None
            else:
                shared = top if top and by[top] >= CLOSE else None
            row = dict(id=ids[j], sim=float(S[i, j]), pct=float(P[i, j]), shared_layer=shared, layers=by)
            if second_pct is not None:
                row["second_model_pct"] = float(second_pct[i, j])
            rows.append(row)
        neigh[a] = rows
    out["neighbours"] = neigh
    return out, S


# ---------- data ----------
def read(folder, kind):
    return {r.get("id") or r.get("show"): r for r in (json.load(open(f)) for f in sorted(glob.glob(os.path.join(folder, kind, "*.json"))))}


def leaks(show):
    """Titles, makers, platforms and studios must not be in the embedded text: the map would group by vocabulary."""
    text = " ".join((show.get("layer_texts") or {}).values())
    names = [show["title"], show.get("platform"), *(show.get("studios") or []), *[p["name"] for p in show.get("people") or []]]
    return [x for x in names if x and re.search(r"\b" + re.escape(x) + r"\b", text)]


def feeling_vector(f):
    """Mean over the scored periods. A show whose mix changes sits between its periods."""
    rows = []
    for p in f.get("periods") or []:
        got = [(p.get("elements") or {}).get(e, {}).get("score") for e in ELEMENTS]
        if all(x is not None for x in got):
            rows.append(got)
    return np.mean(rows, 0) if rows else None


def same_slate(ids, S, shows):
    """Do neighbours share a platform more than chance? Could be the slates, could be who wrote the texts."""
    lab = np.array([re.sub(r" Max$", "", shows[i]["platform"]) for i in ids])
    k = min(K, len(ids) - 1)
    near = np.argsort(-(S - 2 * np.eye(len(S))), 1, kind="stable")[:, :k]
    score = lambda l: float((l[near] == l[:, None]).mean())
    rng = np.random.default_rng(0)
    null = [score(rng.permutation(lab)) for _ in range(5000)]
    return dict(share=score(lab), chance=float(np.mean(null)), p=float((1 + sum(x >= score(lab) for x in null)) / 5001))


def crossings(ids, pct):
    """Pairs far apart as a whole but close in one layer, according to both models. Often the interesting part."""
    rows = []
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            for l in LAYERS:
                here, whole = min(p[l][i, j] for p in pct), max(p["whole"][i, j] for p in pct)
                if here >= 0.9 and whole <= 0.5:
                    rows.append(dict(ids=[ids[i], ids[j]], layer=l, pct=here, whole_pct=whole))
    return sorted(rows, key=lambda r: r["whole_pct"] - r["pct"])


def tidy(x):
    if isinstance(x, dict):
        return {k: tidy(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)):
        return [tidy(v) for v in x]
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (float, np.floating)):
        return round(float(x), 3)
    return int(x) if isinstance(x, np.integer) else x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(ROOT, "data"))
    ap.add_argument("--out", default=os.path.join(ROOT, "public", "data", "layouts.json"))
    args = ap.parse_args()
    shows, feelings = read(args.data, "shows"), read(args.data, "feelings")
    ids = [i for i, s in sorted(shows.items()) if all((s.get("layer_texts") or {}).get(l) for l in LAYERS)]
    skipped = sorted(set(shows) - set(ids))
    if len(ids) < 8:
        sys.exit(f"Only {len(ids)} shows have all five layer_texts in {args.data}. Need at least 8 to draw a map.")
    leak = {i: l for i in ids if (l := leaks(shows[i]))}
    for i, l in leak.items():
        print(f"warning: the text of {i} names {l}")

    vec, cut = [], []
    for spec in MODELS:
        e = Embedder(spec)
        v = {l: np.stack([e(shows[i]["layer_texts"][l]) for i in ids]) for l in LAYERS}
        v["whole"] = np.stack([e(" ".join(shows[i]["layer_texts"][l].strip() for l in LAYERS)) for i in ids])
        vec.append(v)
        cut.append(e.cut)
    pct = [{s: percentiles(cosine(v[s])) for s in v} for v in vec]
    layer_pct = {l: pct[0][l] for l in LAYERS}

    spaces, checks = {}, {}
    jobs = {s: (ids, vec[0][s], cosine, layer_pct, pct[1][s], None if s == "whole" else s) for s in ["whole", *LAYERS]}
    fids = [i for i in ids if i in feelings and feeling_vector(feelings[i]) is not None]
    if len(fids) >= 8:
        F = np.stack([feeling_vector(feelings[i]) for i in fids])
        sub = [ids.index(i) for i in fids]
        jobs["feeling"] = (fids, F, feeling_sim, {l: p[np.ix_(sub, sub)] for l, p in layer_pct.items()}, None, "feeling")
    # one process per space; every random step is seeded inside, so the order they finish in changes nothing
    with ProcessPoolExecutor(min(len(jobs), os.cpu_count() or 1), mp_context=get_context("spawn")) as pool:
        for s, (sp, S) in zip(jobs, pool.map(analyse, *zip(*jobs.values()))):
            spaces[s], checks[s] = sp, same_slate(jobs[s][0], S, shows)
            sp["ids"] = jobs[s][0]
    if "feeling" in spaces:
        for a, rows in spaces["feeling"]["neighbours"].items():
            x = F[fids.index(a)]
            for r in rows:      # closeness by feeling in words: elements strong in both
                y = F[fids.index(r["id"])]
                r["shared_elements"] = [ELEMENTS[e] for e in np.argsort(-np.minimum(x, y), kind="stable")[:3] if min(x[e], y[e]) >= 1.5]

    # one orientation for everything, then key by show id
    ref = {d: dict(zip(ids, spaces["whole"][f"umap{d}"])) for d in (2, 3)}
    for sp in spaces.values():
        sid = sp.pop("ids")
        for d in (2, 3):
            R = np.stack([ref[d][i] for i in sid])
            for kind in ("umap", "pca"):
                sp[f"{kind}{d}"] = dict(zip(sid, turn_to(sp[f"{kind}{d}"], R)))
        for key in ("stability", "stability2", "faithful", "faithful2", "faithful_pca", "faithful_pca2"):
            sp[key] = dict(zip(sid, sp[key]))

    out = dict(
        model=MODELS[0]["id"], model_revision=MODELS[0]["revision"], second_model=MODELS[1]["id"],
        second_model_revision=MODELS[1]["revision"], seeds=SEEDS,
        params=dict(k=K, umap_neighbours=UMAP_NEIGHBOURS, min_dist=0.3, init="random", kept=KEPT, close=CLOSE),
        evidence=dict(tag="calculated", method="Embeddings of layer_texts by the model named here; neighbours by cosine on the full "
                      "vectors (feeling: distance between ten 0-3 scores); UMAP and PCA only for the picture; 30 random starts."),
        shows=ids, skipped=skipped, no_feelings=[i for i in ids if i not in fids], texts_cut=cut[0], name_leaks=leak,
        same_slate=checks, crossings=crossings(ids, pct), spaces=spaces)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(tidy(out), f, separators=(",", ":"), sort_keys=True)
        f.write("\n")
    print(f"{len(ids)} shows, skipped {skipped}, no feelings {out['no_feelings']}, texts cut {cut}")
    for c in out["crossings"]:
        print(f"  close in {c['layer']} ({c['pct']:.2f}), far as a whole ({c['whole_pct']:.2f}): {' + '.join(c['ids'])}")
    for s, sp in spaces.items():
        print(f"\n{s}: stability {np.mean(list(sp['stability'].values())):.2f} (shuffled {sp['shuffled']['stability']:.2f}), "
              f"picture keeps {np.mean(list(sp['faithful'].values())):.2f} of true neighbours (PCA {np.mean(list(sp['faithful_pca'].values())):.2f}), "
              f"same slate {checks[s]['share']:.2f} vs {checks[s]['chance']:.2f} p={checks[s]['p']:.3f}, "
              f"shuffled groups {sp['shuffled']['groups_kept_in_seeds']:.1f}")
        for g in sp["groups"]:
            print(f"  {'STABLE' if g['stable'] else 'shaky '} seeds {g['kept_in_seeds']:.2f} drop {g['kept_when_shows_removed']:.2f} close {g['closeness']:.2f} {'' if g['beats_shuffled'] else 'NOT '}beats shuffled"
                  f" 2nd {g['closeness_second_model'] if g['closeness_second_model'] is None else round(g['closeness_second_model'], 2)} [{g['shared_layer']}] {', '.join(g['ids'])}")


if __name__ == "__main__":
    main()
