"""The twist vocabulary, what each show's twist is, the grid of parent kind by twist, and what each studio buys.

Clusters the worded moves (child against its real parent), tests every cluster, and writes vocabulary.json, shows.json,
grid.json, studios.json in data/twists/ and model.npz here for ask.py. Names come from data/twists/names.json.
"""
import collections, json, os, sys, warnings
os.environ.setdefault("OMP_NUM_THREADS", "1"); warnings.filterwarnings("ignore")
import numpy as np
from joblib import Parallel, delayed
from sklearn.decomposition import PCA
import pairs, parents, pool, tests, words
from parents import unit
from tests import main_kind

SWEEP = [6, 8, 10, 12, 14, 16]
LEAST_CELL = 3.0            # a cell counts as empty only if this many shows were to be expected there


def table(rows, cols, nr, nc, rounds=4000, strata=None, seed=0):
    """Counts, what independence would give, and p values from dealing the twists out again (within strata if given),
    corrected for looking at every cell at once."""
    M = np.zeros((nr, nc)); np.add.at(M, (rows, cols), 1); rng = np.random.default_rng(seed)
    st = np.zeros(len(rows), int) if strata is None else np.unique(strata, return_inverse=True)[1]
    D = np.zeros((rounds, nr, nc)); groups = [np.flatnonzero(st == s) for s in np.unique(st)]
    for t in range(rounds):
        c = cols.copy()
        for g in groups: c[g] = cols[rng.permutation(g)]
        np.add.at(D[t], (rows, c), 1)
    E, sd = D.mean(0), np.maximum(D.std(0), .3); z = (M - E) / sd; top = np.abs((D - E) / sd).reshape(rounds, -1).max(1)
    one = np.maximum((1 + (np.abs(D - E) >= np.abs(M - E) - 1e-9).sum(0)) / (rounds + 1), 0)
    chi = lambda Q: ((Q - E) ** 2 / np.maximum(E, .3)).sum((-1, -2))
    return M, E, one, (1 + (top[:, None, None] >= np.abs(z)[None] - 1e-9).sum(0)) / (rounds + 1), float((1 + (chi(D) >= chi(M)).sum()) / (rounds + 1))


