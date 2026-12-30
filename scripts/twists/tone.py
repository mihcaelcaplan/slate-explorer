"""The tone half of a twist: does the child read darker, or stranger, than its parent? Writes data/twists/tone.json.

Readings come from the maps lane (data/tone, or its branch until merged): wonder and dread only, the two that passed its
tests, plus the listed comedy label, which is a plain fact and is kept apart. A change counts only where the lane is sure of
both sides (`says` high against low). Subject and tone are not told apart by these readings; that lane says so itself.
"""
import collections, json, os, subprocess
import numpy as np
import coding, pairs, pool, words

FEEL = ("wonder", "dread")


def readings():
    f = os.path.join(pool.ROOT, "data/tone/shows.json"); src = "data/tone"
    if os.path.exists(f): t = open(f).read()
    else:
        t = subprocess.run(["git", "show", "origin/lane/maps:data/tone/shows.json"], cwd=pool.ROOT, capture_output=True, text=True).stdout; src = "origin/lane/maps"
    return (json.loads(t), src) if t else ({"shows": {}}, None)


def look(T, r):
    x = T["shows"].get(r["id"]) or T["shows"].get(r["sid"]) if r["source"] == "roster" else T["shows"].get(r["id"]) or next((T["shows"][k] for k in (*r["alias"], *("pool/" + a for a in r["alias"]), r["sid"]) if k in T["shows"]), None)
    return (x or {}).get("from_opening") if x else None


def change(T, child, parent):
    """What we would say of one pair, or None when nothing can be said."""
    a, b = look(T, child), look(T, parent); out = {"comedy": "comedy now" if "comedy" in child["kinds"] and "comedy" not in parent["kinds"] else "no longer a comedy" if "comedy" in parent["kinds"] and "comedy" not in child["kinds"] else "same"}
    for f in FEEL:
        if not a or not b or f not in a or f not in b: out[f] = None; continue
        s, q = a[f]["says"], b[f]["says"]; out[f] = dict(change=round(a[f]["z"] - b[f]["z"], 2), says="cannot say" if "cannot say" in (s, q) else "more" if (s, q) == ("high", "low") else "less" if (s, q) == ("low", "high") else "same")
    return out


def main():
    T, src = readings(); d = pairs.setup(); R = d["R"]; C = {k: v[0] for k, v in coding.settled().items()}; out = dict(source=src, evidence=dict(tag="calculated", method="data/tone readings of child less parent"))
    has = [c for c in pairs.sample(d) if look(T, R[c])]; z = lambda i, f: look(T, R[i])[f]["z"]; rng = np.random.default_rng(0)
    for f in FEEL:
        K = [c for c in has if look(T, R[d["parent"][c]]) and look(T, R[d["random"][c]])]; k = np.array([z(c, f) for c in K]); p = np.array([z(d["parent"][c], f) for c in K]); q = np.array([z(d["random"][c], f) for c in K])
        same = lambda g: np.array([("comedy" in R[a]["kinds"]) == ("comedy" in R[b]["kinds"]) for a, b in g])
        says = collections.Counter(change(T, R[c], R[d["parent"][c]])[f]["says"] for c in K); sr = collections.Counter(change(T, R[c], R[d["random"][c]])[f]["says"] for c in K)
        gap = np.abs(k - q) - np.abs(k - p); flip = np.array([(gap * rng.choice([-1, 1], len(gap))).mean() for _ in range(4000)])
        e = dict(pairs=len(K), gap_to_parent=float(np.abs(k - p).mean()), gap_to_random=float(np.abs(k - q).mean()), p=float((1 + (flip >= gap.mean()).sum()) / 4001), says_against_parent=dict(says), says_against_random=dict(sr))
        # does a story move carry a tone change with it, once child and parent readings are what they are? Deal the moves out again.
        m = [(C.get(words.key(R[c]["text"], R[d["parent"][c]]["text"])), a - b) for c, a, b in zip(K, k, p)]; m = [x for x in m if x[0]]
        if m:
            l = np.array([x[0] for x in m]); v = np.array([x[1] for x in m]); ids = [i for i in np.unique(l) if (l == i).sum() >= 8]; F = lambda l: sum((l == i).sum() * (v[l == i].mean() - v.mean()) ** 2 for i in ids) / ((v - v.mean()) ** 2).sum()
            real = F(l); null = [F(rng.permutation(l)) for _ in range(2000)]; e["story_move_explains"] = dict(share=float(real), by_chance=float(np.mean(null)), p=float((1 + sum(n >= real for n in null)) / 2001), means={i: float(v[l == i].mean()) for i in ids})
        out[f] = e
    # more groups than one smooth cloud? silhouette of the best cut of the two changes, against a plain bell of the same shape
    from sklearn.cluster import KMeans; from sklearn.metrics import silhouette_score
    K = [c for c in has if look(T, R[d["parent"][c]])]; X = np.array([[z(c, f) - z(d["parent"][c], f) for f in FEEL] for c in K]); best = lambda X: max(silhouette_score(X, KMeans(k, n_init=5, random_state=0).fit_predict(X)) for k in (2, 3, 4, 5, 6))
    if len(K) > 1500: X = X[rng.permutation(len(X))[:1500]]
    null = [best(rng.multivariate_normal(X.mean(0), np.cov(X.T), len(X))) for _ in range(30)]; out["groups"] = dict(silhouette=float(best(X)), smooth_cloud=float(np.mean(null)), p=float((1 + sum(n >= best(X) for n in null)) / 31))
    pool.save("tone.json", out); print(json.dumps(pool.tidy(out, 2), indent=1))


if __name__ == "__main__": main()
