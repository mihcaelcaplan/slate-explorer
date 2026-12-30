"""Do twists cluster, and is it because of the twist? Every representation goes through the same search with the real
parent, with a random earlier show, and with dealt-out numbers. Writes data/twists/tests.json.
"""
import collections, json, os, sys, time, warnings
os.environ.setdefault("OMP_NUM_THREADS", "1"); warnings.filterwarnings("ignore")
import numpy as np
from joblib import Parallel, delayed
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_mutual_info_score as ami
import pairs, pool, words
from parents import unit

DIMS, SWEEP = 25, [4, 6, 8, 10, 12, 15, 20]
RESEED, SECOND, DROP = 0.6, 0.5, 0.5             # the bars of scripts/clusters
MAIN = ["medical", "science fiction", "fantasy", "horror", "political", "crime", "mystery", "period", "teen", "thriller", "musical", "family", "comedy", "romance", "drama", "other"]
main_kind = lambda r: next(k for k in MAIN if k in r["kinds"])
reduce = lambda X: unit(PCA(min(DIMS, len(X) - 1, X.shape[1]), random_state=0).fit_transform(unit(X - X.mean(0))))
label = lambda X, k, s, n=3: KMeans(k, n_init=n, random_state=s).fit_predict(X)


def jac(a, b, k, keep=None):
    keep = np.ones(len(a), bool) if keep is None else keep
    return np.array([max((((a == c) & (b == j) & keep).sum() / max(1, (((a == c) | (b == j)) & keep).sum())) for j in np.unique(b[keep])) for c in range(k)])


def trial(X0, X1, k):
    """Cluster with the first language model, then try to break every cluster."""
    A, B = reduce(X0), reduce(X1); a = label(A, k, 0, 20)
    again = np.mean([jac(a, label(A, k, s), k) for s in range(1, 7)], 0)
    second = np.mean([jac(a, label(B, k, s, 5), k) for s in range(3)], 0)
    rng, drop = np.random.default_rng(0), []
    for s in range(10):
        keep = rng.random(len(a)) > .25; b = np.full(len(a), -1); b[keep] = label(reduce(X0[keep]), k, s); drop.append(jac(a, b, k, keep))
    drop = np.mean(drop, 0); holds = (again >= RESEED) & (second >= SECOND) & (drop >= DROP)
    C = unit(np.stack([A[a == c].mean(0) for c in range(k)])); own = (A * C[a]).sum(1)
    return dict(k=k, labels=a, reseed=again, second=second, drop=drop, holds=holds, covers=float(np.isin(a, np.flatnonzero(holds)).mean()), tight=float(own.mean()))


def deal(X0, X1, seed):
    """The same numbers dealt out column by column, alike in both models: no groups left, everything else the same."""
    rng = np.random.default_rng(seed); n = len(X0); q = [rng.permutation(n) for _ in range(X0.shape[1])]
    return tuple(np.stack([X[q[j], j] for j in range(X.shape[1])], 1) for X in (X0, X1))


