"""Does a child show play like its parent, to the critics who reviewed both? -> data/reviews/alike.json

For each link (child, parent) every other show is ranked by how near its reviews are to the child's. 1 means the parent is the
nearest of all, 0.5 is chance. Passages that name the other show are left out, or the comparison would find itself. Run twice:
against all shows, and only against shows of the parent's own kind (comedy or drama), since a parent and a child mostly share that.
"""
import collections, json, os, re
os.environ.setdefault("OMP_NUM_THREADS", "4")
import numpy as np
import find as F, measure as M, control as C

WORLD = [("star-city", "for-all-mankind"), ("a-knight-of-the-seven-kingdoms", "house-of-the-dragon"), ("a-knight-of-the-seven-kingdoms", "game-of-thrones"), ("house-of-the-dragon", "game-of-thrones"),
         ("creature-commandos", "peacemaker"), ("lanterns", "peacemaker"), ("lanterns", "creature-commandos")]
CRITIC = [("star-city", "chernobyl"), ("a-knight-of-the-seven-kingdoms", "andor"), ("the-last-of-us", "the-walking-dead"), ("the-last-of-us", "the-leftovers"), ("slow-horses", "the-americans"),
          ("pluribus", "the-good-place"), ("pluribus", "better-call-saul"), ("pluribus", "severance"), ("sunny", "the-flight-attendant"), ("somebody-somewhere", "one-mississippi"), ("somebody-somewhere", "baskets"),
          ("the-penguin", "daredevil"), ("succession", "veep"), ("industry", "succession"), ("industry", "girls"), ("shrinking", "ted-lasso"), ("winning-time", "for-all-mankind")]
COMIC = {"the-good-place", "baskets", "one-mississippi", "veep", "girls", "peacemaker", "creature-commandos", "the-flight-attendant"}      # judged, for shows without a file in data/shows
X = json.load(open(os.path.join(F.HERE, "extra.json")))["shows"]


def info(s):
    if s in X: return X[s][0], s in COMIC
    d = json.load(open(os.path.join(F.ROOT, f"data/shows/{s}.json"))); return d["title"], any(w in d["layers"]["genre"].lower() for w in ("comed", "comic", "satire"))


