"""Does a show's parent say anything about how long the show ran, beyond plain facts? Writes data/twists/outcome.json.

Shows first released 1980 to 2021; no limited series, animation, children's shows, or shows still on their first season.
Outcome: three seasons or more. Expected: the share among other shows of the same network and five years (pulled towards the
period's share where few). Everything is scored on shows held out of the fit, and against a RANDOM earlier show as parent.
A second yardstick adds genre, because a parent mostly shares its child's genre and genre alone may carry the result.
"""
import collections, json, sys
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.decomposition import PCA
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold
import coding, pairs, pool, tests, words

FROM, TO, LONG, PULL = 1980, 2021, 3, 8


def expected(y, *keys):
    """Share of long runs among the others with the same key, each level pulled towards the one before by PULL shows."""
    n = len(y); e = np.full(n, y.mean())
    for k in keys:
        s, m = collections.Counter(), collections.Counter(k)
        for a, b in zip(k, y): s[a] += b
        e = np.array([(s[a] - b + PULL * q) / (m[a] - 1 + PULL) for a, b, q in zip(k, y, e)])
    return e


def auc(y, X, seed=0, reps=5):
    """Held-out: chance that a show that ran long is scored above one that did not."""
    X = np.asarray(X, float).reshape(len(y), -1); X = (X - X.mean(0)) / np.maximum(1e-9, X.std(0)); out = []
    for r in range(reps):
        p = np.zeros(len(y))
        for a, b in StratifiedKFold(10, shuffle=True, random_state=seed + r).split(X, y): p[b] = LogisticRegression(C=1.0).fit(X[a], y[a]).decision_function(X[b])
        out.append(roc_auc_score(y, p))
    return float(np.mean(out))


def gain(y, base, X, rounds=100):
    """What X adds to the plain facts, held out, against the same X dealt out again among the shows."""
    X = np.asarray(X, float).reshape(len(y), -1); rng = np.random.default_rng(0); b0 = auc(y, base); real = auc(y, np.c_[base, X]) - b0
    null = [auc(y, np.c_[base, X[rng.permutation(len(y))]], reps=1) - b0 for _ in range(rounds)]
    return dict(facts=b0, with_it=b0 + real, adds=real, by_chance_95=float(np.quantile(null, .95)), p=float((1 + sum(n >= real for n in null)) / (rounds + 1)))


def groups(y, e, lab, order=None):
    """Observed against expected share per group, with a p from shuffling the group labels within thirds of the expected share."""
    rng = np.random.default_rng(1); lab = np.array(lab); st = np.digitize(e, np.quantile(e, [1 / 3, 2 / 3])); d = y - e; out = {}
    nulls = [];
    for _ in range(2000):
        q = lab.copy()
        for s in range(3): i = np.flatnonzero(st == s); q[i] = lab[rng.permutation(i)]
        nulls.append(q)
    names = order or sorted(set(lab.tolist()))
    stat = lambda l: np.array([d[l == g].mean() if (l == g).any() else 0 for g in names]); real = stat(lab); N = np.array([stat(q) for q in nulls]); sd = N.std(0) + 1e-9; top = (np.abs(N - N.mean(0)) / sd).max(1)
    for i, g in enumerate(names):
        m = lab == g
        if m.any(): out[g] = dict(shows=int(m.sum()), ran_long=float(y[m].mean()), expected=float(e[m].mean()), p=float((1 + (np.abs(N[:, i] - N[:, i].mean()) >= abs(real[i] - N[:, i].mean())).sum()) / 2001), p_all_groups=float((1 + (top >= abs(real[i] - N[:, i].mean()) / sd[i]).sum()) / 2001))
    return out


