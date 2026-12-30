"""Is a twist a fact about the pair, or about whoever wrote it? Writes data/twists/reliable.json.

  sorters    two fresh readers sort the same sentence into the list of moves
  writers    two fresh writers word the same pair; do the sentences land in the same move, and nearest to each other?
  descent    do moves come in other proportions against the real parent than against a random earlier show?
Chance is worked out by dealing the answers out again.
"""
import collections, json, os
import numpy as np
from sklearn.metrics import cohen_kappa_score
import coding, pool, words
from parents import unit


def agree(x, y, rounds=2000):
    x, y = np.array(x), np.array(y); rng = np.random.default_rng(0); null = [float((x == rng.permutation(y)).mean()) for _ in range(rounds)]
    boot = [cohen_kappa_score(x[i], y[i]) for i in (rng.integers(0, len(x), len(x)) for _ in range(400))]
    return dict(n=len(x), same=float((x == y).mean()), by_chance=float(np.mean(null)), kappa=float(cohen_kappa_score(x, y)), kappa_range=[float(q) for q in np.quantile(boot, [.05, .95])])


def main():
    C = coding.read(coding.CODES); a, b = C["s1"], C["s2"]; first, second = words.store(), coding.read(coding.AGAIN)
    real = {}
    wide = set()
    for f in ("r1", "again", "w1"):
        for v in coding.read(os.path.join(coding.ASKED, f + "-key.json")).values():
            for x in v:
                real[x["key"]] = x["sort"] != "random"
                if f == "w1": wide.add(x["key"])
    M = coding.read(coding.BOOKS)["M"]; axis = {m["id"]: m["axis"] for m in M} | {"none": "none"}; back = {}
    for m in M:
        s = m["id"].split("-to-"); r = [n["id"] for n in M if n["axis"] == m["axis"] and n["id"] != m["id"]]
        if len(r) == 1: back[m["id"]] = r[0]
    out = {}; both = [k for k in a if k in b]
    out["sorters"] = dict(move=agree([a[k] for k in both], [b[k] for k in both]), move_when_both_name_one=agree(*zip(*[(a[k], b[k]) for k in both if "none" not in (a[k], b[k])])), axis=agree([axis[a[k]] for k in both], [axis[b[k]] for k in both]), none=float(np.mean([a[k] == "none" for k in both] + [b[k] == "none" for k in both])))
    out["per_move"] = {m["id"]: dict(sorted=sum(a[k] == m["id"] for k in both), agreed=sum(a[k] == b[k] == m["id"] for k in both) / max(1, sum(a[k] == m["id"] or b[k] == m["id"] for k in both)),
        agreed_when_both_name_one=sum(a[k] == b[k] == m["id"] for k in both) / max(1, sum((a[k] == m["id"] or b[k] == m["id"]) and "none" not in (a[k], b[k]) for k in both))) for m in M}
    for s, want in (("real", True), ("random", False)):
        K = [k for k in second if real.get(k) == want and k in first and k in a and k + "/2" in a]
        x, y = [a[k] for k in K], [a[k + "/2"] for k in K]; e = dict(move=agree(x, y), axis=agree([axis[i] for i in x], [axis[i] for i in y]), opposite=float(np.mean([back.get(i) == j for i, j in zip(x, y)])))
        q = [(i, j) for i, j in zip(x, y) if "none" not in (i, j)]; e["move_when_both_name_one"] = agree(*zip(*q)) if len(q) > 10 else None
        for m in ("minilm", "bge-small"):
            U, W = (unit(pool.embed(m, [q[k]["move"] for k in K])) for q in (first, second)); mu = (U.mean(0) + W.mean(0)) / 2; S = unit(U - mu) @ unit(W - mu).T
            r = 1 + (S > np.diag(S)[:, None]).sum(1); e["own_partner_first_" + m] = float((r == 1).mean()); e["median_place_" + m] = float(np.median(r))
        out["writers, " + s] = e
    # descent
    K = [k for k in first if k in a and k in b and k in wide]; ids = [m["id"] for m in M] + ["none"]; R = np.array([real[k] for k in K]); L = np.array([ids.index(a[k]) for k in K]); L2 = np.array([ids.index(b[k]) for k in K])
    share = lambda l, w: np.bincount(l[w], minlength=len(ids)) / w.sum(); rng = np.random.default_rng(0)
    def test(l):
        d = share(l, R) - share(l, ~R); null = []
        for _ in range(4000): p = rng.permutation(R); null.append(share(l, p) - share(l, ~p))
        null = np.array(null); sd = null.std(0) + 1e-9; top = (np.abs(null) / sd).max(1)
        return dict(distance=float(np.abs(d).sum() / 2), distance_by_chance=float((np.abs(null).sum(1) / 2).mean()), p=float((1 + (np.abs(null).sum(1) >= np.abs(d).sum()).sum()) / 4001),
                    moves={ids[i]: dict(real=float(share(l, R)[i]), random=float(share(l, ~R)[i]), p_all=float((1 + (top >= abs(d[i]) / sd[i]).sum()) / 4001)) for i in range(len(ids))})
    out["descent"] = dict(first_sorter=test(L), second_sorter=test(L2))
    pool.save("reliable.json", dict(evidence=dict(tag="calculated", method="scripts/twists/reliable.py on judged statements and sortings"), **out))
    for k, v in out.items():
        if k != "descent": print(k, json.dumps(pool.tidy(v, 2)))
    for s, v in out["descent"].items(): print(s, {q: round(v[q], 3) for q in ("distance", "distance_by_chance", "p")}, {m: (round(x["real"], 2), round(x["random"], 2), round(x["p_all"], 2)) for m, x in v["moves"].items()})


if __name__ == "__main__": main()
