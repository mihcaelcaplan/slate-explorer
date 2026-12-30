"""casting.py   Do shows with close stories cast the same kind of lead?   Writes data/proposals/casting-test.json.

For every real show with a known kind of first-billed lead: how often do its five nearest shows (the twist lane's three
models, the same nearness the proposals use) have that kind, against the same with the kinds dealt out again 2,000 times.
Reads data/cast/profiles.json only: kinds, no names.
"""
import json, os
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")); OUT = os.path.join(ROOT, "data", "proposals", "wide")
cast = json.load(open(os.path.join(ROOT, "data/cast/profiles.json")))["shows"]
UNKNOWN = {None, "no page of their own", "work before not listed", "working actor, earlier main parts not stated"}
m = np.load(os.path.join(ROOT, "scripts/twists/model.npz")); ids = [r["id"] for r in json.loads(str(m["meta"]))["shows"]]; S = 0
for k in ("minilm", "bge-small", "mpnet"):
    V = m["V_" + k].astype(float); V = V - V.mean(0); V /= np.linalg.norm(V, axis=1, keepdims=True); S = S + V @ V.T / 3
ok = [i for i, s in enumerate(ids) if s in cast and cast[s]["first_lead"] not in UNKNOWN and not cast[s]["billing_alphabetical"]]
S0 = S.copy(); S = S[np.ix_(ok, ok)]; np.fill_diagonal(S, -9); near = np.argsort(-S, 1)[:, :5]
def shuffle(y, inside, rng):
    if inside is None: return rng.permutation(y)
    q = y.copy()
    for g in set(inside): k = np.flatnonzero(np.array(inside) == g); q[k] = y[rng.permutation(k)]
    return q
def test(y, inside=None):   # inside: deal only within these groups, so what the groups explain does not count
    y = np.array(y); real = float((y[near] == y[:, None]).mean()); rng = np.random.default_rng(0)
    deal = [float((q[near] == q[:, None]).mean()) for q in (shuffle(y, inside, rng) for _ in range(2000))]
    return {"same_kind": round(real, 3), "by_chance": round(float(np.mean(deal)), 3), "p": round((1 + sum(d >= real for d in deal)) / 2001, 4)}
full_S, full_ids = S0, ids
def shapes():
    k = [i for i, s in enumerate(full_ids) if s in cast and cast[s].get("shape")]; D = full_S[np.ix_(k, k)].copy(); np.fill_diagonal(D, -9); return np.argsort(-D, 1)[:, :5], [cast[full_ids[i]]["shape"] for i in k]
def test_shape():
    global near
    keep, (near, y) = near, shapes(); t = {"shows": len(y), **test(y)}; near = keep; return t
r = {"shows": len(ok), "shape_of_cast": test_shape(), "kind_of_lead": test([cast[ids[i]]["first_lead"] for i in ok]),
     "mostly_film_or_not": test(["film" in cast[ids[i]]["first_lead"] for i in ok]),
     "film_or_not_with_comedy_held_fixed": test(["film" in cast[ids[i]]["first_lead"] for i in ok], [cast[ids[i]]["comedy"] for i in ok]),
     "share_film": round(float(np.mean(["film" in cast[ids[i]]["first_lead"] for i in ok])), 3),
     "evidence": {"tag": "calculated", "method": "Five nearest shows by story, against 2,000 deals of the same kinds."}}
json.dump(r, open(os.path.join(OUT, "casting-test.json"), "w"), indent=1); print(json.dumps(r, indent=1))
