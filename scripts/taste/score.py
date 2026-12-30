"""Which way of describing shows puts pairs that belong together closest? Every way is scored on the same shows and the same pairs.

    scripts/embed/.venv/bin/python scripts/taste/score.py                        the ways we already have, on all shows they cover
    scripts/embed/.venv/bin/python scripts/taste/score.py --trial NAME=file.npz  a new one, on the 150 trial shows (data/taste/pairs.json: trial)

file.npz holds ids (Wikipedia addresses) and either V (shows x dims) or one array per layer, V_hook, V_genre, … each shows x dims. With layers,
every layer is scored alone and all together (average of the layers' cosines). --save writes the table into data/taste/scores.json.

For a pair a, b: how many of the other shows sit closer to a than b does (0 = b is the closest, 0.5 = chance), leaving out a's other relations.
  place          the average of that over pairs, both ways round, every maker counting the same
  same genre     the same among shows that share a genre with a: what a way adds beyond the genre label
  top 5%         share of pairs where b is among the closest 5%
The range in brackets is 90% from redrawing whole makers (or pairs, for sequels and critics). Overlapping ranges do not separate two ways;
"against" gives the range of the difference from the first way listed, which is the fairer comparison.
"""
import argparse, collections, json, math, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "axes"), os.path.join(HERE, "..", "clusters")]
import pairs as P
GENRE = 0.6                       # as in src/core/taste-maths.js


def unit(X): return X / np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-9)
def centred(X): return unit(unit(X.astype(np.float32)) - unit(X.astype(np.float32)).mean(0))


def genre_rows(R, ids):
    strip = lambda g: re.sub(r" (?:(?:television|tv) )?(?:series|drama)$", "", str(g).lower()).strip()
    sets = [{strip(g) for g in (R[u].get("genres") or [])} for u in ids]
    n = collections.Counter(g for s in sets for g in s); at = {g: i for i, g in enumerate(sorted(n))}
    G = np.zeros((len(ids), max(1, len(at))), np.float32)
    for i, s in enumerate(sets):
        for g in s: G[i, at[g]] = math.log(len(ids) / n[g]) + 1e-6
    return unit(G)


def known(R, long):
    """The ways we already have: {name: (ids, vectors)}."""
    m = np.load(os.path.join(HERE, "..", "twists", "model.npz")); S = json.loads(str(m["meta"]))["shows"]
    by = {(x["title"], (x.get("first_release") or "")[:4]): u for u, x in R.items()}
    rows = [(by.get((s["title"], str(s["year"]))), i) for i, s in enumerate(S)]; seen = set()
    rows = [(u, i) for u, i in rows if u and not (u in seen or seen.add(u))]; at = [i for _, i in rows]; ids = [u for u, _ in rows]
    out = {"35 masked words": (ids, unit(np.concatenate([centred(m["V_" + k][at]) for k in ("minilm", "bge-small", "mpnet")], 1)))}
    if long:
        import roster, vectors
        def text(x):
            t = roster.YEARS.sub("some time", roster.BRANDS.sub("Something", roster.story(P.words(x), x["title"])))
            return " ".join(re.sub(r"(?<![.!?] )(?<!^)\b[A-Z][\w'’-]+(?: [A-Z][\w'’-]+)*", "someone", t).split()[:120]) or "nothing"
        out["whole synopsis, names out"] = (ids, centred(vectors.embed("minilm", [text(R[u]) for u in ids], roster.MODEL_DIR, 4)))
    return out


def read(path):
    z = np.load(path); ids = [str(x) for x in z["ids"]]
    if "V" in z: return {"": (ids, centred(z["V"]))}
    L = {k[2:]: centred(z[k]) for k in z.files if k.startswith("V_")}
    # joined unit rows: their cosine is the average of the layers' cosines
    return {" all layers": (ids, np.concatenate(list(L.values()), 1) / math.sqrt(len(L))), **{" " + k: (ids, v) for k, v in L.items()}}