def main():
    d = pairs.setup(); R = d["R"]; st = words.store(); get = lambda c, p: st.get(words.key(R[c]["text"], R[p]["text"]))
    kids = [c for c in d["kids"] if get(c, d["parent"][c])]; S = [get(c, d["parent"][c]) for c in kids]; P = np.array([d["parent"][c] for c in kids])
    X0, X1 = (pool.embed(m, [s["move"] for s in S]) for m in ("minilm", "bge-small"))
    T = Parallel(os.cpu_count())(delayed(tests.trial)(X0, X1, k) for k in SWEEP)
    best = max(T, key=lambda t: (round(t["covers"], 1), t["k"])); k = best["k"]
    order = np.argsort(-np.bincount(best["labels"], minlength=k)); a = np.argsort(order)[best["labels"]]
    mu = X0.mean(0); pca = PCA(tests.DIMS, random_state=0).fit(unit(X0 - mu)); project = lambda X: unit(pca.transform(unit(X - mu)))
    A = project(X0); C = unit(np.stack([A[a == c].mean(0) for c in range(k)])); sim = A @ C.T
    margin = np.array([sim[i, a[i]] - np.delete(sim[i], a[i]).max() for i in range(len(a))])
    # the random pairs, put into the same clusters: does a real parent call for other moves than a random one?
    rk = [c for c in kids if get(c, d["random"][c])]; Q = project(pool.embed("minilm", [get(c, d["random"][c])["move"] for c in rk])); b = (Q @ C.T).argmax(1)
    both = np.r_[a, b]; is_real = np.r_[np.zeros(len(a), int), np.ones(len(b), int)]
    M, E, p1, pc, pall = table(is_real, both, 2, k)

    file = os.path.join(pool.OUT, "names.json"); given = json.load(open(file))["twists"] if os.path.exists(file) else []
    ck = np.array([main_kind(R[c]) for c in kids]); pk = np.array([main_kind(R[p]) for p in P]); dec = np.array([R[c]["year"] // 10 * 10 for c in kids])
    base = lambda l: collections.Counter(l.tolist()); voc = []
    def lean(l, m):
        n = base(l); w, x = max(collections.Counter(l[m].tolist()).items(), key=lambda q: q[1] / m.sum() - n[q[0]] / len(l))
        return dict(most=str(w), share=x / m.sum(), everywhere=n[w] / len(l))
    for c in range(k):
        m = a == c; i = np.flatnonzero(m); i = i[np.argsort(-sim[i, c])]; o = order[c]
        ids = [R[kids[j]]["id"] for j in i]; fit = next((g for g in given if len(set(ids[:25]) & set(g["read"])) >= .6 * len(g["read"])), None)
        n = np.array(list(collections.Counter(P[m].tolist()).values()))
        voc.append(dict(id=fit["id"] if fit else f"t{c:02d}", n=c, name=fit["name"] if fit else None, description=fit["description"] if fit else None, name_evidence=fit["evidence"] if fit else None,
            shows=int(m.sum()), share=float(m.mean()), holds=bool(best["holds"][o]), tests=dict(reseed=best["reseed"][o], second_model=best["second"][o], quarter_dropped=best["drop"][o]),
            different_parents=dict(parents=len(n), worth=float(1 / ((n / n.sum()) ** 2).sum())), child_genre=lean(ck, m), parent_genre=lean(pk, m), decade=lean(dec, m),
            against_random_parent=dict(real_share=float(m.mean()), random_share=float((b == c).mean()), p=float(pc[0, c])),
            examples=[dict(child=R[kids[j]]["id"], title=R[kids[j]]["title"], parent=R[P[j]]["id"], parent_title=R[P[j]]["title"], twist=S[j]["twist"], move=S[j]["move"], fit=float(sim[j, c])) for j in i[:12]]))
    names = [v["id"] for v in voc]; method = f"k-means with {k} clusters on {len(kids)} worded moves; scripts/twists/README.md"
    pool.save("vocabulary.json", dict(evidence=dict(names="judged", tag="calculated", method=method), pool=pairs.about_pool(R), k=k,
        sweep=[dict(k=t["k"], held=int(t["holds"].sum()), covers=t["covers"], second_model=float(t["second"].mean())) for t in T],
        real_against_random=dict(p=pall, reads="Small: a real parent calls for other moves than a random earlier show. Large: it does not."), twists=voc))
    at = {c: j for j, c in enumerate(kids)}; rows = []
    for c in d["kids"]:
        s, j = (S[at[c]], at[c]) if c in at else (None, None)
        rows.append(dict(id=R[c]["id"], title=R[c]["title"], owner=R[c]["owner"], also=R[c]["also"], platform=R[c]["platform"], year=R[c]["year"], kind=main_kind(R[c]), kinds=R[c]["kinds"],
            parents=[dict(id=R[p]["id"], title=R[p]["title"], year=R[p]["year"], kind=main_kind(R[p]), how=h, score=float(d["F"][pairs.CHOSEN][c, p])) for p, h in d["ranked"][c]],
            twist=None if s is None else dict(id=names[a[j]], fit=float(sim[j, a[j]]), clear=bool(margin[j] >= .1), sentence=s["twist"], move=s["move"], keeps=s["keeps"], evidence=s["evidence"])))
    pool.save("shows.json", dict(evidence=dict(tag="calculated", method="scripts/twists/parents.py and vocabulary.py; sentence, move and keeps are judged"), pool=pairs.about_pool(R), shows=rows))

    kinds = [x for x in tests.MAIN if (pk == x).sum() >= 5]; ok = np.isin(pk, kinds); ri = np.array([kinds.index(x) for x in pk[ok]])
    M, E, p1, pc, pall = table(ri, a[ok], len(kinds), k); cells = []
    for i, x in enumerate(kinds):
        for c in range(k):
            here = [R[kids[j]]["id"] for j in np.flatnonzero((pk == x) & (a == c))]
            low = M[i, c] == 0 and E[i, c] >= LEAST_CELL
            cells.append(dict(parent_kind=x, twist=names[c], shows=int(M[i, c]), expected=float(E[i, c]), p=float(p1[i, c]), p_all_cells=float(pc[i, c]), state="empty" if low else "too few to say" if M[i, c] == 0 else "crowded" if p1[i, c] < .05 and M[i, c] > E[i, c] else "thin" if p1[i, c] < .05 else "as expected", ids=here))
    pool.save("grid.json", dict(evidence=dict(tag="calculated", method=method), pool=pairs.about_pool(R), whole_grid_p=pall, parent_kinds=kinds, twists=names,
        reads=f"empty: no show, though {LEAST_CELL:.0f} or more were to be expected if parents and twists had nothing to do with each other. p is for one cell; p_all_cells allows for looking at all of them.", cells=cells))

    own = np.array([R[c]["owner"] for c in kids]); owners = [o for o, n in collections.Counter(own.tolist()).most_common() if n >= 20]; ok = np.isin(own, owners); oi = np.array([owners.index(x) for x in own[ok]])
    era = np.array([R[c]["year"] // 5 for c in kids]); out = {}
    for what, l, L in (("twists", a, names), ("parent_kinds", np.array([tests.MAIN.index(x) for x in pk]), tests.MAIN)):
        M, E, p1, pc, pall = table(oi, l[ok], len(owners), len(L), strata=[f"{e}" for e in era[ok]])
        M2, E2, q1, qc, qall = table(oi, l[ok], len(owners), len(L), strata=[f"{e}{g}" for e, g in zip(era[ok], ck[ok])])
        out[what] = dict(whole_p=pall, whole_p_same_genre=qall, studios={o: {n: dict(shows=int(M[i, j]), share=M[i, j] / M[i].sum(), expected=E[i, j] / M[i].sum(), p=float(p1[i, j]), p_all_cells=float(pc[i, j]), p_same_genre=float(q1[i, j])) for j, n in enumerate(L) if M[:, j].sum()} for i, o in enumerate(owners)})
    pool.save("studios.json", dict(evidence=dict(tag="calculated", method="Expected: the same years' shows from the whole pool, twists dealt out again. same_genre: dealt out within the child's genre as well."), pool=pairs.about_pool(R), **out))

    V = {m: v for m, v in d["V"].items()}; z = d["z"]
    np.savez_compressed(os.path.join(pool.HERE, "model.npz"), mu=mu, base=pca.components_.astype(np.float32), mid=pca.mean_.astype(np.float32), C=C, **{f"V_{m}": v.astype(np.float16) for m, v in V.items()},
        meta=json.dumps(dict(names=names, labels=[v["name"] for v in voc], fits=np.sort(sim[np.arange(len(a)), a]).round(3).tolist()[::5], shows=[dict(id=r["id"], title=r["title"], year=r["year"], owner=r["owner"], kinds=r["kinds"], text=r["text"]) for r in R], z=z)))
    print(f"k={k}", [(t["k"], int(t["holds"].sum()), round(t["covers"], 2)) for t in T], "real v random p", round(json.load(open(os.path.join(pool.OUT, 'vocabulary.json')))["real_against_random"]["p"], 3))
    for v in voc:
        t = v["tests"]; r = v["against_random_parent"]
        print(f"{v['id']} {v['shows']:3d} {'HOLDS' if v['holds'] else 'no   '} {v['name']} | {t['reseed']:.2f} {t['second_model']:.2f} {t['quarter_dropped']:.2f} | parents {v['different_parents']['worth']:.0f} | {v['child_genre']['most']} {v['child_genre']['share']:.2f}/{v['child_genre']['everywhere']:.2f} | {v['decade']['most']} {v['decade']['share']:.2f}/{v['decade']['everywhere']:.2f} | real {r['real_share']:.2f} random {r['random_share']:.2f} p {r['p']:.2f}")
    g = json.load(open(os.path.join(pool.OUT, "grid.json"))); print("grid p", g["whole_grid_p"], [(c["parent_kind"], c["twist"], c["expected"], c["p"]) for c in g["cells"] if c["state"] == "empty"], "| crowded", [(c["parent_kind"], c["twist"], c["shows"], c["expected"], c["p_all_cells"]) for c in g["cells"] if c["state"] == "crowded"])
    for w, o in out.items():
        print(w, "whole p", round(o["whole_p"], 3), "same genre", round(o["whole_p_same_genre"], 3))
        for s, x in o["studios"].items(): print("  ", s, [(n, round(q["share"], 2), round(q["expected"], 2), round(q["p"], 3), round(q["p_all_cells"], 2)) for n, q in x.items() if q["p"] < .05])
    if "--show" in sys.argv:
        for v in voc: print("\n##", v["id"], v["name"]); [print("  -", e["move"], "|", e["parent_title"], "->", e["title"]) for e in v["examples"]]


if __name__ == "__main__": main()
