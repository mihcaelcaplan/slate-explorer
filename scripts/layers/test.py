"""Do layer texts put shows by one maker, and sequels and spin-offs, closer together than other ways of comparing?
  python scripts/layers/test.py sets.json rows.json name=texts.json [name=texts.json ...]
Primary measure, fixed before any result: the share of same-maker shows among a show's nearest 20, on the same shows for every way.
Beside it: how often a same-maker show is closer than a random one (0.5 = chance). Ranges: makers drawn again 2,000 times.
Related pages (sequels, spin-offs) never count as "same maker"; they are scored on their own.
"""
import collections, json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "axes")]
import source, roster
from roster import vectors, MODEL_DIR
LAYERS = ["hook", "genre", "engine", "character_question", "theme"]; GENRE = 0.6


plain = lambda g: re.sub(r" (?:(?:television|tv) )?(?:series|drama)$", "", str(g).lower()).strip()


def genre_sim(rows, R):
    """as src/core/taste-maths.js: genres as unit rows, a genre few shows carry counts for more (counted over the whole pool)"""
    count = collections.Counter(g for d in R.values() for g in {plain(g) for g in d.get("genres") or []}); names = sorted(count); X = np.zeros((len(rows), len(names)))
    for i, r in enumerate(rows):
        for g in {plain(g) for g in r["genres"]}: X[i, names.index(g)] = np.log(len(R) / count[g])
    X /= np.maximum(1e-9, np.linalg.norm(X, axis=1, keepdims=True)); return X @ X.T


def score(sim, groups, skip, top, seed=0):
    """per group: share of partners in the nearest `top`, and the chance a partner beats a random show"""
    n = len(sim); jitter = np.random.default_rng(seed).random((n, n)) * 1e-9; sim = sim + jitter; near, auc = [], []
    for g in groups:
        a, b = [], []
        for i in g:
            others = [j for j in range(n) if j != i and (j in g or j not in skip[i])]
            order = sorted(others, key=lambda j: -sim[i, j]); rest = [j for j in others if j not in g]
            for j in g:
                if j == i: continue
                a.append(order.index(j) < top); b.append(np.mean(sim[i, j] > sim[i, rest]))
        near.append(np.mean(a)); auc.append(np.mean(b))
    return np.array(near), np.array(auc)


def main():
    sets, rows = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])); at = {r["u"]: i for i, r in enumerate(rows)}; R = source.records(); K = source.kin(R)
    skip = [{at[v] for v in K[r["u"]] if v in at} for r in rows]; M = [[at[u] for u in us] for _, us in sets["makers"]]; P = [[at[u] for u in p] for p in sets["pairs"]]
    emb = lambda t: vectors.embed("minilm", [x or "nothing recorded" for x in t], MODEL_DIR, 4).astype(float); cos = lambda X: X @ X.T
    G = genre_sim(rows, R); ids = [r["u"] for r in rows]; titles = [R[u]["title"] for u in ids]
    raw = roster.masked([R[u].get("opening_text") or R[u].get("premise_text") or "" for u in ids], ids, titles=titles); full = roster.masked([r["text"] for r in rows], ids, titles=titles)
    S = {"genre labels": G, "35 words": cos(emb([" ".join(t.split()[:35]) for t in raw])), "120 words": cos(emb([" ".join(t.split()[:120]) for t in full]))}
    S["genre labels read as text"] = cos(emb([", ".join(r["genres"]) for r in rows]))
    for a in sys.argv[3:]:
        name, f = a.split("=", 1); T = {x["n"]: x for x in json.load(open(f))}; T = [T[r["n"]] for r in rows]
        S[f"{name} whole"] = cos(emb([" ".join(t[l] for l in LAYERS).strip() for t in T])); each = {l: cos(emb([t[l] for t in T])) for l in LAYERS}
        both = {l: np.outer(h, h) for l in LAYERS for h in [np.array([bool(t[l].strip()) for t in T], float)]}  # an empty layer matches nothing
        for l in LAYERS: each[l] = each[l] * both[l]
        S[f"{name} five layers"] = sum(each.values()) / np.maximum(1, sum(both.values())); S |= {f"{name}: {l}": each[l] for l in LAYERS}
    S |= {f"{k} + genre labels": v + GENRE * G for k, v in list(S.items()) if ":" not in k and not k.startswith("genre labels")}
    rng = np.random.default_rng(1); draw = rng.integers(0, len(M), (2000, len(M))); out = {}; base = {}
    for k, s in S.items():
        near, auc = score(s, M, skip, 20); pn, pa = score(s, P, [set()] * len(rows), 20); base[k] = near
        ci = lambda v: [round(float(x), 3) for x in np.quantile(v[draw].mean(1), [.05, .95])]
        out[k] = dict(maker_top20=round(float(near.mean()), 3), range=ci(near), maker_beats_random=round(float(auc.mean()), 3), auc_range=ci(auc), kin_top20=round(float(pn.mean()), 3), kin_beats_random=round(float(pa.mean()), 3))
    chance = 20 / (len(rows) - 1); print(f"{len(rows)} shows, {len(M)} makers, {len(P)} related pairs; chance in nearest 20: {chance:.3f}")
    for k, v in out.items(): print(f"{k:36s}", v)
    diff = lambda a, b: [round(float(x), 3) for x in (lambda d: [d.mean(), *np.quantile(d[draw].mean(1), [.05, .95])])(base[a] - base[b])]
    names = [a.split("=")[0] for a in sys.argv[3:]]; against = {f"{n} whole minus {b}": diff(f"{n} whole", b) for n in names for b in ("35 words", "120 words", "genre labels", "genre labels read as text")} | {f"{n} whole + genre labels minus genre labels": diff(f"{n} whole + genre labels", "genre labels") for n in names} | {f"{n}: genre minus genre labels read as text": diff(f"{n}: genre", "genre labels read as text") for n in names} | {f"{n} whole + genre labels minus 35 words + genre labels": diff(f"{n} whole + genre labels", "35 words + genre labels") for n in names}
    for k, v in against.items(): print(f"{k:60s}", v)
    auc = lambda a, b: (lambda d: [round(float(x), 3) for x in (d.mean(), *np.quantile(d[draw].mean(1), [.05, .95]))])(score(S[a], M, skip, 20)[1] - score(S[b], M, skip, 20)[1])
    for n in names: against[f"{n} whole beats random more often than genre labels"] = auc(f"{n} whole", "genre labels"); against[f"{n} whole beats random more often than genre read as text"] = auc(f"{n} whole", "genre labels read as text")
    for k in list(against)[-2 * len(names):]: print(f"{k:60s}", against[k])
    json.dump(dict(shows=len(rows), makers=len(M), related_pairs=len(P), chance=round(chance, 3), ways=out, against=against), open(os.path.join(os.path.dirname(sys.argv[2]), "result.json"), "w"), indent=1)


if __name__ == "__main__": main()
