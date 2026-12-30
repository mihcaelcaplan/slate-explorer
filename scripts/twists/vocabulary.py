"""The twist vocabulary, what each show's twist is, the grid of parent kind by twist, and what each studio buys.

The list of moves was drawn up by readers and applied by two blind sorters (coding.py); clustering the sentences instead was
tried and is worse (tests.json). Writes vocabulary.json, shows.json, grid.json, studios.json in data/twists/ and model.npz
here for ask.py.
"""
import collections, json, os, sys, warnings
os.environ.setdefault("OMP_NUM_THREADS", "1"); warnings.filterwarnings("ignore")
import numpy as np
from joblib import Parallel, delayed
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
import coding
import pairs, parents, pool, tests, tone, words
from parents import unit
from tests import main_kind

BOOK = "M"
AGREED, PARENTS, GENRE = 0.6, 5, 0.5     # a move holds: sorters agree on it, it sits on this many parents, no genre has half of it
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


def facts_say(R, kids, P, a, V, X0, rounds=30):
    """Can plain facts name the move? Held-out share right, against always saying the commonest and against dealt-out moves."""
    keep = np.isin(a, [c for c, n in collections.Counter(a.tolist()).items() if n >= 8]); y = a[keep]
    G = parents.kinds_table(R)[1]; f = lambda i: np.c_[G[i], [[R[j]["year"] / 10, R[j]["animated"], R[j]["non_english"], len(R[j]["text"].split()) / 10] for j in i]]
    k, p = np.array(kids)[keep], P[keep]; sets = {"facts of the child": f(k), "facts of the parent": f(p), "facts of both": np.c_[f(k), f(p)], "text of both": np.c_[V[k], V[p]], "the worded move": X0[keep]}
    def run(X, y, s): 
        X = (X - X.mean(0)) / np.maximum(1e-9, X.std(0)) / np.sqrt(X.shape[1]); return float((cross_val_predict(LogisticRegression(C=10, max_iter=500), X, y, cv=StratifiedKFold(5, shuffle=True, random_state=s)) == y).mean())
    out = dict(shows=int(keep.sum()), moves=len(set(y.tolist())), commonest=max(collections.Counter(y.tolist()).values()) / len(y)); rng = np.random.default_rng(0)
    for n, X in sets.items():
        real = np.mean([run(X, y, s) for s in range(3)]); jobs = Parallel(os.cpu_count())(delayed(run)(X, rng.permutation(y), s) for s in range(rounds)) if n != "the worded move" else [0]
        out[n] = dict(right=float(real), dealt_out=float(np.mean(jobs)), p=float((1 + sum(j >= real for j in jobs)) / (len(jobs) + 1)) if len(jobs) > 1 else None)
    return out


