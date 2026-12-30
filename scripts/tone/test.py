"""Which feelings can be read from text at all? -> data/tone/tests.json"""
import glob, json, os, re, time, warnings
warnings.filterwarnings("ignore")
import numpy as np
import reader as T, views

FE, NEUTRAL = T.FEELINGS, len(T.PROBES["neutral"])
# Said before looking: which listed genres each feeling should go with. The genre words themselves are cut from the text.
EXPECT = {"amusement": "comed|sitcom|satir", "dread": "horror|psychological|supernatural|dystop|post-apoc", "wonder": "science fiction|sci-fi|fantasy|superhero", "tension": "thriller|crime|spy|action|espionage", "longing": "romance|romantic", "warmth": "comed|family|romance|romantic", "anger": "crime|political|legal", "grief": None, "hope": None, "shame": None}


def own(sim, neutral):
    """A show's reading of a feeling, against its own mean over the ten: how a text is written shifts all ten together."""
    base = sim.mean(-1).mean(1, keepdims=True) if sim.ndim == 3 else sim.mean(1, keepdims=True)
    return (sim - base[..., None] if sim.ndim == 3 else sim - base), neutral - base


def partial(x, y, Z):
    """Rank correlation with the columns of Z held fixed."""
    R = T.rank(np.column_stack([x, y])); B = np.column_stack([np.ones(len(x)), T.rank(Z)]); R = R - B @ np.linalg.lstsq(B, R, rcond=None)[0]; return float(R[:, 0] @ R[:, 1] / np.sqrt((R[:, 0] ** 2).sum() * (R[:, 1] ** 2).sum()))


def auc(x, y): r = np.argsort(np.argsort(x)) + 1; n = y.sum(); return float((r[y].sum() - n * (n + 1) / 2) / (n * (~y).sum()))