def main():
    a = argparse.ArgumentParser(); a.add_argument("files", nargs="*"); a.add_argument("--trial", action="store_true"); a.add_argument("--long", action="store_true"); a.add_argument("--save", action="store_true"); a = a.parse_args()
    R = P.shows(); D = json.load(open("data/taste/pairs.json")); ways = known(R, a.long or a.trial)
    for f in a.files:
        name, path = f.split("=", 1)
        for k, v in read(path).items(): ways[name + k] = v
    ids = set.intersection(*(set(i) for i, _ in ways.values()))
    if a.trial: ids &= set(D["trial"])
    ids = sorted(ids); at = {u: i for i, u in enumerate(ids)}; n = len(ids)
    G = genre_rows(R, ids); GG = G @ G.T; rng = np.random.default_rng(0)
    sims = {"genre labels alone": GG + 1e-5 * rng.random((n, n))}
    for k, (i, V) in ways.items():
        w = {u: j for j, u in enumerate(i)}; X = V[[w[u] for u in ids]]
        sims[k] = X @ X.T; sims[k + " + genre"] = sims[k] + GENRE * GG
    rel = collections.defaultdict(set)
    for k in ("maker", "kin", "critic", "related"):
        for p in D[k]:
            if p[0] in at and p[1] in at: x, y = at[p[0]], at[p[1]]; rel[x].add(y); rel[y].add(x)
    first = next(k for k in sims if k != "genre labels alone")
    table = {}
    for kind in ("maker", "kin", "critic"):
        L = [(at[p[0]], at[p[1]], p[2] if len(p) > 2 else j) for j, p in enumerate(D[kind]) if p[0] in at and p[1] in at]
        L += [(y, x, g) for x, y, g in L]
        if len(L) < 20: continue
        groups = sorted({g for *_, g in L}); gi = {g: i for i, g in enumerate(groups)}; g = np.array([gi[p[2]] for p in L]); size = np.bincount(g); draws = rng.integers(0, len(groups), (1000, len(groups)))
        def per_group(v):
            ok = ~np.isnan(v); c = np.bincount(g[ok], minlength=len(groups)); s = np.bincount(g[ok], v[ok], len(groups))
            return np.where(c > 0, s / np.maximum(c, 1), np.nan)
        got = {}
        for name, M in sims.items():
            place, same = [], []
            for x, y, _ in L:
                keep = np.ones(n, bool); keep[[x, y, *rel[x]]] = False; closer = M[x] > M[x, y]
                place.append(closer[keep].mean()); k2 = keep & (GG[x] > 0); same.append(closer[k2].mean() if k2.sum() >= 5 and GG[x, y] > 0 else np.nan)
            got[name] = [per_group(np.array(v, float)) for v in (place, same, [float(p <= .05) for p in place])]
        table[kind] = {}
        print(f"\n{kind}: {len(L) // 2} pairs in {len(groups)} groups, {n} shows")
        for name, V in got.items():
            r = {}
            for lab, v, base in zip(("place", "same_genre", "top_5pc"), V, got[first]):
                b = np.nanmean(v[draws], 1); d = np.nanmean((v - base)[draws], 1)
                r[lab] = dict(value=round(float(np.nanmean(v)), 3), range=[round(float(q), 3) for q in np.nanquantile(b, (.05, .95))], against=[round(float(q), 3) for q in np.nanquantile(d, (.05, .95))])
            table[kind][name] = r
            print(f"  {name:38s}" + "  ".join(f"{lab} {q['value']:.3f} [{q['range'][0]:.2f} {q['range'][1]:.2f}] against [{q['against'][0]:+.2f} {q['against'][1]:+.2f}]" for lab, q in r.items()))
    if a.save:
        f = "data/taste/scores.json"; old = json.load(open(f)) if os.path.exists(f) else {}
        old["evidence"] = dict(tag="calculated", method=" ".join(__doc__.split("For a pair a, b: ")[1].split())); old["pairs"] = "data/taste/pairs.json; no person's marks"
        old["trial" if a.trial else "all"] = dict(shows=n, compared_with=first, table=table); json.dump(old, open(f, "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__": main()