def main():
    P = json.load(open(os.path.join(F.CACHE, "passages_all.json"))); n = collections.Counter(p[0] for p in P); P = [p for p in P if n[p[0]] >= 8]
    sh = np.array([p[0] for p in P]); ids = sorted(set(sh)); title = {s: info(s)[0] for s in ids}; comic = np.array([info(s)[1] for s in ids])
    T = C.names_out([" ".join(p[2].split()[:200]) for p in P], sh); links = [(k, a, b) for k, v in (("same world", WORLD), ("named by a critic", CRITIC)) for a, b in v if a in ids and b in ids]
    # subject control: words that belong to one show, or to the linked pair together, are blanked before the passages are read
    base_own = M.mask.own_words(T, sh); T1 = M.mask.mask_words(T, base_own); pair = {}
    for _, a, b in links:
        both = np.where((sh == a) | (sh == b), a + "+" + b, sh); pair[a, b] = M.mask.mask_words(T, M.mask.own_words(T, both) | base_own)
    names = lambda i, t: bool(re.search(rf"\b{re.escape(t)}\b", P[i][2])); at = {s: k for k, s in enumerate(ids)}
    drop = {(a, b): np.array([(sh[i] == a and names(i, title[b])) or (sh[i] == b and names(i, title[a])) for i in range(len(P))]) for _, a, b in links}; res = {}
    for m in ("minilm", "bge-small"):
        praise = M.vectors.embed(m, M.GOOD, C.MODELS, 4).mean(0) - M.vectors.embed(m, M.BAD, C.MODELS, 4).mean(0); V = M.without(M.vectors.embed(m, T, C.MODELS, 4), [praise])
        bare = lambda t: M.without(M.vectors.embed(m, t, C.MODELS, 4), [praise]); V1 = bare(T1); mean1 = V1.mean(0); VP = {}
        for k, t in pair.items():
            v = V1.copy(); new = [i for i in range(len(t)) if t[i] != T1[i]]
            if new: v[new] = bare([t[i] for i in new])
            VP[k] = v
        sim = V @ M.without(M.vectors.embed(m, list(M.FEEL.values()), C.MODELS, 4), [praise]).T; mean = V.mean(0)
        def feel(keep):
            t = np.array([np.sort(sim[(sh == s) & keep], 0)[-max(3, ((sh == s) & keep).sum() // 4):].mean(0) for s in ids]); t = t - t.mean(1, keepdims=True); return (t - t.mean(0)) / t.std(0)
        def whole(keep):
            t = np.array([V[(sh == s) & keep].mean(0) - mean for s in ids]); return t / np.linalg.norm(t, axis=1, keepdims=True)
        def subject_out(keep, k=None):
            v = VP[k]; t = np.array([v[(sh == s) & keep].mean(0) - mean1 for s in ids]); return t / np.linalg.norm(t, axis=1, keepdims=True)
        for way, f in (("ten feelings", feel), ("whole passage", whole), ("whole passage, the pair's own words blanked", subject_out)):
            for only in (False, True):
                got, rng = {}, np.random.default_rng(0); near = {}
                for kind, a, b in links:
                    t = f(~drop[a, b], (a, b)) if f is subject_out else f(~drop[a, b]); d = np.linalg.norm(t - t[at[a]], axis=1); pool = [i for i in range(len(ids)) if i not in (at[a], at[b]) and (not only or comic[i] == comic[at[b]])]
                    got[a, b] = float(np.mean(d[pool] > d[at[b]]) + np.mean(d[pool] == d[at[b]]) / 2)
                    # by chance: another show of the pool in the parent's place, the same stand-in wherever that parent recurs
                    near[a, b] = d
                def draw():
                    out = []; stand = {}
                    for _, a, b in links:
                        if b not in stand: stand[b] = rng.choice([i for i in range(len(ids)) if not only or comic[i] == comic[at[b]]])
                        q = stand[b]; d = near[a, b]
                        if q == at[a]: continue
                        pool = [i for i in range(len(ids)) if i not in (at[a], q) and (not only or comic[i] == comic[at[b]])]; out.append((_, np.mean(d[pool] > d[q])))
                    return out
                null = [draw() for _ in range(2000)]; row = {}
                for kind in ("all links", "same world", "named by a critic"):
                    pick = lambda k: kind == "all links" or k == kind
                    real = np.mean([got[a, b] for k, a, b in links if pick(k)]); z = np.array([np.mean([x for k, x in d if pick(k)]) for d in null if any(pick(k) for k, _ in d)])
                    row[kind] = dict(mean=round(float(real), 2), p=round(float((1 + (z >= real).sum()) / (len(z) + 1)), 3), links=sum(pick(k) for k, *_ in links), chance_90=[round(float(x), 2) for x in np.quantile(z, [.05, .95])])
                row["each"] = {f"{a} < {b}": round(v, 2) for (a, b), v in got.items()}
                res[f"{m}, {way}, against {'the same kind' if only else 'all shows'}"] = row
    out = dict(evidence=dict(tag="calculated", method="See scripts/reviews/alike.py. Shows with at least 8 passages from the eight open outlets; names masked and the praise direction removed; passages naming the other show left out."),
               links=[dict(child=a, parent=b, kind=k, passages_left_out=int(drop[a, b].sum())) for k, a, b in links], shows={s: dict(passages=n[s], comedy=bool(c)) for s, c in zip(ids, comic)}, tests=res)
    json.dump(out, open(os.path.join(M.OUT, "alike.json"), "w"), indent=1)
    print({f"{a} < {b}": sorted(M.mask.own_words(T, np.where((sh == a) | (sh == b), "+", sh)).keys() - base_own.keys())[:12] for _, a, b in links})
    print(len(ids), "shows", [s for s in n if n[s] < 8], sum(d.sum() for d in drop.values()), "passages left out")
    for k, v in res.items(): print(k, {a: (b["mean"], b["p"], b["chance_90"]) for a, b in v.items() if a != "each"})
    for k in links: print(k, [v["each"][f"{k[1]} < {k[2]}"] for v in res.values()])


if __name__ == "__main__": main()
