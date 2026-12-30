"""The control: do episode plot summaries match the hand-scored feelings as well as reviews do? -> data/reviews/control.json"""
import glob, json, os
import numpy as np
import find as F, measure as M
from sort import MODELS
K, V, mask, FE = M.K, M.vectors, M.mask, list(M.FEEL)


def names_out(texts, shows):
    out = mask.mask_names(texts, list(shows), mask.ner(texts, MODELS)); return [" ".join(t.split()[:200]) for t in out]


def read(texts, shows, ids, m):
    """Each show's closeness to a plain sentence for each feeling: the mean of its closest quarter of passages."""
    praise = V.embed(m, M.GOOD, MODELS, 4).mean(0) - V.embed(m, M.BAD, MODELS, 4).mean(0)
    sim = M.without(V.embed(m, texts, MODELS, 4), [praise]) @ M.without(V.embed(m, list(M.FEEL.values()), MODELS, 4), [praise]).T
    T = np.array([np.sort(sim[shows == s], 0)[-max(3, (shows == s).sum() // 4):].mean(0) for s in ids]); return T - T.mean(1, keepdims=True)


def main():
    raw = json.load(open(os.path.join(F.CACHE, "passages.json"))); rs = np.load(os.path.join(M.OUT, "vectors.npz"))["show"]
    plots = [(d["show"], p["text"]) for f in sorted(glob.glob(os.path.join(F.ROOT, "data/corpus/wikipedia/*.json"))) for d in [json.load(open(f))] for p in d["passages"] if p["season"] == 1]
    ps = np.array([a for a, _ in plots]); ids = sorted(set(rs) & set(ps)); js = lambda k, s: json.load(open(os.path.join(F.ROOT, f"data/{k}/{s}.json")))
    H = np.array([[js("feelings", s)["periods"][0]["elements"][e]["score"] for e in FE] for s in ids], float)
    comic = np.array([any(w in js("shows", s)["layers"]["genre"].lower() for w in ("comed", "comic", "satire")) for s in ids], float)
    R, P = names_out([" ".join(t.split()[:200]) for t in raw], rs), names_out([t for _, t in plots], ps); rank = lambda x: K.rank(x[:, None])[:, 0]; out = {}
    for m in ("minilm", "bge-small"):
        a, b = read(R, rs, ids, m), read(P, ps, ids, m); rng = np.random.default_rng(0); h = K.rank(H)
        rho = lambda T: np.diag(K.rank(T).T @ h); gap = lambda x, y: float((rho(x) - rho(y)).mean())
        # which source matches better, on average over shows left in or out
        boot = [(lambda i: (np.diag(K.rank(a[i]).T @ K.rank(H[i])) - np.diag(K.rank(b[i]).T @ K.rank(H[i]))))(rng.choice(len(ids), len(ids) * 3 // 4, replace=False)) for _ in range(1000)]
        part = {}
        for e in FE:
            i = FE.index(e); x, y, c = rank(a[:, i]), rank(H[:, i]), rank(comic); part[e] = (x @ y - (x @ c) * (y @ c)) / np.sqrt((1 - (x @ c) ** 2) * (1 - (y @ c) ** 2))
        out[m] = dict(reviews=dict(zip(FE, rho(a))), plots=dict(zip(FE, rho(b))), reviews_mean=rho(a).mean(), plots_mean=rho(b).mean(), reviews_ahead_share_of_draws=dict(zip(FE, (np.array(boot) > 0).mean(0))), reviews_with_comedy_label_held_fixed=part)
    res = dict(evidence=dict(tag="calculated", method="Rank correlation across shows between closeness to a plain sentence for each feeling and the first-period hand score. Names masked, praise direction removed. Draws leave out a quarter of the shows."),
               caution="The hand scores were written by language models that may have read these reviews in training, so agreement is not independent proof.", shows=ids, comedies=int(comic.sum()), models=out)
    json.dump(K.tidy(res), open(os.path.join(M.OUT, "control.json"), "w"), indent=1); [print(m, {k: v for k, v in K.tidy(o).items()}) for m, o in out.items()]


if __name__ == "__main__": main()