def main():
    d = pairs.setup(); R, B, S = d["R"], d["B"], d["F"][pairs.CHOSEN]; n = len(R)
    seasons = np.array([r["seasons"] or 0 for r in R]); ok = np.array([bool(r["seasons"]) and FROM <= r["year"] <= TO and not (r["limited"] or r["animated"] or r["childrens"] or (r["running"] and r["seasons"] < LONG)) and B[i].sum() >= pairs.LEAST for i, r in enumerate(R)])
    I = np.flatnonzero(ok); y = (seasons[I] >= LONG).astype(float); net = [R[i]["owner"] for i in I]; per = [R[i]["year"] // 5 for i in I]; kind = [tests.main_kind(R[i]) for i in I]
    e = expected(y, per, list(zip(net, per))); g = expected(y, per, list(zip(net, per)), list(zip(kind, [p // 2 for p in per])))
    logit = lambda p: np.log(np.clip(p, .02, .98) / (1 - np.clip(p, .02, .98))); base, base2 = logit(e), np.c_[logit(e), logit(g)]
    # how each show itself did against its own expectation: what a parent hands down, if anything
    H = np.array([bool(r["seasons"]) and not r["limited"] for r in R]); hy = (seasons >= LONG).astype(float); per_all = [r["year"] // 5 for r in R]; own_e = np.full(n, np.nan); h = np.flatnonzero(H)
    own_e[h] = expected(hy[h], [per_all[i] for i in h], [(R[i]["owner"], per_all[i]) for i in h]); left = np.where(H, hy - np.nan_to_num(own_e), 0.0)
    first = np.array([int(np.argmax(S[i])) for i in range(n)]); rng = np.random.default_rng(4); rand = np.array([int(rng.choice(np.flatnonzero(B[i]))) if B[i].any() else -1 for i in range(n)])
    key = np.array([r["when"][0] * 12 + (r["when"][1] or 6) for r in R]); nn = [np.argsort(-S[i])[:10] for i in range(n)]
    sofar = lambda par: np.array([sum(1 for j in kids_of[par[i]] if key[j] < key[i]) for i in I]); out = {}
    who = {"finder": first, "random": rand}; P = d["parent"]; reader = first.copy(); read = np.zeros(n, bool)
    for c, p in P.items():
        if d["fit"].get(c) is not None or c in d["lin"]: reader[c] = p; read[c] = True
    who["reader"] = reader
    for name, par in who.items():
        J = np.flatnonzero(read[I]) if name == "reader" else np.arange(len(I))
        if len(J) < 100: continue
        kids_of = collections.defaultdict(list); [kids_of[par[i]].append(i) for i in range(n) if par[i] >= 0]
        i, yy = I[J], y[J]; q = par[i]; ran = left[q]; known = H[q]; gap = np.array([R[a]["year"] - R[b]["year"] for a, b in zip(i, q)]); same = np.array([R[a]["owner"] == R[b]["owner"] for a, b in zip(i, q)]); crowd = sofar(par)[J]
        b1, b2 = base[J][:, None], base2[J]; r = dict(shows=len(J), parents_with_known_run=float(known.mean()))
        r["a_parent_run"] = dict(over_facts=gain(yy, b1, np.c_[ran, known]), over_facts_and_genre=gain(yy, b2, np.c_[ran, known]), groups=groups(yy, e[J], np.where(~known, "parent's run unknown", np.where(hy[q] > 0, "parent ran 3+", "parent ran 1-2"))), groups_with_genre=groups(yy, g[J], np.where(~known, "parent's run unknown", np.where(hy[q] > 0, "parent ran 3+", "parent ran 1-2"))))
        r["b_gap"] = dict(over_facts_and_genre=gain(yy, b2, np.c_[np.log1p(gap), np.log1p(gap) ** 2]), groups=groups(yy, g[J], np.array(["0-2 years", "3-7", "8-15", "16+"])[np.digitize(gap, [3, 8, 16])], ["0-2 years", "3-7", "8-15", "16+"]))
        r["d_crowded"] = dict(over_facts_and_genre=gain(yy, b2, np.log1p(crowd)), groups=groups(yy, g[J], np.array(["first child", "1-2 before", "3-5 before", "6+ before"])[np.digitize(crowd, [1, 3, 6])], ["first child", "1-2 before", "3-5 before", "6+ before"]))
        r["e_same_network"] = dict(over_facts_and_genre=gain(yy, b2, same), groups=groups(yy, g[J], np.where(same, "same network", "another network")))
        r["all_together"] = gain(yy, b2, np.c_[ran, known, np.log1p(gap), np.log1p(crowd), same]); out[name] = r
    ten = np.array([[left[p] for p in nn[i]] for i in I]).mean(1); out["ten nearest earlier shows"] = dict(over_facts=gain(y, base[:, None], ten), over_facts_and_genre=gain(y, base2, ten))
    out["length of the opening text (a leak check)"] = gain(y, base2, [len(R[i]["text"].split()) for i in I]); out["the child's own text"] = dict(note="50 main directions of the text vectors", **gain(y, base2, PCA(50, random_state=0).fit_transform(d["V"]["bge-small"][I]), 40))
    # Is it the parent, or only what the child is about? The child's own text goes in first; then the parent has to add to it.
    X50 = PCA(50, random_state=0).fit_transform(d["V"]["bge-small"][I]); q = first[I]; run = np.c_[left[q], H[q]]
    out["parent's run, over facts, genre and the child's own text"] = gain(y, np.c_[base2, X50], run, 60); out["ten nearest, over facts, genre and the child's own text"] = gain(y, np.c_[base2, X50], ten, 60)
    # Harder samples: no run words left in the opening; US networks alone, UK alone (seasons mean different things there).
    uk = {"bbc", "itv", "channel-4", "sky"}; clean = np.array([not R[i]["leaks"] and R[i]["text_from"] == "opening_text" for i in I]); isuk = np.array([o in uk for o in net]); stream = np.array([o in ("netflix", "amazon", "disney-plus", "hulu", "peacock", "paramount-plus", "apple") for o in net])
    for n_, m in (("no run words in the opening", clean), ("UK broadcasters", isuk), ("US networks and cable", ~isuk & ~stream), ("streamers", stream), ("2000 on", np.array([R[i]["year"] >= 2000 for i in I]))):
        if m.sum() > 150 and 20 < y[m].sum() < m.sum() - 20: out[f"parent's run, {n_}"] = dict(shows=int(m.sum()), **gain(y[m], base2[m], run[m], 60), groups=groups(y[m], g[m], np.where(~H[q], "unknown", np.where(hy[q] > 0, "parent ran 3+", "parent ran 1-2"))[m]))
    st, codes = words.store(), {k: v[0] for k, v in coding.settled().items() if v[0] != "none"}; mv = [codes.get(words.key(R[i]["text"], R[P[i]]["text"])) if i in P else None for i in I]; J = np.array([j for j, m in enumerate(mv) if m], int)
    if len(J) >= 200:
        l = np.array([mv[j] for j in J]); big = {m for m, c in collections.Counter(l.tolist()).items() if c >= 12}; l = np.where(np.isin(l, list(big)), l, "a rarer move"); T = np.array([[m == x for x in sorted(big)] for m in l], float)
        out["c_moves"] = dict(shows=len(J), over_facts_and_genre=gain(y[J], base2[J], T), groups=groups(y[J], g[J], l))
        pk = np.array([tests.main_kind(R[P[I[j]]]) for j in J]); lk = np.array([f"{a} from {b}" for a, b in zip(l, pk)]); big2 = {m for m, c in collections.Counter(lk.tolist()).items() if c >= 10 and not m.startswith("a rarer")}
        if big2: out["c_moves"]["by_parent_kind"] = groups(y[J], g[J], np.where(np.isin(lk, list(big2)), lk, "other"))
    pool.save("outcome.json", dict(evidence=dict(tag="calculated", method=__doc__.strip().replace("\n", " ")), snapshot=json.load(open(pool.OUT + "/snapshot.json")), shows=len(I), ran_long=float(y.mean()), tests=out)); print(len(I), "shows, ran long", round(y.mean(), 3))
    for k, v in out.items(): print("\n##", k); [print("  ", a, json.dumps(pool.tidy(b, 3))) for a, b in (v.items() if isinstance(v, dict) else [])]


if __name__ == "__main__": main()
