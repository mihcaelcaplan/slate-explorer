"""Finds clusters in the corpus without looking at titles, platforms or our own labels, then tests them.

Reads   data/corpus/*/*.json, data/shows, data/seasons, data/feelings, data/clusters/names.json
Writes  public/data/clusters.json
Rerun   npm run clusters        README.md here says what each number means.
"""
import collections, glob, hashlib, json, os, re, time, warnings
os.environ.setdefault("OMP_NUM_THREADS", "1")
warnings.filterwarnings("ignore")
import numpy as np
from joblib import Parallel, delayed
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
import mask, vectors

ROOT = os.path.abspath(os.path.join(vectors.HERE, "..", ".."))
MODEL_DIR = os.path.join(ROOT, "scripts", "embed", ".models")
ELEMENTS = ["warmth", "amusement", "wonder", "hope", "longing", "grief", "shame", "anger", "dread", "tension"]
DIMS, SWEEP = 25, [3, 4, 5, 6, 7, 8, 10, 12]
# A cluster holds if it is found again (Jaccard overlap) at these levels, sits in at least five worlds' worth of shows,
# and the second model agrees more than "both know which show this is" can explain.
RESEED, SECOND, DROP, WORLDS = 0.6, 0.5, 0.5, 5
NAMED = re.compile(r"\b(warm|tender|affection|laugh|joke|amus|awe|wonder|marvel|hope|optimis|long(?:s|ed|ing) for|yearn|miss(?:es|ed) (?:him|her|them)|griev|grief|mourn|heartbr|asham|shame|guilt|humiliat|embarrass|anger|angr|furious|enrag|rage|dread|terrif|horrifi|afraid|fear|scared|tense|tension|anxi|panic|nervous|happy|joy|sad|upset|devastat|distraught|lonel|jealous|disgust|regret|love)", re.I)


def load():
    P, world, pages, cover, licence = [], {}, {}, {}, {}
    for f in sorted(glob.glob(os.path.join(ROOT, "data/corpus/*/*.json"))):
        d = json.load(open(f)); sid = d["show"]
        world[sid] = json.load(open(os.path.join(ROOT, f"data/shows/{sid}.json"))).get("world") or sid
        cover.setdefault(sid, {})[d["source"]] = d["coverage"]; licence[d["source"]] = d["licence"]
        for p in d["passages"]:
            P.append(dict(p, show=sid, source=d["source"], url=d["pages"][p["page"]]["url"]))
    return P, world, cover, licence


def cached_ner(texts):
    path = os.path.join(vectors.HERE, ".cache", "ner.json")
    store = json.load(open(path)) if os.path.exists(path) else {}
    key = lambda t: hashlib.sha1((mask.NER["revision"] + t).encode()).hexdigest()
    todo = [t for t in dict.fromkeys(texts) if key(t) not in store]
    if todo:
        for t, h in zip(todo, mask.ner(todo, MODEL_DIR)): store[key(t)] = h
        os.makedirs(os.path.dirname(path), exist_ok=True)
        json.dump(store, open(path, "w"))
    return [{int(k): v for k, v in store[key(t)].items()} for t in texts]


norm = lambda X: X / np.maximum(1e-9, np.linalg.norm(X, axis=1, keepdims=True))
def reduce(X, dims=DIMS):
    return norm(PCA(dims, random_state=0).fit_transform(norm(X - X.mean(0))))
def centred(X, l):
    X = X - X.mean(0)
    for g in np.unique(l): X[l == g] -= X[l == g].mean(0)
    return X
def label(X, k, seed, tries=3): return KMeans(k, n_init=tries, random_state=seed).fit_predict(X)
def jaccard(a, b, k, keep=None):
    keep = np.ones(len(a), bool) if keep is None else keep
    return np.array([max((((a == c) & (b == j) & keep).sum() / max(1, (((a == c) | (b == j)) & keep).sum())) for j in np.unique(b[keep])) for c in range(k)])
def spread(a, k, worlds):
    return np.array([1 / sum((v / max(1, (a == c).sum())) ** 2 for v in collections.Counter(worlds[a == c]).values()) for c in range(k)])


