"""Do linked shows read alike in tone? A first look with the few pairs inside the 24 -> data/reviews/alike.json"""
import json, os
import numpy as np
import find as F, measure as M, control as C
PAIRS = {"spin-off or same world": [("star-city", "for-all-mankind"), ("a-knight-of-the-seven-kingdoms", "house-of-the-dragon")],
         "named by a critic": [("shrinking", "ted-lasso"), ("winning-time", "for-all-mankind"), ("pluribus", "severance")]}
raw = json.load(open(os.path.join(F.CACHE, "passages.json"))); sh = np.load(os.path.join(M.OUT, "vectors.npz"))["show"]; ids = sorted(set(sh)); T0 = C.names_out([" ".join(t.split()[:200]) for t in raw], sh)
iu = np.triu_indices(len(ids), 1); out = {}; allp = [p for v in PAIRS.values() for p in v]
for m in ("minilm", "bge-small"):
    T = C.read(T0, sh, ids, m); T = (T - T.mean(0)) / T.std(0); D = np.sqrt(((T[:, None] - T[None]) ** 2).sum(-1)); d = D[iu]
    pc = {f"{a} / {b}": round(float((d > D[ids.index(a), ids.index(b)]).mean()), 2) for a, b in allp}; rng = np.random.default_rng(0)
    real = np.mean(list(pc.values())); null = [np.mean([(d > D[x, y]).mean() for x, y in (rng.choice(len(ids), 2, replace=False) for _ in allp)]) for _ in range(5000)]
    out[m] = dict(closer_than_this_share_of_pairs=pc, mean=float(real), p=float((1 + sum(n >= real for n in null)) / 5001))
res = dict(evidence=dict(tag="calculated", method="Distance between shows on the ten-feeling reading of their reviews; for each linked pair, the share of all pairs that are further apart. 0.5 is chance."), caution="Five pairs cannot settle this. The test is here so it can be rerun when more linked shows have reviews.", pairs={k: [list(p) for p in v] for k, v in PAIRS.items()}, models=out)
json.dump(res, open(os.path.join(M.OUT, "alike.json"), "w"), indent=1); print(json.dumps(out, indent=0))
