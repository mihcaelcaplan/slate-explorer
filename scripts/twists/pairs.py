"""Which pairs we look at: every child with its found (or stated) parent, and the same child with a random earlier show."""
import collections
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
        other[int(c)] = int(g.choice(o))
    # A stated origin beats a found one. `parent` is the one the twist is worded against; `ranked` is what we publish.
    ranked = {}
    for c in found:
        first = sorted(lin.get(c, {}), key=lambda p: -S[c, p])[:1]
        ranked[c] = [(p, "stated: " + lin[c][p]) for p in first] + [(p, "found") for p in found[c] if p not in first][:parents.TOP - len(first)]
    return dict(R=R, B=B, F=F, V=V, z=parents.Z, lin=lin, lost=lost, kids=[int(c) for c in kids], found=found, random=other, ranked=ranked, parent={c: r[0][0] for c, r in ranked.items()})


def plan():
    d = setup()
    return d["R"], [(c, d["found"][c][0], "real") for c in d["kids"]] + [(c, d["parent"][c], "stated") for c in d["kids"] if d["parent"][c] != d["found"][c][0]] + [(c, d["random"][c], "random") for c in d["kids"]]
