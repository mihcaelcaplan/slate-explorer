"""measure.py <data/generated> <data/roster> <checkout with the judge>   (called by score.mjs)

Measures every judged round and writes summary.json and public/data/generated.json.
Variety is measured with a second language model (mpnet), not the one the classifier reads, so a round that learned to
please the classifier cannot hide here. Every number has the same number for real shows beside it.
"""
import collections, glob, json, os, re, sys
import numpy as np

OUT, ROSTER, JUDGE = map(os.path.abspath, sys.argv[1:4])
sys.path.insert(0, os.path.join(JUDGE, "scripts", "axes"))
import roster
from roster import vectors, MODEL_DIR

rounds = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(OUT, "round-*.json")), key=lambda f: int(re.findall(r"(\d+)\.json", f)[0]))]
rounds = [r for r in rounds if all(p["verdict"] for p in r["pitches"])]
m = np.load(os.path.join(JUDGE, "scripts", "axes", "model.npz")); meta = json.loads(str(m["meta"]))
low = collections.Counter(meta["low"]); real_studio = np.array(meta["studio"]); ids = meta["ids"]; at = {i: k for k, i in enumerate(ids)}
raw = {d["id"]: d for d in roster.read(ROSTER)}
real_text = roster.masked([raw[i]["raw"] for i in ids], [raw[i]["world"] for i in ids], low, [raw[i]["title"] for i in ids])
P = [p for r in rounds for p in r["pitches"]]
V = vectors.embed("mpnet", [(t or "something")[:1500] for t in real_text + [p["verdict"]["masked"] for p in P]], MODEL_DIR, 4)
R, G = V[:len(ids)], dict(zip([p["id"] for p in P], V[len(ids):]))
RR = R @ R.T; np.fill_diagonal(RR, -1)
NEAR = np.sort(RR.max(1))
held = m["held"]; pct = np.array([(held < h).mean() for h in held])     # each real show's own place, judged unseen
AX = [a["id"] for a in meta["axes"]]
STOP = set("a an the and or but of to in on at by for from with as is are was be been has have had he she they it his her their its who whom which that this these those while when where after before into onto out up down over under about between through against not no one two three new other each own him them then than so if also still only both all some someone somewhere something group start begins begin becomes become finds find must takes take works work gets".split())
words = lambda t: {w for w in re.findall(r"[a-z]{4,}", t.lower())} - STOP
real_words = collections.Counter(w for t in real_text for w in words(t))
r3 = lambda x: round(float(x), 3)


def spread(X):
    """Mean distance between two shows of a set: 0 is all the same."""
    S = X @ X.T; n = len(X); return float(1 - (S.sum() - np.trace(S)) / (n * (n - 1)))


def closest(X):
    S = X @ X.T; np.fill_diagonal(S, -1); return S.max(1)


rng = np.random.default_rng(0)
def reference(mask, n=16, draws=400):
    pool = np.flatnonzero(mask); D = [rng.choice(pool, n, False) for _ in range(draws)]
    q = lambda v: {"mean": r3(np.mean(v)), "low": r3(np.quantile(v, .05)), "high": r3(np.quantile(v, .95))}
    return {"shows": int(mask.sum()), "variety": q([spread(R[d]) for d in D]), "nearest_in_batch": q([closest(R[d]).mean() for d in D]),
            "nearest_real": q([RR[d].max(1).mean() for d in D]), "apple_place": q([pct[d].mean() for d in D]),
            "lean_to_apple_second_model": q([LEAN[d].mean() for d in D]),
            "axis_mean": {a: r3(m["F"][mask, k].mean()) for k, a in enumerate(AX)}, "axis_spread": {a: r3(m["F"][mask, k].std()) for k, a in enumerate(AX)}}


# Not a classifier: how much closer, on average, a text is to Apple's shows than to HBO's, in the second model.
# If pitches climb the judge's score but not this, they learned the judge and not the studio.
A, H = real_studio == "apple", real_studio == "hbo"
def lean(X, own=None):
    S = X @ R.T
    if own is not None: S[np.arange(len(own)), own] = np.nan
    return np.nanmean(S[:, A], 1) - np.nanmean(S[:, H], 1)
LEAN = lean(R, np.arange(len(ids)))