def views_agree(a, b, A0, B0, label, rng):
    """a, b: shows x feelings x wordings from two kinds of text about the same shows. A0, B0: the same from neutral sentences."""
    x, y = a.mean(2), b.mean(2); n = len(x); C = T.rank(x).T @ T.rank(y); d = np.diag(C)
    base = np.array([T.rho(A0[:, k], B0[:, k]) for k in range(A0.shape[1])])
    null = np.array([np.diag(T.rank(x).T @ T.rank(y)[p]).max() for p in (rng.permutation(n) for _ in range(3000))])
    words = np.array([[T.rho(a[:, f, w], b[:, f, w]) for w in range(a.shape[2])] for f in range(len(FE))])
    draws = np.array([np.diag(T.rank(x[i]).T @ T.rank(y[i])) for i in (rng.choice(n, n * 3 // 4, replace=False) for _ in range(500))])
    return {e: dict(agree=float(d[f]), p=float((1 + (null >= d[f]).sum()) / 3001), above_neutral=float((base < d[f]).mean()), best_match=FE[int(C[f].argmax())], own_minus_others=float(d[f] - np.delete(C[f], f).max()),
                    label_fixed=partial(x[:, f], y[:, f], label), wordings_low=float(words[f].min()), wordings_high=float(words[f].max()), draws_low=float(np.quantile(draws[:, f], .1))) for f, e in enumerate(FE)}, dict(mean=float(base.mean()), high=float(np.quantile(base, .9)))


def main():
    t0 = time.time(); rng = np.random.default_rng(0); say = lambda m: print(f"{time.time() - t0:4.0f}s {m}", flush=True)
    R, rs, rv = views.reviews(); texts, ps = views.plots(); P = views.closeness_of(texts, ps); ids = sorted(set(rs) & set(ps)); js = lambda k, s: json.load(open(os.path.join(T.ROOT, f"data/{k}/{s}.json")))
    genre = {s: js("shows", s)["layers"]["genre"].lower() for s in set(rs)}; comic = np.array([bool(re.search("comed|comic|satir", genre[s])) for s in ids], float)[:, None]
    H = np.array([[js("feelings", s)["periods"][0]["elements"][e]["score"] for e in FE] for s in ids], float)
    out = dict(shows=ids, comedies=int(comic.sum()), models={})
    # the same question put to the genre alone: ours ("spy thriller with workplace comedy") and the one Wikipedia lists
    lab = views.closeness_of([genre[s] for s in ids], ids); listed = {r["id"]: ", ".join(map(str, r["genres"])) for r in T.roster.read()}; wiki = views.closeness_of([listed.get(s) or genre[s] for s in ids], ids)
    out["listed_genres"] = {s: listed.get(s) for s in ids}
    for m in T.MODELS:
        a, a0 = own(T.gather(R[m][0], rs, ids), T.gather(R[m][1], rs, ids)); b, b0 = own(T.gather(P[m][0], ps, ids), T.gather(P[m][1], ps, ids)); g, _ = own(*lab[m]); u, _ = own(*wiki[m])
        rows, base = views_agree(a, b, a0, b0, comic, rng)
        for f, e in enumerate(FE):
            rows[e].update(listed_genre_fixed=partial(a.mean(2)[:, f], b.mean(2)[:, f], u.mean(2)[:, [f]]), our_label_fixed=partial(a.mean(2)[:, f], b.mean(2)[:, f], g.mean(2)[:, [f]]), hand_reviews=T.rho(a.mean(2)[:, f], H[:, f]), hand_plots=T.rho(b.mean(2)[:, f], H[:, f]), label_reviews=T.rho(g.mean(2)[:, f], a.mean(2)[:, f]), label_plots=T.rho(g.mean(2)[:, f], b.mean(2)[:, f]))
        x = np.vstack([T.rank(a.mean(2)), T.rank(b.mean(2))]); s = np.linalg.svd(x - x.mean(0), compute_uv=False) ** 2
        out["models"][m] = dict(feelings=rows, neutral=base, first_direction=float(s[0] / s.sum()), first_two=float(s[:2].sum() / s.sum()), amusement_dread=[T.rho(v.mean(2)[:, 1], v.mean(2)[:, 8]) for v in (a, b)])
    say("two views")

    # an outside check with nothing of ours in it: listed genres of the roster, genre words cut from the premise
    A = [r for r in T.roster.read() if r["raw"]]; txt = T.roster.masked([r["raw"] for r in A], [r["id"] for r in A], titles=[r["title"] for r in A]); keep = [i for i, t in enumerate(txt) if len(t.split()) >= T.roster.SHORT]
    A, txt = [A[i] for i in keep], [T.roster.GENRE_WORDS.sub("something", txt[i]) for i in keep]; tags = [" ".join(map(str, r["genres"])).lower() for r in A]; out["genres"] = dict(shows=len(A), tags={}, models={})
    for m in T.MODELS:
        V = T.vectors.embed(m, txt, T.MODEL_DIR, 4); s, n = own(*T.closeness(V, m)); q = {}
        for f, e in enumerate(FE):
            if not EXPECT[e]: continue
            y = np.array([bool(re.search(EXPECT[e], t)) for t in tags]); out["genres"]["tags"][e] = int(y.sum()); v = auc(s.mean(2)[:, f], y); nb = np.array([auc(n[:, k], y) for k in range(NEUTRAL)]); w = [auc(s[:, f, k], y) for k in range(s.shape[2])]
            others = [auc(s.mean(2)[:, k], y) for k in range(len(FE))]
            q[e] = dict(auc=v, neutral_high=float(np.quantile(np.maximum(nb, 1 - nb), .9)), wordings_low=min(w), wordings_high=max(w), rank_among_feelings=int(sum(o > v for o in others)) + 1, best=FE[int(np.argmax(others))])
        out["genres"]["models"][m] = q
    say("genres")

    # two sentences against everything: how much of a full reading does a short text carry?
    prem = {r["id"]: r for r in T.roster.read() if r["raw"]}; every = [s for s in sorted(set(rs)) if s in prem]
    full = T.roster.masked([prem[s]["raw"] for s in every], every, titles=[prem[s]["title"] for s in every]); op = [T.roster.opening(t) for t in full]; use = [i for i, t in enumerate(op) if len(t.split()) >= T.roster.SHORT]; every = [every[i] for i in use]; out["short"] = dict(shows=len(every), models={}); hold = {}
    for m in T.MODELS:
        big, big0 = own(T.gather(R[m][0], rs, every), T.gather(R[m][1], rs, every)); big = big.mean(2); r = {}
        for name, t in (("opening", [op[i] for i in use]), ("premise", [full[i] for i in use])):
            s, s0 = own(*T.closeness(T.vectors.embed(m, t, T.MODEL_DIR, 4), m)); r[name] = {e: T.rho(s.mean(2)[:, f], big[:, f]) for f, e in enumerate(FE)}
            nb = [T.rho(s0[:, k], big0[:, k]) for k in range(NEUTRAL)]; r[name + "_neutral"] = dict(mean=float(np.mean(nb)), high=float(np.quantile(nb, .9)))
            hold[m, name] = T.rank(s.mean(2)); hold[m, "full"] = T.rank(big)
        # the ceiling: one half of a show's reviews against the other half
        half = []; two = [s for s in every if len(np.unique(rv[rs == s])) >= 4]; r['half_shows'] = len(two)
        for _ in range(60):
            pick = {s: rng.permutation(np.unique(rv[rs == s])) for s in two}; first = {s: set(pick[s][: len(pick[s]) // 2]) for s in two}; one = np.array([s in first and v in first[s] for s, v in zip(rs, rv)]); inn = np.isin(rs, two)
            h = [own(T.gather(R[m][0][k], rs[k], two), T.gather(R[m][1][k], rs[k], two))[0].mean(2) for k in (one & inn, ~one & inn)]; half.append([T.rho(h[0][:, f], h[1][:, f]) for f in range(len(FE))])
        r["half_reviews"] = dict(zip(FE, np.mean(half, 0))); out["short"]["models"][m] = r
    mix = {n: hold["minilm", n] + hold["bge-small", n] for n in ("opening", "premise", "full")}; out["short"]["both_models"] = {n: {e: T.rho(mix[n][:, f], mix["full"][:, f]) for f, e in enumerate(FE)} for n in ("opening", "premise")}
    say("short against full")
    out["rule"] = "Read from full text: in both models, reviews and plots agree beyond chance (p < 0.05, all ten looked at), more than nine in ten neutral sentences do, and still with the comedy label fixed (0.3); if a listed genre was predicted, it is picked out better than by nine in ten neutral sentences. And one half of a show's reviews agrees with the other half (0.5): added after the first run, because warmth passed the rest while its halves agreed at 0.2 to 0.3, which makes an agreement of 0.6 with the plots hard to believe. Read from a short text: also, in both models, short and full readings agree more than nine in ten neutral sentences do."
    def full(m, e):
        r, q = out["models"][m]["feelings"][e], out["genres"]["models"][m].get(e); return r["p"] < .05 and r["above_neutral"] >= .9 and r["label_fixed"] >= .3 and (q is None or q["auc"] > q["neutral_high"]) and out["short"]["models"][m]["half_reviews"][e] >= .5
    F = [e for e in FE if all(full(m, e) for m in T.MODELS)]; out["read_from_full_text"] = F
    out["read_from_short_text"] = {n: [e for e in F if all(out["short"]["models"][m][n][e] > out["short"]["models"][m][n + "_neutral"]["high"] for m in T.MODELS)] for n in ("opening", "premise")}
    json.dump(tidy(out), open(os.path.join(views.OUT, "tests.json"), "w"), indent=1); show(tidy(out))


def tidy(x):
    if isinstance(x, dict): return {k: tidy(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)): return [tidy(v) for v in x]
    return round(float(x), 3) if isinstance(x, (float, np.floating)) else x


def show(o):
    for m, v in o["models"].items():
        print(f"\n{m}: neutral sentences agree {v['neutral']}, first direction {v['first_direction']}, two {v['first_two']}, amusement-dread {v['amusement_dread']}")
        for e, r in v["feelings"].items(): print(f"  {e:10}", " ".join(f"{k}={x}" for k, x in r.items()))
    print("\ngenres", o["genres"]["shows"], o["genres"]["tags"]); [print(m, e, r) for m, q in o["genres"]["models"].items() for e, r in q.items()]
    print("both models", o["short"]["both_models"]); print("FULL", o["read_from_full_text"], "SHORT", o["read_from_short_text"])
    print("\nshort", o["short"]["shows"]); [print(m, k, r) for m, q in o["short"]["models"].items() for k, r in q.items()]


if __name__ == "__main__": main()