def trial(X0, X1, k, shows, worlds):
    """Cluster with the first model, then try to break every cluster."""
    A, B = reduce(X0), reduce(X1)
    a = label(A, k, 0, 20)
    again = np.mean([jaccard(a, label(A, k, s), k) for s in range(1, 11)], 0)
    others = [label(B, k, s, 5) for s in range(3)]
    second = np.mean([jaccard(a, b, k) for b in others], 0)
    rng, ids = np.random.default_rng(0), np.unique(shows)
    # Same second reading, dealt to other passages of the same show: what is left is "both know the show".
    known = []
    for _ in range(40):
        p = np.arange(len(a))
        for s in ids: p[shows == s] = rng.permutation(p[shows == s])
        known.append(jaccard(a, others[0][p], k))
    known = np.quantile(known, 0.95, axis=0)
    drop = []
    for s in range(12):
        keep = ~np.isin(shows, rng.choice(ids, len(ids) // 4, replace=False))
        b = np.full(len(a), -1); b[keep] = label(reduce(X0[keep]), k, s)
        drop.append(jaccard(a, b, k, keep))
    drop, wide = np.mean(drop, 0), spread(a, k, worlds)
    holds = (again >= RESEED) & (second >= SECOND) & (second > known) & (drop >= DROP) & (wide >= WORLDS)
    return dict(k=k, labels=a, reseed=again, second=second, show_only=known, drop=drop, worlds=wide, holds=holds,
                covers=float(np.isin(a, np.flatnonzero(holds)).mean()))


def choose(trials):
    """Most passages in clusters that hold, then the finer cut. Written down after a first look at cuts into 4 and 8,
    so it is not blind; the sweep is saved so the choice can be argued with, and shuffled data goes through it too."""
    return max(trials, key=lambda t: (round(t["covers"], 2), t["k"]))


def shuffled_run(X0, X1, shows, worlds, seed):
    """Same numbers, dealt out column by column, the same way in both models; then the same search and the same choice."""
    rng = np.random.default_rng(seed)
    n = len(X0)
    q = [rng.permutation(n) for _ in range(X0.shape[1])]
    Z0 = np.stack([X0[q[j], j] for j in range(X0.shape[1])], 1); Z1 = np.stack([X1[q[j], j] for j in range(X1.shape[1])], 1)
    best = choose([trial(Z0, Z1, k, shows, worlds) for k in SWEEP[:6]])
    return dict(holds=int(best["holds"].sum()), covers=best["covers"])


def ladder_step(name, X, shows, worlds):
    X = norm(X - X.mean(0))
    m = X.mean(0)
    by = sum((shows == s).sum() * ((X[shows == s].mean(0) - m) ** 2).sum() for s in np.unique(shows)) / ((X - m) ** 2).sum()
    S = X @ X.T; np.fill_diagonal(S, -9)
    near = np.argsort(-S, 1)[:, :10]
    return dict(step=name, show_explains=float(by), same_world=float((worlds[near] == worlds[:, None]).mean()))


def words_of(texts, a, k, shows):
    """Words far more common inside the cluster than outside, used by at least five shows there. Log odds over its error."""
    skip = set("someth someone somewhere group and the that his her him she he they them their its who whom with for from but not are was were has have had been being will would could can while when after before which what this these those there then than into onto about also other another".split())
    bags = [{mask.stem(w.group()): w.group().lower() for w in mask.WORD.finditer(t) if len(w.group()) > 2} for t in texts]
    forms = collections.defaultdict(collections.Counter)
    for b in bags:
        for s, w in b.items(): forms[s][w] += 1
    df = collections.Counter(s for b in bags for s in b)
    out = []
    for c in range(k):
        i = np.flatnonzero(a == c); n, m = len(i), len(a) - len(i)
        cc = collections.Counter(s for x in i for s in bags[x]); where = collections.defaultdict(set)
        for x in i:
            for s in bags[x]: where[s].add(shows[x])
        z = {}
        for s, x in cc.items():
            if s in skip or len(where[s]) < 5: continue
            y = df[s] - x
            z[s] = (np.log((x + .5) / (n - x + .5)) - np.log((y + .5) / (m - y + .5))) / np.sqrt(1 / (x + .5) + 1 / (y + .5))
        out.append([forms[s].most_common(1)[0][0] for s in sorted(z, key=z.get, reverse=True)[:14]])
    return out


def own_examples(texts, own):
    n = collections.Counter(w.lower() for t in texts for w in mask.WORD.findall(t) if mask.stem(w) in own)
    seen, out = set(), []
    for w, _ in n.most_common():
        if own[mask.stem(w)] not in seen: seen.add(own[mask.stem(w)]); out.append(w)     # one per world
    return out


def rank(x):
    from scipy.stats import rankdata
    r = np.apply_along_axis(rankdata, 0, x); r = r - r.mean(0)
    return r / np.maximum(1e-9, np.linalg.norm(r, axis=0))


def against_feelings(share, ids, k):
    """Do shows with more of a cluster score higher on an element? Shows are the units; p allows for looking at every pair."""
    F = []
    for s in ids:
        ps = json.load(open(os.path.join(ROOT, f"data/feelings/{s}.json")))["periods"]
        F.append(np.mean([[p["elements"][e]["score"] for e in ELEMENTS] for p in ps], 0))
    F, X = np.array(F, float), np.array([share[s] for s in ids])
    R = rank(X).T @ rank(F)
    rng = np.random.default_rng(0)
    perm = [rng.permutation(len(ids)) for _ in range(4000)]
    top = np.array([np.abs(rank(X).T @ rank(F)[p]).max() for p in perm])
    gap = lambda M: np.sqrt(((M[:, None] - M[None]) ** 2).sum(-1))
    iu = np.triu_indices(len(ids), 1); dx, df = gap(X), gap(F)
    corr = lambda p: float(np.corrcoef(rank(dx[iu][:, None])[:, 0], rank(df[np.ix_(p, p)][iu][:, None])[:, 0])[0, 1])
    whole = corr(np.arange(len(ids))); null = [corr(p) for p in perm[:1000]]
    return dict(elements=ELEMENTS, rho=R, p=np.array([[(1 + (top >= abs(r)).sum()) / 4001 for r in row] for row in R]),
                whole_r=whole, whole_p=(1 + sum(x >= whole for x in null)) / 1001, shows=len(ids))


def tidy(x):
    if isinstance(x, dict): return {str(k): tidy(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)): return [tidy(v) for v in x]
    if isinstance(x, (bool, np.bool_)): return bool(x)
    if isinstance(x, (float, np.floating)): return round(float(x), 3)
    return int(x) if isinstance(x, np.integer) else str(x) if isinstance(x, np.str_) else x


def main():
    t0 = time.time(); say = lambda m: print(f"{time.time() - t0:5.0f}s  {m}", flush=True)
    P, world, cover, licence = load()
    raw = [p["text"] for p in P]; shows = np.array([p["show"] for p in P]); worlds = np.array([world[s] for s in shows])
    names = mask.mask_names(raw, shows, cached_ner(raw))
    own = mask.own_words(names, worlds); words = mask.mask_words(names, own)
    say(f"{len(P)} passages from {len(set(shows))} shows; masked names and {len(own)} words that belong to one world")
    main_two, extra = list(vectors.MODELS)[:2], list(vectors.MODELS)[2:]
    V = {m: vectors.embed(m, words, MODEL_DIR, 4) for m in vectors.MODELS}
    first = {"raw": vectors.embed(main_two[0], raw, MODEL_DIR, 4), "names": vectors.embed(main_two[0], names, MODEL_DIR, 4)}
    say("passages embedded")
    X0, X1 = V[main_two[0]], V[main_two[1]]

    jobs = [delayed(trial)(X0, X1, k, shows, worlds) for k in SWEEP] \
        + [delayed(trial)(centred(X0, shows), centred(X1, shows), k, shows, worlds) for k in SWEEP] \
        + [delayed(shuffled_run)(X0, X1, shows, worlds, s) for s in range(6)]
    done = Parallel(os.cpu_count())(jobs)
    plain, bare, noise = done[:len(SWEEP)], done[len(SWEEP):2 * len(SWEEP)], done[2 * len(SWEEP):]
    best = choose(plain); a, k = best["labels"], best["k"]
    say(f"chose {k} clusters; tested")
    ladder = [ladder_step("The summaries as written", first["raw"], shows, worlds), ladder_step("Names masked", first["names"], shows, worlds),
              ladder_step("Words of one show or world masked too", X0, shows, worlds), ladder_step("Each show's own average taken out", centred(X0, shows), shows, worlds)]

    # largest first, so ids do not depend on the random start
    order = np.argsort(-np.bincount(a, minlength=k)); a = np.argsort(order)[a]
    for f in ("reseed", "second", "show_only", "drop", "worlds", "holds"): best[f] = best[f][order]
    witness = {m: np.mean([jaccard(a, label(reduce(V[m]), k, s, 5), k) for s in range(3)], 0) for m in extra}
    A = reduce(X0); C = norm(np.stack([A[a == c].mean(0) for c in range(k)])); sim = A @ C.T
    two = np.sort(sim, 1); margin = two[:, -1] - two[:, -2]
    unclear = margin < 0.1
    vocab = words_of(words, a, k, shows)

    file = os.path.join(ROOT, "data/clusters/names.json")
    given = json.load(open(file))["clusters"] if os.path.exists(file) else []
    clusters = []
    for c in range(k):
        i = np.flatnonzero(a == c); i = i[np.argsort(-sim[i, c])]
        seen, typical = collections.Counter(), []
        for x in i:                       # the most typical passages, at most two from one show
            if seen[shows[x]] < 2: seen[shows[x]] += 1; typical.append(P[x]["id"])
            if len(typical) == 12: break
        core = {P[x]["id"] for x in i[:40]}
        # A name was given after reading certain passages. If those are no longer central, the name no longer applies.
        fit = next((g for g in given if len(core & set(g["read"])) >= len(g["read"]) / 2), None)
        clusters.append(dict(id=c, size=len(i), holds=best["holds"][c], words=vocab[c], typical=typical,
                             name=fit["name"] if fit else None, summary=fit["summary"] if fit else None, name_evidence=fit["evidence"] if fit else None,
                             tests=dict(reseed=best["reseed"][c], second_model=best["second"][c], show_only=best["show_only"][c], quarter_dropped=best["drop"][c],
                                        witnesses={m: w[c] for m, w in witness.items()}, worlds=best["worlds"][c]),
                             names_a_feeling=np.mean([bool(NAMED.search(raw[x])) for x in i])))

    ids = sorted(set(shows)); mix = lambda m: np.bincount(a[m], minlength=k) / max(1, m.sum())
    share = {s: mix(shows == s) for s in ids}
    season = np.array([p["season"] for p in P])
    per_show = {}
    for s in ids:
        o = np.argsort(-share[s], kind="stable")
        per_show[s] = dict(n=(shows == s).sum(), share=share[s], lead=o[0], counter=o[1],
                           seasons={n: dict(n=((shows == s) & (season == n)).sum(), share=mix((shows == s) & (season == n))) for n in sorted(set(season[shows == s]))})
    rosters = {"apple-tv": [], "hbo": []}
    for s in ids: rosters["apple-tv" if json.load(open(os.path.join(ROOT, f"data/shows/{s}.json")))["platform"].startswith("Apple") else "hbo"].append(s)
    M = np.array([share[s] for s in ids]); isa = np.array([s in rosters["apple-tv"] for s in ids])
    real = M[isa].mean(0) - M[~isa].mean(0); rng = np.random.default_rng(0)
    null = np.array([np.abs(M[p].mean(0) - M[~p].mean(0)).max() for p in (rng.permutation(isa) for _ in range(5000))])
    slates = {r: dict(shows=l, share=np.mean([share[s] for s in l], 0), touched_by=[sum(share[s][c] >= 0.1 for s in l) for c in range(k)],
                      led_by=[sum(per_show[s]["lead"] == c for s in l) for c in range(k)]) for r, l in rosters.items()}
    slate_p = [(1 + (null >= abs(d)).sum()) / 5001 for d in real]

    import umap
    xy = umap.UMAP(n_components=2, n_neighbors=20, min_dist=0.15, metric="cosine", random_state=1, n_jobs=1).fit_transform(A)
    xy = (xy - xy.mean(0)) / np.abs(xy - xy.mean(0)).max()
    D = ((xy[:, None] - xy[None]) ** 2).sum(-1); np.fill_diagonal(D, 9e9); S = A @ A.T; np.fill_diagonal(S, -9)
    kept = np.mean([len(set(x) & set(y)) / 10 for x, y in zip(np.argsort(D, 1)[:, :10], np.argsort(-S, 1)[:, :10])])
    say("described, compared and drawn")

    small = lambda ts: [dict(k=t["k"], holds=int(t["holds"].sum()), covers=t["covers"], second_model=float(t["second"].mean())) for t in ts]
    out = dict(
        models=dict(finds=main_two[0], checks=main_two[1], witnesses=extra, ids={m: v["id"] for m, v in vectors.MODELS.items()}, names=mask.NER["id"]),
        params=dict(dims=DIMS, reseed=RESEED, second=SECOND, drop=DROP, worlds=WORLDS, own_share=mask.OWN_SHARE, own_min=mask.OWN_MIN),
        evidence=dict(tag="calculated", method=f"{len(P)} passages with names and show-only words masked, embedded with {vectors.MODELS[main_two[0]]['id']}, reduced to {DIMS} dimensions, k-means with {k} clusters."),
        corpus=dict(passages=len(P), shows=len(ids), missing=sorted(set(os.path.basename(f)[:-5] for f in glob.glob(os.path.join(ROOT, "data/shows/*.json"))) - set(ids)), coverage=cover, licence=licence),
        masked=dict(own_words=len(own), examples=own_examples(names, own)),
        ladder=ladder, chance_same_world=float(sum((worlds == w).sum() ** 2 for w in set(worlds)) / len(P) ** 2),
        sweep=small(plain), sweep_show_removed=small(bare), shuffled=noise,
        guess=dict(from_show=float(np.mean([a[i] == per_show[shows[i]]["lead"] for i in range(len(a))])), without=float(np.bincount(a).max() / len(a))),
        unclear_share=float(unclear.mean()), map_keeps=float(kept), names_a_feeling=float(np.mean([bool(NAMED.search(t)) for t in raw])),
        clusters=clusters, shows=per_show, slates=slates, slate_gap=dict(apple_minus_hbo=real, p=slate_p), feelings=against_feelings(share, ids, k),
        passages=[dict(id=p["id"], c=a[i], xy=xy[i], unclear=unclear[i], title=p["title"], url=p["url"], text=p["text"], masked=words[i]) for i, p in enumerate(P)])
    os.makedirs(os.path.join(ROOT, "public/data"), exist_ok=True)
    with open(os.path.join(ROOT, "public/data/clusters.json"), "w") as f:
        json.dump(tidy(out), f, ensure_ascii=False, separators=(",", ":")); f.write("\n")

    o = tidy({x: v for x, v in out.items() if x != "passages"})
    for l in o["ladder"]: print("  ", l)
    print("   chance", o["chance_same_world"]); print("   sweep", o["sweep"]); print("   show removed", o["sweep_show_removed"]); print("   shuffled", o["shuffled"])
    for c in o["clusters"]: print("  ", c["id"], c["size"], "HOLDS" if c["holds"] else "no", c["name"], c["tests"], c["words"], "feeling named", c["names_a_feeling"])
    print("   guess", o["guess"], "unclear", o["unclear_share"], "map keeps", o["map_keeps"], "names a feeling", o["names_a_feeling"])
    print("   slates", o["slates"], o["slate_gap"])
    f = o["feelings"]; print("   feelings whole", f["whole_r"], f["whole_p"], ELEMENTS)
    for r, p in zip(f["rho"], f["p"]): print("    ", r, p)


if __name__ == "__main__":
    main()
