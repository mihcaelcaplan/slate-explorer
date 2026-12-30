"""Can a show's premise tell its studio? And if not that, what else? Writes public/data/axes.json and model.npz (for the judge).

Rerun   npm run axes [-- --roster dir --draft]       README.md here says what each number means.
"""
import argparse, collections, json, os, re, time, warnings
os.environ.setdefault("OMP_NUM_THREADS", "1")
warnings.filterwarnings("ignore")
import numpy as np
from joblib import Parallel, delayed
import engine, roster
from roster import mask, vectors, ROOT, HERE, MODEL_DIR

AXES = 4
SINCE = 2015     # studio, axes and judge use shows from here on; the older HBO shows only join the other two questions
HOLD_AGAIN, HOLD_SECOND = 0.8, 0.5
FUNCTION = "the a an of to in and or but as by with for from on at into after before when while who whom whose which that this these it its his her their he she they is are was were be been has have had will must can not no".split()


def genre_text(texts): return [roster.GENRE_WORDS.sub("something", t) for t in texts]


def style(texts):
    rows = []
    for t in texts:
        w = re.findall(r"[a-z']+", t.lower()); c = collections.Counter(w); n = max(1, len(w))
        rows.append([c[f] / n for f in FUNCTION] + [t.count(p) / n for p in ',;:—–-("'] + [n / max(1, len(re.findall(r"[.!?]", t))), (c["someone"] + c["somewhere"] + c["something"]) / n])
    return np.array(rows)


