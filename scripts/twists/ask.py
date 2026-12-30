"""npm run -s twist -- pitches.json [--out file]      What a new pitch descends from, and which twist it is.

pitches.json: a list of { "id", "text" } or { "pitches": [...] }. Optional per pitch: "genres" (list), "parent" (id from
shows.json, to force the parent), "move" (the worded change, "Instead of ..., ..."), "twist_id" (from vocabulary.json).
A twist can only be read from words:
without "move" the answer has `to_write`, the exact question to give a fresh language model; put its "move" in the pitch
and ask again. `to_sort` is the question that has a model pick the twist id, better than the small classifier here. Subtracting vectors was tried and does not work (see README).
"""
import argparse, collections, json, os, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np
import coding, pool, words
from parents import unit
from pool import roster


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("file"); ap.add_argument("--out"); a = ap.parse_args()
    d = json.load(open(a.file)); P = d["pitches"] if isinstance(d, dict) else d
    if not P or not all(isinstance(p.get("id"), str) and isinstance(p.get("text"), str) for p in P): sys.exit("Expected a list of { id, text }, both strings.")
    m = np.load(os.path.join(pool.HERE, "model.npz")); meta = json.loads(str(m["meta"])); R = meta["shows"]; z = meta["z"]; at = {r["id"]: i for i, r in enumerate(R)}
    low = pool.mask.lower_counts([r["text"] for r in R])
    text = [roster.opening(t, pool.WORDS) for t in roster.masked([p["text"] for p in P], [p["id"] for p in P], low)]
    kinds = [[k for k, e in pool.GRE.items() if any(e.search(str(g)) for g in p.get("genres") or [])] for p in P]
    K = sorted({k for r in R for k in r["kinds"]}); tab = lambda l: np.array([[k in x for k in K] for x in l], float)
    G, H = tab([r["kinds"] for r in R]), tab(kinds); J = (H @ G.T) / np.maximum(1, H.sum(1)[:, None] + G.sum(1)[None] - H @ G.T)
    total = 1.5 * (J - z["genre"][0]) / z["genre"][1] * (H.sum(1)[:, None] > 0); plain = 0
    for name in ("minilm", "bge-small", "mpnet"):
        V = m["V_" + name].astype(float); mu = V.mean(0); V = unit(V - mu); Q = unit(pool.embed(name, [t or "something" for t in text]) - mu)
        S = V @ V.T; np.fill_diagonal(S, -9); hub = np.sort(S, 1)[:, -10:].mean(1); q = Q @ V.T; own = np.sort(q, 1)[:, -10:].mean(1)
        total = total + (2 * q - hub[None] - own[:, None] - z[name][0]) / z[name][1]; plain = plain + q / 3
    given = [p.get("move") for p in P]; out = []
    M = pool.embed("minilm", [g or "something" for g in given]); L = M @ m["W"].T + m["w0"]; L = np.exp(L - L.max(1, keepdims=True)); L /= L.sum(1, keepdims=True); cls = m["cls"]
    show = lambda j, s: dict(id=R[j]["id"], title=R[j]["title"], year=R[j]["year"], owner=R[j]["owner"], score=round(float(s), 3))
    for i, p in enumerate(P):
        o = [int(j) for j in np.argsort(-total[i])[:3]]; notes = []
        if p.get("parent") in at: o = [at[p["parent"]]] + [j for j in o if j != at[p["parent"]]][:2]
        elif p.get("parent"): notes.append("the parent named is not in the pool; the found one is used")
        if len(text[i].split()) < roster.SHORT: notes.append("too short after masking to say anything")
        r = dict(p, masked=text[i], parents=[dict(show(j, total[i, j]), how="given" if R[j]["id"] == p.get("parent") else "found") for j in o],
                 nearest=[show(j, plain[i, j]) for j in np.argsort(-plain[i])[:5]], notes=notes)
        name = lambda t: meta["labels"][meta["names"].index(t)]
        if p.get("twist_id") in meta["names"]: r["twist"] = dict(id=p["twist_id"], name=name(p["twist_id"]), how="given")
        elif given[i]:
            c = np.argsort(-L[i])[:2]; t = meta["names"][cls[c[0]]]
            r["twist"] = dict(id=t, name=name(t), how=f"read from the move by a small classifier, right {meta['read_right']:.0%} of the time on sentences it never saw", sure=round(float(L[i, c[0]]), 2), next=meta["names"][cls[c[1]]])
            r["to_sort"] = coding.SORT.format(n=1, book="\n".join(f"- {b['id']}: {b['name']}. {b['description']}" for b in meta["book"]), rows="1. " + given[i])
        else: r["twist"] = None; r["to_write"] = words.PROMPT.format(n=1, pairs=f"p001\nA: {R[o[0]]['text']}\nB: {text[i]}\n")
        out.append(r)
    s = json.dumps(dict(pool=len(R), trust="See scripts/twists/README.md: which twists hold, and how often the parent finder is right.", asked=out), indent=1, ensure_ascii=False)
    if a.out: open(a.out, "w").write(s + "\n"); print(f"{len(out)} pitches -> {a.out}")
    else: print(s)


if __name__ == "__main__": main()
