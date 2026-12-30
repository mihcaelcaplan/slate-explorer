"""Which pairs we look at: every child with its found (or stated) parent, and the same child with a random earlier show."""
import collections, json, os
import numpy as np
import parents, pool

LEAST = 30                      # a show with fewer earlier shows than this has no fair choice of parent
CHOSEN = "three models and genre"


def about_pool(R):
    return dict(shows=len(R), by_owner=dict(collections.Counter(r["owner"] for r in R).most_common()), wide=any(r["source"] == "pool" for r in R))


def setup(limit=None):
    R = pool.load(); B = pool.before(R); F, V = parents.finders(R, B); lin, lost = parents.stated(R)
    S = F[CHOSEN]; kids = np.flatnonzero(B.sum(1) >= LEAST)
    found = {int(c): [int(p) for p in np.argsort(-S[c])[:parents.TOP]] for c in kids}
    rng = np.random.default_rng(7)
    # Seeded by the child's id, so the draw does not move for one show when others are added, unless its pool grew.
    other = {}
    for c in kids:
        g = np.random.default_rng(int.from_bytes(R[c]["id"].encode()[-6:], "big")); o = [p for p in np.flatnonzero(B[c]) if p not in found[c]]
        other[int(c)] = int(g.choice(o))        # drawn from what came before, so it changes when the pool grows; settle the pool first
    # A blind reader's choice from the finder's shortlist beats the finder; a stated origin beats both. `parent` is the one the twist is worded against; `ranked` is what we publish.
    at = {r["id"]: i for i, r in enumerate(R)}; f = os.path.join(pool.OUT, "picks.json"); picks = json.load(open(f)) if os.path.exists(f) else {}; ranked, fit = {}, {}
    for c in found:
        x = picks.get(R[c]["id"]); read = [at[p] for p in (x["best"], x["second"]) if p in at and B[c, at[p]]] if x else []; fit[c] = x["fit"] if x else None
        first = sorted(lin.get(c, {}), key=lambda p: -S[c, p])[:1]
        L = [(p, "stated: " + lin[c][p]) for p in first] + [(p, "read") for p in read] + [(p, "found") for p in found[c]]
        ranked[c] = [q for i, q in enumerate(L) if q[0] not in [z[0] for z in L[:i]]][:parents.TOP]
    return dict(R=R, B=B, F=F, V=V, z=parents.Z, lin=lin, lost=lost, kids=[int(c) for c in kids], found=found, random=other, ranked=ranked, fit=fit, picks=picks, parent={c: r[0][0] for c, r in ranked.items()})


SINCE, MANY, CONTROLS = 1990, 1000, 300


def sample(d):
    """Which shows get a worded twist: every roster show, every show with a stated parent, and an even draw of the rest of
    the pool since 1990 (no pages for children), the same share from every network. Fixed by a hash of the id, so it only grows."""
    import hashlib
    R = d["R"]; rank = lambda c: hashlib.sha1(("s" + R[c]["id"]).encode()).hexdigest()
    must = [c for c in d["kids"] if R[c]["source"] == "roster" or c in d["lin"]]
    rest = sorted((c for c in d["kids"] if c not in set(must) and R[c]["year"] >= SINCE and "family" not in R[c]["kinds"] and not R[c]["owner"].startswith("_")), key=rank)
    return must + rest[:max(0, MANY - len(must))]


def plan():
    """Every sampled show against its parent; the first ones also against a random earlier show."""
    d = setup(); S = sample(d); order = np.random.default_rng(1).permutation(len(S)) if len(S) < CONTROLS else sorted(range(len(S)), key=lambda i: hash_of(d["R"][S[i]]["id"]))
    return d["R"], [(c, d["parent"][c], "real") for c in S] + [(S[i], d["random"][S[i]], "random") for i in order[:CONTROLS]]


def hash_of(t):
    import hashlib
    return hashlib.sha1(("c" + t).encode()).hexdigest()