def genre_table(R):
    split = [{g.strip().lower() for x in r["genres"] for g in re.split(r"[,/;]| and ", str(x)) if g.strip()} for r in R]
    n = collections.Counter(g for s in split for g in s); names = [g for g, k in n.most_common() if k >= max(3, len(R) // 50)]
    return names, np.array([[g in s for g in names] for s in split], float).reshape(len(R), -1)


def z(B):
    B = np.asarray(B, float).reshape(len(B), -1)
    return (B - B.mean(0)) / np.maximum(1e-9, B.std(0))


def zb(*blocks):
    """Blocks side by side, each with the same total weight, so many genre columns do not drown one year."""
    return np.hstack([z(b) / np.sqrt(max(1, np.asarray(b).reshape(len(b), -1).shape[1])) for b in blocks])


def varimax(L, rounds=100):
    p, k = L.shape; Q = np.eye(k)
    for _ in range(rounds):
        M = L @ Q; U, _, Vt = np.linalg.svd(L.T @ (M ** 3 - M * (M ** 2).mean(0))); Q = U @ Vt
    return Q


def direction(X, y):
    """The studio direction as fitted on all shows, with the regularisation its own held-out error picks."""
    C = X - X.mean(0); K = C @ C.T; s = np.trace(K) / len(K); w, U = np.linalg.eigh(K / s); w = np.maximum(w, 0)
    T = y - y.mean(); best = None
    for a in engine.ALPHAS:
        d = 1 / (w + a * len(T) / 20); c = U @ (d * (U.T @ T)); e = ((c / ((U ** 2) @ d)) ** 2).mean()
        if best is None or e < best[0]: best = (e, c)
    v = C.T @ best[1]; f = C @ v
    return v / f.std()


def components(X, w, k=AXES):
    """Main directions once w is taken out, turned (varimax on the shows) so that each is carried by few shows at its ends."""
    mu = X.mean(0); C = X - mu; u = w / np.linalg.norm(w); C = C - np.outer(C @ u, u)
    U, s, Vt = np.linalg.svd(C, full_matrices=False)
    Q = varimax(U[:, :k]); V = (Vt[:k].T / s[:k]) @ Q                # C @ V: rotated, unit-length scores
    F = C @ V; share = np.array([(np.linalg.norm(C.T @ F[:, i]) ** 2) for i in range(k)]) / (s ** 2).sum()
    V = V / F.std(0); o = np.argsort(-share)
    return V[:, o], share[o]


def match(F, G):
    """For each column of F, how well its best partner in G follows it."""
    return np.abs(np.corrcoef(F.T, G.T)[:F.shape[1], F.shape[1]:]).max(1)


def evaluate(name, y, R, groups, views, boring, year, footing, shuffled):
    """Every representation of one target, each through the same held-out test."""
    close = np.abs(year[:, None] - year[None]) <= 1
    facts = {k: b for k, b in boring.items() if k != "wording"}       # year, length, genre, format, and studio where it is not the question
    wide = lambda d, m=slice(None): np.hstack([b[m] for b in d.values()])
    main, second = views["masked"], views["second_model"]
    # name -> kernel, comparable pairs only, facts to take out (learned from the training shows alone)
    jobs = {f"text_{k}": (engine.linear(X), None, None) for k, X in views.items()}
    jobs.update({f"only_{k}": (engine.linear(z(b)), None, None) for k, b in boring.items()})
    jobs["only_all_facts"] = (engine.linear(zb(*facts.values())), None, None)
    jobs["text_minus_facts"] = (engine.linear(main), None, wide(facts))
    jobs["second_minus_facts"] = (engine.linear(second), None, wide(facts))
    jobs["opening_minus_facts"] = (engine.linear(views["opening"]), None, wide(facts))
    jobs["opening_second_minus_facts"] = (engine.linear(views["opening_second"]), None, wide(facts))
    jobs["text_minus_facts_and_wording"] = (engine.linear(main), None, wide(boring))
    jobs["text_same_years"] = (engine.linear(main), close, None)
    jobs["facts_plus_text"] = (engine.linear(zb(*facts.values())) + engine.linear(main), None, None)
    out = {}
    for k, (K, near, B) in jobs.items():
        out[k] = engine.test(K, y, groups, shuffled, near=near, strata=year // 2 if near is not None else None, B=B)
    # The strict sample, trained and tested on its own: English, live action, first released once both were in the game.
    f = footing
    if min((y[f] > 0).sum(), (y[f] < 0).sum()) >= 15:
        for k, K, B in (("strict", engine.linear(main[f]), None), ("strict_second", engine.linear(second[f]), None), ("strict_facts", engine.linear(zb(*[b[f] for b in facts.values()])), None),
                        ("strict_minus_facts", engine.linear(main[f]), wide(facts, f)), ("strict_second_minus_facts", engine.linear(second[f]), wide(facts, f))):
            out[k] = engine.test(K, y[f], groups[f], shuffled, B=B)
    return name, out


def tidy(x):
    if isinstance(x, dict): return {str(k): tidy(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)): return [tidy(v) for v in x]
    if isinstance(x, (bool, np.bool_)): return bool(x)
    if isinstance(x, (float, np.floating)): return round(float(x), 4)
    return int(x) if isinstance(x, np.integer) else x


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--roster"); ap.add_argument("--draft", action="store_true", help="not the full roster: say so everywhere"); ap.add_argument("--shuffles", type=int, default=1000)
    a = ap.parse_args(); t0 = time.time(); say = lambda m: print(f"{time.time() - t0:5.0f}s  {m}", flush=True)
    allR = roster.read(a.roster)
    M = roster.masked([r["raw"] for r in allR], [r["id"] for r in allR], titles=[r["title"] for r in allR])
    ok = [i for i, m in enumerate(M) if len(m.split()) >= roster.SHORT and allR[i]["year"]]
    ok.sort(key=lambda i: allR[i]["year"] < SINCE)                  # the older HBO shows go last
    R, text = [allR[i] for i in ok], [M[i] for i in ok]; N = sum(r["year"] >= SINCE for r in R)
    left_out = {s: sorted(r["id"] for i, r in enumerate(allR) if r["studio"] == s and i not in set(ok) and (r["year"] or 9999) >= SINCE) for s in ("apple", "hbo")}
    ids = [r["id"] for r in R]; assert len(set(ids)) == len(ids), "an id is on both rosters"
    studio = np.array([1 if r["studio"] == "apple" else -1 for r in R]); year = np.array([r["year"] for r in R]); groups = np.array([r["world"] for r in R])
    say(f"{N} shows with a usable premise ({(studio[:N] > 0).sum()} Apple, {(studio[:N] < 0).sum()} HBO), and {len(R) - N} older HBO shows; left out {[(k, len(v)) for k, v in left_out.items()]}")

    views = {"masked": vectors.embed("minilm", text, MODEL_DIR, 4), "second_model": vectors.embed("bge-small", text, MODEL_DIR, 4),
             "as_written": vectors.embed("minilm", [r["raw"] for r in R], MODEL_DIR, 4), "no_genre_words": vectors.embed("minilm", genre_text(text), MODEL_DIR, 4)}
    short = [roster.opening(t) for t in text]
    views.update(opening=vectors.embed("minilm", short, MODEL_DIR, 4), opening_second=vectors.embed("bge-small", short, MODEL_DIR, 4))
    say("embedded")
    gnames, G = genre_table(R)
    words = np.array([[np.log(len(r["raw"].split())), np.log(len(t.split()))] for r, t in zip(R, text)])
    bands = np.stack([year - 2020, (year - 2020) ** 2 / 10, year <= 2018, year >= 2024], 1).astype(float)
    boring = {"year": bands, "length": words, "genre": G if G.shape[1] else np.zeros((len(R), 1)), "wording": style(text),
              "format": np.array([[r["animated"], r["non_english"], str(r["status"]) == "limited", r["from"] == "lead", r["from"] == "plot"] for r in R], float)}
    footing = np.array([not r["animated"] and not r["non_english"] and r["year"] >= 2019 for r in R])

    status = [str(r["status"] or "") for r in R]
    targets = {"studio": (studio, year >= SINCE, "Apple", "HBO", boring)}
    more = dict(boring, studio=studio[:, None].astype(float))
    lost = np.array([s == "cancelled" for s in status]); seasons = np.array([r["seasons"] or 0 for r in R])
    # Undecided shows count on neither side: running or merely "ended" with one season, and no renewal on record.
    fine = np.array([s in ("ended", "running") and (k >= 2 or (s == "running" and "renew" in str(r["record"].get("status")).lower())) for s, k, r in zip(status, seasons, R)])
    targets["cancelled"] = (np.where(lost, 1, -1), lost | fine, "cancelled", "came back at least once and was not cancelled", more)
    n = seasons; lim = np.array([s == "limited" for s in status])
    # Only shows old enough to have had three seasons, and never the ones made to be short.
    one, long = (n == 1) & ~lim & (year <= 2022), (n >= 3) & ~lim
    targets["one_season"] = (np.where(one, 1, -1), one | long, "one season", "three seasons or more", more)
    jobs = []
    for t, (y, use, pos, neg, bore) in targets.items():
        if min((y[use] > 0).sum(), (y[use] < 0).sum()) >= 8:
            jobs.append(delayed(evaluate)(t, y[use], [r for r, u in zip(R, use) if u], groups[use], {k: v[use] for k, v in views.items()}, {k: v[use] for k, v in bore.items()}, year[use], footing[use], a.shuffles))
    done = dict(Parallel(min(4, len(jobs) or 1))(jobs)) if jobs else {}
    say("tested")

    XA = views["masked"]
    # The direction behind each other question, for reading only: whether it means anything is for the tests to say.
    lines = {}
    for t, (y, use, *_ ) in targets.items():
        if t in done and t != "studio":
            v = direction(XA[use], y[use].astype(float)); score = np.where(use, (XA - XA.mean(0)) @ v, np.nan); o = [i for i in np.argsort(score) if use[i] and i < N]
            lines[t] = dict(low=[ids[i] for i in o[:8]], high=[ids[i] for i in o[::-1][:8]], goes_with=[[k, r] for k, r in sorted(((k, float(np.corrcoef(score[use], np.asarray(f)[use])[0, 1])) for k, f in {'year': year, 'words in the premise': words[:, 0], 'not in English': boring['format'][:, 1], **{f'genre: {g}': G[:, i] for i, g in enumerate(gnames)}}.items() if np.std(np.asarray(f)[use]) > 0), key=lambda q: -abs(q[1])) if abs(r) >= .25][:4])

    # From here on only the shows from SINCE on.
    old = XA[N:]
    R, text, ids, studio, year, groups, words = R[:N], text[:N], ids[:N], studio[:N], year[:N], groups[:N], words[:N]
    G = G[:N]; boring = {k: b[:N] for k, b in boring.items()}; views = {k: v[:N] for k, v in views.items()}

    # ---- the studio direction and what is left without it ----
    X, X2 = views["masked"], views["second_model"]
    w = direction(X, studio.astype(float)); mu = X.mean(0)
    V, share = components(X, w); F = (X - mu) @ V
    F2 = (X2 - X2.mean(0)) @ components(X2, direction(X2, studio.astype(float)))[0]
    rng = np.random.default_rng(0); again, wa = [], []
    for _ in range(40):
        g = np.unique(groups); keep = np.isin(groups, rng.choice(g, int(len(g) * .75), replace=False))
        if abs(studio[keep].mean()) == 1: continue
        ws = direction(X[keep], studio[keep].astype(float)); wa.append(abs(np.corrcoef((X - mu) @ ws, (X - mu) @ w)[0, 1]))
        again.append(match(F, (X - mu) @ components(X[keep], ws)[0]))
    again, second = np.mean(again, 0), match(F, F2)
    held = done.get("studio", {}).get("text_masked", {}).get("scores", np.zeros(len(R)))
    mean, sd = held.mean(), max(1e-9, held.std())

    from sklearn.linear_model import LogisticRegression
    cal = LogisticRegression(class_weight="balanced", C=1.0).fit(((held - mean) / sd)[:, None], studio > 0)

    # Older HBO shows were never trained on. If the score were about HBO and not about its years, they would read as HBO about as often as recent ones.
    older = None
    if len(old):
        q = cal.predict_proba((((old - mu) @ w - mean) / sd)[:, None])[:, 1]; h = cal.predict_proba(((held - mean) / sd)[:, None])[:, 1][studio < 0]
        older = dict(shows=len(old), read_as_hbo=float((q < .5).mean()), recent_read_as_hbo=float((h < .5).mean()))

    # facts each axis might really be about
    facts = {"year": year, "words in the premise": words[:, 0], "share of masked words": boring["wording"][:, -1], "animated": boring["format"][:, 0], "not in English": boring["format"][:, 1], **{f"genre: {g}": G[:, i] for i, g in enumerate(gnames)}}
    named = os.path.join(ROOT, "data/axes/names.json"); given = json.load(open(named)) if os.path.exists(named) else {"axes": []}

    P = {}
    cl = os.path.join(ROOT, "public/data/clusters.json")
    if os.path.exists(cl):
        ps = json.load(open(cl))["passages"]; E = vectors.embed("minilm", [p["masked"] for p in ps], MODEL_DIR, 4)
        P = dict(ids=[p["id"] for p in ps], E=E - E.mean(0))      # passages against passages: a summary reads unlike a premise

    def ends(scores, v, spread=1):
        o = np.argsort(scores); low, high = [ids[i] for i in o[:8]], [ids[i] for i in o[::-1][:8]]
        r = dict(low=low, high=high)
        if P:
            q = np.argsort(P["E"] @ v); pick = lambda order: list({P["ids"][i].split("/")[0]: P["ids"][i] for i in order[:60][::-1]}.values())[::-1][:4]
            r.update(low_passages=pick(q), high_passages=pick(q[::-1]))
        return r

    def about(scores):
        c = {k: float(np.corrcoef(scores, v)[0, 1]) for k, v in facts.items() if np.std(v) > 0}
        return sorted(([k, v] for k, v in c.items() if abs(v) >= 0.25), key=lambda t: -abs(t[1]))[:5]

    def name_for(e):
        for g in given["axes"]:
            for flip in (False, True):
                lo, hi = (e["high"], e["low"]) if flip else (e["low"], e["high"])
                if len(set(g["read_low"]) & set(lo)) + len(set(g["read_high"]) & set(hi)) >= 8: return g, flip
        return None, False

    axes = []
    for i in range(V.shape[1]):
        e = ends(F[:, i], V[:, i]); g, flip = name_for(e)
        if flip: V[:, i] *= -1; F[:, i] *= -1; e = ends(F[:, i], V[:, i])
        axes.append(dict(id=f"axis{i + 1}", share=share[i], found_again=again[i], second_model=second[i], holds=again[i] >= HOLD_AGAIN and second[i] >= HOLD_SECOND,
                         goes_with=about(F[:, i]), studio_gap=float(F[studio > 0, i].mean() - F[studio < 0, i].mean()), **e,
                         **({k: g[k] for k in ("name", "low_name", "high_name", "evidence")} if g else dict(name=None, low_name=None, high_name=None))))

    S = X @ X.T; np.fill_diagonal(S, -1); near = np.argsort(-S, 1)[:, :3]
    closest = np.sort(S.max(1))
    # second view: do shows that are close by premise also share events, episode by episode?
    agree = None
    if P:
        by = collections.defaultdict(list)
        for i, p in enumerate(P["ids"]): by[p.split("/")[0]].append(i)
        both = [s for s in ids if s in by]
        if len(both) >= 8:
            A = np.array([P["E"][by[s]].mean(0) for s in both]); A /= np.linalg.norm(A, axis=1, keepdims=True); J = [ids.index(s) for s in both]
            iu = np.triu_indices(len(both), 1); T = (A @ A.T)[iu]; Q = (X[J] - mu); Q /= np.linalg.norm(Q, axis=1, keepdims=True); Q = Q @ Q.T
            rk = lambda v: np.argsort(np.argsort(v)); real = np.corrcoef(rk(T), rk(Q[iu]))[0, 1]
            nul = [np.corrcoef(rk(T), rk(Q[np.ix_(p, p)][iu]))[0, 1] for p in (rng.permutation(len(both)) for _ in range(2000))]
            agree = dict(shows=len(both), correlation=real, p=(1 + sum(x >= real for x in nul)) / 2001)

    strip = lambda d: {k: {x: v for x, v in r.items() if x != "scores"} for k, r in d.items()}
    prob = cal.predict_proba(((held - mean) / sd)[:, None])[:, 1]
    out = dict(draft=bool(a.draft), evidence=dict(tag="calculated", method=f"Premise text of {len(R)} shows, production sentences, names, brands and years masked, embedded with {vectors.MODELS['minilm']['id']}; ridge classifier tested on shows it never saw."),
               counts=dict(shows=len(R), apple=int((studio > 0).sum()), hbo=int((studio < 0).sum()), left_out=left_out),
               targets={t: dict(positive=targets[t][2], negative=targets[t][3], results=strip(d), **lines.get(t, {})) for t, d in done.items()},
               studio_axis=dict(found_again=float(np.mean(wa)), goes_with=about((X - mu) @ w), **ends((X - mu) @ w, w)), axes=axes,
               rules=dict(found_again=HOLD_AGAIN, second_model=HOLD_SECOND), views_agree=agree, older_hbo=older,
               closest=dict(median=float(np.median(closest)), p95=float(np.quantile(closest, .95)), p5=float(np.quantile(closest, .05))),
               shows={r["id"]: dict(title=r["title"], studio=r["studio"], year=r["year"], animated=r["animated"], non_english=r["non_english"], status=r["status"], seasons=r["seasons"], genres=r["genres"], world=r["world"],
                                    apple=prob[i], at=F[i], near=[[ids[j], S[i, j]] for j in near[i]], text=r["raw"], masked=text[i],
                                    url=r["url"]) for i, r in enumerate(R)})
    json.dump(tidy(out), open(os.path.join(ROOT, "public/data/axes.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    T = done.get("studio", {}); pick = lambda k: {x: T[k][x] for x in ("auc", "chance_low", "chance_high", "p", "accuracy")} if k in T else None
    low = mask.lower_counts([" ".join(text)])
    np.savez_compressed(os.path.join(HERE, "model.npz"), X=X.astype(np.float32), mu=mu, w=w, V=V, F=F.astype(np.float32), held=held, closest=closest,
                        meta=json.dumps(tidy(dict(ids=ids, titles=[r["title"] for r in R], studio=[r["studio"] for r in R], low=dict(low), mean=mean, sd=sd, coef=cal.coef_[0, 0], intercept=cal.intercept_[0],
                                             draft=bool(a.draft), text=pick("text_masked"), minus=pick("text_minus_facts"), second=pick("second_minus_facts"),
                                             axes=[{k: x[k] for k in ("id", "name", "low_name", "high_name", "holds")} for x in axes]))))
    say("written")
    for t, d in done.items():
        print(f"\n{t}: {targets[t][2]} {d['text_masked']['positive']} of {d['text_masked']['n']}")
        for k, r in d.items(): print(f"   {k:22} AUC {r['auc']:.3f} ({r['auc_low']:.2f}-{r['auc_high']:.2f})  chance {r['chance_low']:.2f}-{r['chance_high']:.2f}  p {r['p']:.3f}  accuracy {r['accuracy']:.2f}")
    title = {r["id"]: r["title"] for r in R}
    print("\nstudio direction found again", round(float(np.mean(wa)), 2), "goes with", tidy(out["studio_axis"]["goes_with"]), "\n  HBO end:", [title[i] for i in out["studio_axis"]["low"]], "\n  Apple end:", [title[i] for i in out["studio_axis"]["high"]])
    for x in axes: print(f"\n{x['id']} {x['name']} share {x['share']:.3f} again {x['found_again']:.2f} second {x['second_model']:.2f} {'HOLDS' if x['holds'] else 'no'} goes with {tidy(x['goes_with'])}\n   low : {[title[i] for i in x['low']]}\n   high: {[title[i] for i in x['high']]}")
    print("\nolder HBO", tidy(older))
    print("\npremise and episode views agree", tidy(agree), "closest", tidy(out["closest"]))


if __name__ == "__main__":
    main()