def about(a, R, C, P, batch=None):
    """What else the clusters are: agreement (0 none, 1 the same) with genre and decade of child and parent."""
    ck, pk = [main_kind(R[c]) for c in C], [main_kind(R[p]) for p in P]
    out = dict(child_genre=ami(ck, a), parent_genre=ami(pk, a), child_decade=ami([R[c]["year"] // 5 for c in C], a), child_owner=ami([R[c]["owner"] for c in C], a))
    if batch is not None: out["writer_batch"] = ami(batch, a)
    return out


def neighbours(X, V, R, C, P, k=10, seed=0):
    """For each twist's ten nearest twists: how often do they come from another parent, and are those parents (and
    children) more alike than two drawn at random? If the parents are no more alike, the move is free of its material."""
    X = unit(X - X.mean(0)); S = X @ X.T; np.fill_diagonal(S, -9); N = np.argsort(-S, 1)[:, :k]
    C, P = np.array(C), np.array(P); V = unit(V - V.mean(0)); G = np.array([main_kind(r) for r in R])
    q = np.random.default_rng(seed).integers(0, len(C), (len(C), 200))
    f = lambda I, J: dict(other_parent=float((P[I] != P[J]).mean()), parents_alike=float((V[P[I]] * V[P[J]]).sum(-1).mean()), children_alike=float((V[C[I]] * V[C[J]]).sum(-1).mean()),
                          same_parent_genre=float((G[P[I]] == G[P[J]]).mean()), same_child_genre=float((G[C[I]] == G[C[J]]).mean()))
    I = np.arange(len(C))[:, None]
    return dict(near=f(np.broadcast_to(I, N.shape), N), chance=f(np.broadcast_to(I, q.shape), q))


def forms(d, st):
    """name -> sort -> (first model, second model, children, parents, batches). Only children written up for both sorts."""
    R = d["R"]; out = {}
    get = lambda c, p: st.get(words.key(R[c]["text"], R[p]["text"]))
    kids = [c for c in d["kids"] if get(c, d["parent"][c]) and get(c, d["random"][c])] or d["kids"]
    U = {m: unit(v - v.mean(0)) for m, v in d["V"].items()}; m0, m1 = "minilm", "bge-small"
    for sort in ("real", "random"):
        P = [d["parent"][c] if sort == "real" else d["random"][c] for c in kids]
        out.setdefault("arithmetic, one parent", {})[sort] = (*(U[m][kids] - U[m][P] for m in (m0, m1)), kids, P, None)
        rows = [get(c, p) for c, p in zip(kids, P)]
        if all(rows):
            for f in ("move", "twist"):
                T = [r[f] for r in rows]; T = [t.split(", but ", 1)[1] if f == "twist" else t for t in T]
                out.setdefault(f"words, {f}", {})[sort] = (*(pool.embed(m, T) for m in (m0, m1)), kids, P, [r["batch"] for r in rows])
    P3 = [[p for p, _ in d["ranked"][c]] for c in kids]
    rng = np.random.default_rng(3); Q3 = [rng.choice(np.flatnonzero(d["B"][c]), 3, replace=False) for c in kids]
    for sort, PP in (("real", P3), ("random", Q3)):
        out.setdefault("arithmetic, three parents", {})[sort] = (*(np.stack([U[m][c] - U[m][list(p)].mean(0) for c, p in zip(kids, PP)]) for m in (m0, m1)), kids, [p[0] for p in PP], None)
    out["control: the child alone"] = {"real": (U[m0][kids], U[m1][kids], kids, [d["parent"][c] for c in kids], None)}
    out["control: the parent alone"] = {"real": (U[m0][[d["parent"][c] for c in kids]] + 1e-4 * rng.normal(size=(len(kids), 384)), U[m1][[d["parent"][c] for c in kids]] + 1e-4 * rng.normal(size=(len(kids), 384)), kids, [d["parent"][c] for c in kids], None)}
    return out, kids


def main():
    t0 = time.time(); d = pairs.setup(); R = d["R"]; F, kids = forms(d, words.store()); jobs, what = [], []
    for f, by in F.items():
        for sort, (X0, X1, *_) in by.items():
            for k in SWEEP: jobs.append(delayed(trial)(X0, X1, k)); what.append((f, sort))
            if sort == "real" and not f.startswith("control"):
                for s in range(2):
                    Z = deal(X0, X1, s)
                    for k in SWEEP: jobs.append(delayed(trial)(*Z, k)); what.append((f, "dealt out"))
    T = Parallel(os.cpu_count())(jobs); res = {}
    childK = {t["k"]: t["labels"] for w, t in zip(what, T) if w == ("control: the child alone", "real")}
    for (f, sort), t in zip(what, T):
        e = res.setdefault(f, {}).setdefault(sort, {}).setdefault(t["k"], collections.defaultdict(list))
        for m in ("reseed", "second", "drop"): e[m].append(float(np.mean(t[m])))
        e["held"].append(int(t["holds"].sum())); e["covers"].append(t["covers"]); e["tight"].append(t["tight"])
        if sort != "dealt out":
            X0, X1, C, P, b = F[f][sort]
            for n, v in about(t["labels"], R, C, P, b).items(): e[n].append(float(v))
            e["same_as_child_clusters"].append(float(ami(childK[t["k"]], t["labels"])))
    res = {f: {s: {k: {m: float(np.mean(v)) for m, v in e.items()} for k, e in by.items()} for s, by in x.items()} for f, x in res.items()}
    near = {f: {s: neighbours(x[0], d["V"]["mpnet"], R, x[2], x[3]) for s, x in by.items()} for f, by in F.items()}
    pool.save("tests.json", dict(children=len(kids), pool=len(R), sweep=res, neighbours=near, bars=dict(reseed=RESEED, second=SECOND, drop=DROP),
              evidence=dict(tag="calculated", method="scripts/twists/tests.py; README there says what each number means")))
    print(f"{len(kids)} children, {time.time() - t0:.0f}s")
    cols = ["reseed", "second", "drop", "covers", "tight", "child_genre", "parent_genre", "child_decade", "same_as_child_clusters", "writer_batch"]
    print(" " * 38, *[c[:9].rjust(9) for c in cols])
    for f, by in res.items():
        for s, x in by.items():
            print(f"{f:26s} {s:10s}", *[f"{np.mean([e.get(c, np.nan) for e in x.values()]):9.2f}" for c in cols], " held", [round(e["held"], 1) for e in x.values()])
    for f, by in near.items():
        for s, x in by.items(): print(f"{f:26s} {s:8s}", {k: f"{x['near'][k]:.2f}/{x['chance'][k]:.2f}" for k in x["near"]})


if __name__ == "__main__": main()