def main():
    d = pairs.setup(); R = d["R"]; st = words.store(); C = coding.read(coding.CODES); both_ = coding.settled(C); one, two = {k: v[0] for k, v in both_.items()}, C["s1"]; sure_ = {k: v[1] for k, v in both_.items()}; M_ = coding.read(coding.BOOKS)[BOOK]
    key = lambda c, p: words.key(R[c]["text"], R[p]["text"]); done = lambda q: q in st and q in one and q in two
    kids = [c for c in d["kids"] if done(key(c, d["parent"][c]))]; Kq = [key(c, d["parent"][c]) for c in kids]; S = [st[q] for q in Kq]; P = np.array([d["parent"][c] for c in kids])
    names = [m["id"] for m in M_] + ["unlisted"]; k = len(names); num = {n: i for i, n in enumerate(names)} | {"none": k - 1}
    a, a2 = np.array([num[one[q]] for q in Kq]), np.array([num[two[q]] for q in Kq]); clear = np.array([sure_[q] for q in Kq])
    rel = coding.read(os.path.join(pool.OUT, "reliable.json")); X0 = pool.embed("minilm", [s["move"] for s in S]); mu = X0.mean(0); U = unit(X0 - mu)
    rq = [key(c, d["random"][c]) for c in kids]; rq = [q for q in rq if done(q)]; b = np.array([num[one[q]] for q in rq])
    both = np.r_[a, b]; which = np.r_[np.zeros(len(a), int), np.ones(len(b), int)]; ctrl = {c for c in kids if done(key(c, d["random"][c]))}; paired = np.array([c in ctrl for c in kids])      # the same children on both sides
    both = np.r_[a[paired], b]; which = np.r_[np.zeros(int(paired.sum()), int), np.ones(len(b), int)]; M, E, p1, pc, pall = table(which, both, 2, k)
    mid = unit(np.stack([U[a == c].mean(0) if (a == c).any() else np.zeros(U.shape[1]) for c in range(k)])); fit = U @ mid.T

    ck = np.array([main_kind(R[c]) for c in kids]); pk = np.array([main_kind(R[p]) for p in P]); dec = np.array([R[c]["year"] // 10 * 10 for c in kids]); voc = []
    def lean(l, m):
        n = collections.Counter(l.tolist()); w, x = max(collections.Counter(l[m].tolist()).items(), key=lambda q: q[1] / m.sum() - n[q[0]] / len(l))
        return dict(most=str(w), share=x / m.sum(), everywhere=n[w] / len(l))
    for c in range(k):
        m = a == c
        if not m.any(): voc.append(dict(id=names[c], **({q: M_[c][q] for q in ("name", "description", "axis", "kind", "needs")} if c < k - 1 else {}), shows=0, holds=False, examples=[])); continue
        i = np.flatnonzero(m); i = i[np.lexsort((-fit[i, c], ~clear[i]))]; n = np.array(list(collections.Counter(P[m].tolist()).values())); worth = float(1 / ((n / n.sum()) ** 2).sum())
        agreed = rel["per_move"].get(names[c], {}).get("agreed_when_both_name_one"); g, dd = lean(ck, m), lean(dec, m); e = M_[c] if c < k - 1 else dict(name="On no list", description="The change is none of the moves.", axis=None, kind=None, source=None)
        voc.append(dict(id=names[c], name=e["name"], description=e["description"], axis=e["axis"], kind=e["kind"], drawn_up_by=e["source"], needs=e.get("needs"), name_evidence=dict(tag="judged", by="language models reading the worded moves without titles, genres or platforms"),
            shows=int(m.sum()), share=float(m.mean()), holds=bool(c < k - 1 and agreed is not None and agreed >= AGREED and worth >= PARENTS and g["share"] < GENRE),
            tests=dict(sorters_agree=agreed), different_parents=dict(parents=len(n), worth=worth), child_genre=g, parent_genre=lean(pk, m), decade=dd,
            against_random_parent=dict(real_share=float((a[paired] == c).mean()), random_share=float((b == c).mean()), p=float(pc[0, c])),
            examples=[dict(child=R[kids[j]]["id"], title=R[kids[j]]["title"], parent=R[P[j]]["id"], parent_title=R[P[j]]["title"], twist=S[j]["twist"], move=S[j]["move"], both_sorters=bool(clear[j])) for j in i[:12]]))
    fs = facts_say(R, kids, P, a, d["V"]["minilm"], X0)
    method = f"{len(kids)} worded comparisons sorted into a list of {k - 1} moves by two blind readers; settled as coding.settled says; `clear`: both chose it. scripts/twists/README.md"
    pool.save("vocabulary.json", dict(evidence=dict(names="judged", tag="calculated", method=method), pool=pairs.about_pool(R), real_against_random=dict(p=pall, reads="Small: a real parent calls for other moves than a random earlier show."),
        plain_facts=fs, twists=voc))
    T, _ = tone.readings(); byid = {r["id"]: r for r in R}; at = {c: j for j, c in enumerate(kids)}; rows = []
    for c in pairs.sample(d):
        s, j = (S[at[c]], at[c]) if c in at else (None, None); p0 = d["parent"][c]
        rows.append(dict(id=R[c]["id"], title=R[c]["title"], owner=R[c]["owner"], also=R[c]["also"], platform=R[c]["platform"], year=R[c]["year"], kind=main_kind(R[c]), kinds=R[c]["kinds"],
            parents=[dict(id=R[p]["id"], title=R[p]["title"], year=R[p]["year"], kind=main_kind(R[p]), how=h, score=float(d["F"][pairs.CHOSEN][c, p])) for p, h in d["ranked"][c]],
            plain_changes=[t for t, x in (("animated now", R[c]["animated"] and not R[p0]["animated"]), ("live action now", R[p0]["animated"] and not R[c]["animated"]), ("another language", R[c]["non_english"] != R[p0]["non_english"]), ("ten years or more later", R[c]["year"] - R[p0]["year"] >= 10), ("another genre", not set(R[c]["kinds"]) & set(R[p0]["kinds"]))) if x],
            tone_change=tone.change(T, R[c], R[p0]),
            twist=None if s is None else dict(id=names[a[j]], first_reader=names[a2[j]], clear=bool(clear[j]), sentence=s["twist"], move=s["move"], keeps=s["keeps"], evidence=s["evidence"])))
    pool.save("shows.json", dict(evidence=dict(tag="calculated", method="parents.py and vocabulary.py; sentence, move, keeps and the sorting are judged; plain_changes come from the records"), pool=pairs.about_pool(R), shows=rows))

    kinds = [x for x in tests.MAIN if (pk == x).sum() >= 5]; ok = np.isin(pk, kinds); ri = np.array([kinds.index(x) for x in pk[ok]])
    M, E, p1, pc, pall = table(ri, a[ok], len(kinds), k); cells = []
    can = np.zeros((len(kinds), k))         # the same move from this kind of parent to a random later show: is it possible at all?
    for q in (q for q in st if q in one and q not in set(Kq)):
        x = tests.main_kind(byid[st[q]["parent"]]) if st[q]["parent"] in byid else None
        if x in kinds: can[kinds.index(x), num[one[q]]] += 1
    for i, x in enumerate(kinds):
        for c in range(k - 1):
            here = [R[kids[j]]["id"] for j in np.flatnonzero((pk == x) & (a == c))]
            low = M[i, c] == 0 and E[i, c] >= LEAST_CELL
            cells.append(dict(parent_kind=x, twist=names[c], needs=M_[c]["needs"], shows=int(M[i, c]), both_readers=int(((pk == x) & (a == c) & clear).sum()), expected=float(E[i, c]), p=float(p1[i, c]), p_all_cells=float(pc[i, c]), seen_from_random_parents=int(can[i, c]), state=("empty" if can[i, c] else "empty, perhaps impossible") if low else "too few to say" if M[i, c] == 0 else "crowded" if p1[i, c] < .05 and M[i, c] > E[i, c] else "thin" if p1[i, c] < .05 else "as expected", ids=here))
    big = E[:, :k - 1] >= LEAST_CELL; rng = np.random.default_rng(5); none_ = []       # how many cells of that size stay empty when twists are dealt out?
    for _ in range(2000):
        Z = np.zeros((len(kinds), k)); np.add.at(Z, (ri, rng.permutation(a[ok])), 1); none_.append(int(((Z[:, :k - 1] == 0) & big).sum()))
    real_none = int(((M[:, :k - 1] == 0) & big).sum()); luck = dict(cells_large_enough=int(big.sum()), empty=real_none, empty_by_luck=float(np.mean(none_)), p=float((1 + sum(x >= real_none for x in none_)) / 2001))
    print("empty cells against luck", luck)
    pool.save("grid.json", dict(empty_cells_against_luck=luck, evidence=dict(tag="calculated", method=method), pool=pairs.about_pool(R), whole_grid_p=pall, parent_kinds=kinds, twists=names[:-1],
        reads=f"empty: no show, though {LEAST_CELL:.0f} or more were to be expected if parents and twists had nothing to do with each other, and the move does occur from such a parent to a random later show. 'empty, perhaps impossible': it does not occur there either, so that kind of parent may simply lack what the move changes. p is for one cell; p_all_cells allows for looking at all of them.", cells=cells))

    own = np.array([R[c]["owner"] for c in kids]); owners = [o for o, n in collections.Counter(own.tolist()).most_common() if n >= 20]; ok = np.isin(own, owners); oi = np.array([owners.index(x) for x in own[ok]])
    era = np.array([R[c]["year"] // 5 for c in kids]); out = {}
    for what, l, L in (("twists", a, names), ("parent_kinds", np.array([tests.MAIN.index(x) for x in pk]), tests.MAIN)):
        M, E, p1, pc, pall = table(oi, l[ok], len(owners), len(L), strata=[f"{e}" for e in era[ok]])
        M2, E2, q1, qc, qall = table(oi, l[ok], len(owners), len(L), strata=[f"{e}{g}" for e, g in zip(era[ok], ck[ok])])
        out[what] = dict(whole_p=pall, whole_p_same_genre=qall, studios={o: {n: dict(shows=int(M[i, j]), share=M[i, j] / M[i].sum(), expected=E[i, j] / M[i].sum(), p=float(p1[i, j]), p_all_cells=float(pc[i, j]), p_same_genre=float(q1[i, j])) for j, n in enumerate(L) if M[:, j].sum()} for i, o in enumerate(owners)})
    pool.save("studios.json", dict(evidence=dict(tag="calculated", method="Expected: the same years' shows from the whole pool, twists dealt out again. same_genre: dealt out within the child's genre as well."), pool=pairs.about_pool(R), **out))

    V, z = d["V"], d["z"]; allq = [q for q in st if q in one]; ya = np.array([num[one[q]] for q in allq]); Xa = pool.embed("minilm", [st[q]["move"] for q in allq])
    few = [c for c, n in collections.Counter(ya.tolist()).items() if n >= 5]; ok = np.isin(ya, few); clf = LogisticRegression(C=30, max_iter=2000); held = cross_val_predict(clf, Xa[ok], ya[ok], cv=5); clf.fit(Xa[ok], ya[ok])
    np.savez_compressed(os.path.join(pool.HERE, "model.npz"), W=clf.coef_.astype(np.float32), w0=clf.intercept_.astype(np.float32), cls=clf.classes_, **{f"V_{m}": v.astype(np.float16) for m, v in V.items()},
        meta=json.dumps(dict(names=names, labels=[v.get("name") for v in voc], read_right=round(float((held == ya[ok]).mean()), 2), book=M_, shows=[dict(id=r["id"], title=r["title"], year=r["year"], owner=r["owner"], kinds=r["kinds"], text=r["text"]) for r in R], z=z)))
    print("real v random p", round(pall, 4), "| a move sentence read right by the small classifier", round(float((held == ya[ok]).mean()), 2)); print("plain facts", json.dumps(pool.tidy(fs, 2)))
    for v in voc:
        if v["shows"]:
            r = v["against_random_parent"]; print(f"{v['id']:26s} {v['shows']:3d} {'HOLDS' if v['holds'] else 'no   '} agree {v['tests']['sorters_agree']} | parents {v['different_parents']['worth']:.0f} | {v['child_genre']['most']} {v['child_genre']['share']:.2f}/{v['child_genre']['everywhere']:.2f} | {v['decade']['most']} {v['decade']['share']:.2f}/{v['decade']['everywhere']:.2f} | real {r['real_share']:.2f} random {r['random_share']:.2f} p {r['p']:.2f}")
    g = json.load(open(os.path.join(pool.OUT, "grid.json"))); print("grid p", g["whole_grid_p"], [(c["parent_kind"], c["twist"], c["expected"], c["p"], c["seen_from_random_parents"]) for c in g["cells"] if c["state"].startswith("empty")], "| crowded", [(c["parent_kind"], c["twist"], c["shows"], c["expected"], c["p_all_cells"]) for c in g["cells"] if c["state"] == "crowded"])
    for w, o in out.items():
        print(w, "whole p", round(o["whole_p"], 3), "same genre", round(o["whole_p_same_genre"], 3))
        for s, x in o["studios"].items(): print("  ", s, [(n, round(float(q["share"]), 2), round(float(q["expected"]), 2), round(q["p"], 3), round(q["p_all_cells"], 2)) for n, q in x.items() if q["p"] < .05])


if __name__ == "__main__": main()