refs = {"apple": reference(real_studio == "apple"), "hbo": reference(real_studio == "hbo"), "all": reference(real_studio != "")}
by_batch = {b: [p for p in r["pitches"] if p["batch"] == b] for r in rounds for b in r["batches"]}
batches = []
for r in rounds:
    for b, info in r["batches"].items():
        ps = by_batch[b]; X = np.stack([G[p["id"]] for p in ps]); S = X @ R.T; v = [p["verdict"] for p in ps]; t = info["target"]
        apple = np.array([x["studio"]["apple"] for x in v]); mine = {"apple": apple, "hbo": 1 - apple}.get(t)
        n = len(ps); cw = collections.Counter(w for p in ps for w in words(p["verdict"]["masked"]))
        shown = [at[i.split("/")[1]] for i in info["shown"]["premises"] if i.split("/")[1] in at]
        prev = info["shown"]["previous"]; prevX = np.stack([G[p["id"]] for p in by_batch[prev]]) if prev else None
        near = collections.Counter(x["nearest"][0]["title"] for x in v)
        row = dict(batch=b, round=r["round"], target=t, control=info["control"], n=n,
            intended=None if t is None else r3((mine > .5).mean() if t != "neither" else ((apple > .4) & (apple < .6)).mean()),
            apple_score=r3(apple.mean()), apple_place=r3(np.mean([x["studio"]["above_real_shows"] for x in v])),
            nearest_real_judge=r3(np.mean([x["nearest"][0]["sim"] for x in v])), onto_real_show=r3(np.mean([x["collapse"]["onto_real_show"] for x in v])),
            nearest_real=r3(S.max(1).mean()), nearest_in_batch=r3(closest(X).mean()), variety=r3(spread(X)),
            lean_to_apple_second_model=r3(lean(X).mean()), different_nearest_shows=len(near), nearest_shows=near.most_common(4),
            nearest_is_target_studio=None if t in (None, "neither") else r3(np.mean([x["nearest"][0]["studio"] == t for x in v])),
            axis_mean={a: r3(np.mean([x["axes"][a]["at"] for x in v])) for a in AX}, axis_spread={a: r3(np.std([x["axes"][a]["at"] for x in v])) for a in AX},
            words=[[w, r3(c / n), r3(real_words[w] / len(ids))] for w, c in cw.most_common(10) if c >= .25 * n])
        if shown:       # do pitches sit closer to the premises they were shown than to others from the same studios?
            rest = [k for k in range(len(ids)) if real_studio[k] in {real_studio[j] for j in shown} and k not in shown]
            row["pull_of_shown"] = r3(S[:, shown].mean() - S[:, rest].mean()); row["nearest_was_shown"] = r3(np.mean([k in shown for k in S.argmax(1)]))
            row["shown_share_of_studio"] = r3(len(shown) / (len(shown) + len(rest)))
        if prev: row["kept_from_last_round"] = r3((X @ prevX.T).max(1).mean())
        ref = refs.get(t, refs["all"])
        row["collapsed_onto_itself"] = bool(row["variety"] < ref["variety"]["low"]); row["collapsed_onto_real"] = bool(row["nearest_real"] > ref["nearest_real"]["high"])
        batches.append(row)

evidence = {"tag": "calculated", "method": f"{rounds[-1]['judge']['trust']} Variety and closeness from all-mpnet-base-v2 vectors of masked text; real shows drawn 400 times, 16 at a time."}
json.dump({"judge": rounds[-1]["judge"], "axes": meta["axes"], "real": refs, "batches": batches, "evidence": evidence}, open(os.path.join(OUT, "summary.json"), "w"), indent=1, ensure_ascii=False)
app = os.path.join(OUT, "generated.json") if os.environ.get("GENERATED_DIR") else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "public", "data", "generated.json")
json.dump([{**{k: p[k] for k in ("id", "target", "round", "control", "batch", "text", "layers", "evidence")}, "verdict": {k: x for k, x in p["verdict"].items() if k != "masked"}} for p in P], open(app, "w"), indent=1, ensure_ascii=False)
print(f"{'batch':26}{'intended':>9}{'apple':>7}{'place':>7}{'near real':>10}{'in batch':>9}{'variety':>8}{'kept':>6}  collapse")
for k, x in refs.items(): print(f"{'REAL ' + k:26}{'':9}{'':7}{x['apple_place']['mean']:7}{x['nearest_real']['mean']:10}{x['nearest_in_batch']['mean']:9}{x['variety']['mean']:8}   limits: real > {x['nearest_real']['high']}, variety < {x['variety']['low']}")
for x in batches: print(f"{x['batch']:26}{str(x['intended']):>9}{x['apple_score']:7}{x['apple_place']:7}{x['nearest_real']:10}{x['nearest_in_batch']:9}{x['variety']:8}{str(x.get('kept_from_last_round','')):>6}  {'itself ' if x['collapsed_onto_itself'] else ''}{'real' if x['collapsed_onto_real'] else ''}")
