"""voice.py <pitches.json> <out.json>   Does a parent and a twist break the generator's one voice?

For every batch, with the same measures as scripts/generate/measure.py and the same second model (mpnet, masked text):
  variety        mean distance between two pitches of the batch; random draws of 16 real shows beside it
  voice          how much closer the pitches sit to the earlier unprompted batch (round 0 of scripts/generate, r0-nothing)
                 than to real shows. 0 would be a real show's own place.
  across         mean distance between this batch and every other batch of the same arm
  apple_place    where the judge puts them; one voice showed as 0.72 to 0.87 whatever was asked
"""
import json, os, sys
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts", "axes"))
import collections, roster
from roster import vectors, MODEL_DIR
d = json.load(open(sys.argv[1])); P = d["pitches"]
m = np.load(os.path.join(ROOT, "scripts", "axes", "model.npz")); meta = json.loads(str(m["meta"])); low = collections.Counter(meta["low"])
raw = {x["id"]: x for x in roster.read(None)}; ids = [i for i in meta["ids"] if i in raw]
real = roster.masked([raw[i]["raw"] for i in ids], [raw[i]["world"] for i in ids], low, [raw[i]["title"] for i in ids])
old = [p["text"] for p in json.load(open(os.path.join(ROOT, "data/generated/round-0.json")))["pitches"] if p["batch"] == "r0-nothing"]
new = roster.masked([p["text"] for p in P] + old, [p["id"] for p in P] + ["old"] * len(old), low)
E = vectors.embed("mpnet", [(t or "something")[:1500] for t in real + new], MODEL_DIR, 4)
R, G, O = E[:len(real)], E[len(real):len(real) + len(P)], E[len(real) + len(P):]
mini = vectors.embed("minilm", [t or "something" for t in new[:len(P)]], MODEL_DIR, 4)
score = (mini - m["mu"]) @ m["w"]; place = np.array([(m["held"] < x).mean() for x in score])
r3 = lambda x: round(float(x), 3)
def spread(X): S = X @ X.T; n = len(X); return float(1 - (S.sum() - np.trace(S)) / (n * (n - 1)))
rng = np.random.default_rng(0); D = [rng.choice(len(R), 16, False) for _ in range(400)]
voice = lambda X: (X @ O.T).mean(1) - (X @ R.T).mean(1)
rv = voice(R); q = lambda v: {"mean": r3(np.mean(v)), "low": r3(np.quantile(v, .05)), "high": r3(np.quantile(v, .95))}
batch = np.array([p["batch"] for p in P]); arm = {p["batch"]: p["arm"] for p in P}
out = {"real": {"variety": q([spread(R[x]) for x in D]), "voice": q([rv[x].mean() for x in D]), "place_spread": q([m["held"].argsort().argsort()[x].std() / len(m["held"]) for x in [rng.choice(len(m["held"]), 16, False) for _ in range(400)]])}, "batches": {}}
for b in dict.fromkeys(batch):
    X = G[batch == b]; others = [c for c in dict.fromkeys(batch) if arm[c] == arm[b] and c != b]
    out["batches"][b] = {"arm": arm[b], "variety": r3(spread(X)), "voice": r3(voice(X).mean()), "nearest_real": r3((X @ R.T).max(1).mean()), "apple_place": r3(place[batch == b].mean()), "place_spread": r3(place[batch == b].std()),
                         "across": r3(np.mean([1 - (X @ G[batch == c].T).mean() for c in others])) if others else None}
# The same cell twice: how alike are two pitches for one cell, against two pitches for different cells?
k = {}
for i, p in enumerate(P):
    if p["kind"]: k.setdefault((p["arm"], p["kind"], p["twist"]), []).append(i)
same = [float(G[a] @ G[b]) for v in k.values() if len(v) == 2 for a, b in [v]]
if same: out["same_cell_twice"] = {"closeness": r3(np.mean(same)), "pairs": len(same)}
out["evidence"] = {"tag": "calculated", "method": "all-mpnet-base-v2 vectors of masked text; real shows from the two rosters drawn 400 times, 16 at a time; judge from scripts/axes."}
json.dump(out, open(sys.argv[2], "w"), indent=1)
print(f"{'batch':16}{'variety':>8}{'voice':>7}{'near':>6}{'place':>7}{'spread':>7}{'across':>7}")
print("REAL", out["real"])
for b, x in out["batches"].items(): print(f"{b:16}{x['variety']:8}{x['voice']:7}{x['nearest_real']:6}{x['apple_place']:7}{x['place_spread']:7}{str(x['across']):>7}")
print("same cell twice", out.get("same_cell_twice"))
