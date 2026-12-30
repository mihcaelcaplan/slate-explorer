"""How stories move, not where they sit. Three published methods tried on episode summaries; writes public/data/shapes.json.

Rerun   npm run shapes        README.md here compares each paper with what this corpus allows.
"""
import collections, glob, itertools, json, os, re, time, warnings
os.environ.setdefault("OMP_NUM_THREADS", "1"); warnings.filterwarnings("ignore")
import numpy as np
from scipy.stats import spearmanr
import paths, season as S, sources
from sources import ROOT, MODEL_DIR, vectors
import engine

READINGS = ["word vectors", "minilm", "bge"]     # the paper's own kind first, then two sentence models as checks
SENT = dict(id="Xenova/distilbert-base-uncased-finetuned-sst-2-english", revision="0b6928efcb76139cae2c6881d49cda67fe119f42")
rho = lambda a, b: float(spearmanr(a, b, nan_policy="omit")[0])


def trait(v, shows, n=4000):
    """Do seasons of one show resemble each other in this measure more than seasons of different shows? (one-way ICC)"""
    ok = np.isfinite(v); v, shows = v[ok], shows[ok]; c = collections.Counter(shows); m = np.array([c[s] > 1 for s in shows]); v, shows = v[m], shows[m]
    ids, g = np.unique(shows, return_inverse=True); k = len(v) / len(ids)
    def icc(x):
        mean = np.bincount(g, x) / np.bincount(g); between = (np.bincount(g) * (mean - x.mean()) ** 2).sum() / (len(ids) - 1); within = ((x - mean[g]) ** 2).sum() / (len(x) - len(ids))
        return (between - within) / (between + (k - 1) * within)
    r = np.random.default_rng(0); real = icc(v); null = np.array([icc(r.permutation(v)) for _ in range(n)])
    return dict(icc=float(real), p=float((1 + (null >= real).sum()) / (n + 1)), seasons=len(v), shows=len(ids))


def sentiment(texts):
    """log odds of 'positive' from a small classifier trained on film reviews: a second, different instrument"""
    import onnxruntime as ort
    from huggingface_hub import hf_hub_download
    from tokenizers import Tokenizer
    get = lambda f: hf_hub_download(SENT["id"], f, revision=SENT["revision"], cache_dir=MODEL_DIR)
    t = Tokenizer.from_file(get("tokenizer.json")); t.padding = t.truncation = None; tok = t.compile(); o = ort.SessionOptions(); o.intra_op_num_threads = 4
    net = ort.InferenceSession(get("onnx/model_quantized.onnx"), o, providers=["CPUExecutionProvider"]); want = {i.name for i in net.get_inputs()}; out = []
    for x in texts:
        a = np.array([tok.encode(x).ids[:500]], np.int64); l = net.run(None, {k: v for k, v in dict(input_ids=a, attention_mask=np.ones_like(a)).items() if k in want})[0][0]; out.append(float(l[1] - l[0]))
    return np.array(out)


def arcs(P, keys, episode):
    happy = sources.happiness(); bags = [[happy[w] for w in sources.TOKEN.findall(p["masked"].lower()) if w in happy] for p in P]
    eps = {}
    for i, k in enumerate(keys): eps.setdefault(k, {}).setdefault(int(episode[i]), []).append(i)
    eps = {k: v for k, v in eps.items() if len(v) >= 6}
    words = {k: [np.array(sum((bags[i] for i in v[e]), [])) for e in v] for k, v in eps.items()}
    rng = np.random.default_rng(0); centre = lambda x: x - x.mean()
    # Is there an arc to see? Split each episode's rated words in two at random: do the halves draw the same line?
    half = []
    for _ in range(200):
        a, b = [], []
        for v in words.values():
            x = [rng.permutation(w) for w in v]
            a += list(centre(np.array([w[::2].mean() for w in x]))); b += list(centre(np.array([w[1::2].mean() for w in x])))
        half.append(np.corrcoef(a, b)[0, 1])
    r = float(np.mean(half)); whole = 2 * r / (1 + r); n = np.mean([len(w) for v in words.values() for w in v])
    clf = sentiment([p["masked"] for p in P])
    lex_line = {k: np.array([w.mean() for w in v]) for k, v in words.items()}; clf_line = {k: np.array([clf[i].mean() for i in v.values()]) for k, v in eps.items()}
    both = [np.corrcoef(np.concatenate([centre(lex_line[k]) for k in eps]), np.concatenate([centre(clf_line[k]) for k in eps]))[0, 1]]
    def order(line):          # neighbours alike, and few common shapes, compared with shuffled episodes
        step = lambda x: np.abs(np.diff(x)).mean() / x.std()
        def modes(L):
            A = np.array([centre(np.interp(np.linspace(0, 1, 10), np.linspace(0, 1, len(x)), (x - x.mean()) / x.std())) for x in L]); s = np.linalg.svd(A, compute_uv=False) ** 2; return s[:3].sum() / s.sum()
        L = list(line.values()); real = np.mean([step(x) for x in L]), modes(L); null = np.array([(np.mean([step(y) for y in q]), modes(q)) for q in ([rng.permutation(x) for x in L] for _ in range(500))])
        return dict(step=float(real[0] / null[:, 0].mean()), step_p=float((1 + (null[:, 0] <= real[0]).sum()) / 501), three_shapes=float(real[1]), three_shapes_shuffled=float(null[:, 1].mean()), three_shapes_p=float((1 + (null[:, 1] >= real[1]).sum()) / 501))
    return dict(seasons=len(eps), rated_words_per_episode=float(n), rated_words_per_season=float(np.mean([sum(map(len, v)) for v in words.values()])), split_half=r, reliability=whole,
                words_needed=float(n * .8 * (1 - whole) / (whole * .2)) if whole > 0 else None, agrees_with_classifier=float(both[0]), lexicon=order(lex_line), classifier=order(clf_line)), {k: dict(lexicon=lex_line[k], classifier=clf_line[k]) for k in eps}


def ties(P):
    """How much text is there about each hand-written pair, and does it move?"""
    lst = lambda x, k: x if isinstance(x, list) else x[k]; rows, spans = [], []
    by = collections.defaultdict(list)
    for p in P: by[p["show"]].append(p)
    for f in sorted(glob.glob(os.path.join(ROOT, "data/ties/*.json"))):
        show = os.path.basename(f)[:-5]; cast = lst(json.load(open(os.path.join(ROOT, f"data/characters/{show}.json"))), "characters")
        tok = {c["id"]: set(re.findall(r"[A-Z][a-z][\w'’-]*", c["name"])) - {"The", "King", "Queen", "Lady", "Ser", "Ms", "Dr", "II"} for c in cast}; count = collections.Counter(t for v in tok.values() for t in v)
        name = {c: [t for t in v if count[t] == 1] or [sorted(v, key=lambda t: count[t])[0]] for c, v in tok.items()}
        if show == "severance": name.update({c: ["Mark"] for c in name if c.startswith("mark")})     # the summaries call both of him Mark
        find = {c: re.compile(r"\b(" + "|".join(map(re.escape, v)) + r")\b") for c, v in name.items()}
        sent = [(p, x) for p in by[show] for x in re.split(r"(?<=[.!?])[\"”']*\s+(?=[\"“]?[A-Z])", p["text"])]
        for t in lst(json.load(open(f)), "ties"):
            a, b = t["from"], t["to"]; hit = [(p, x) for p, x in sent if find[a].search(x) and find[b].search(x) and name[a] != name[b]]
            alone = [h for h in hit if not any(find[c].search(h[1]) for c in cast_ids(cast) if name[c] not in (name[a], name[b]))]
            r = dict(show=show, **{"from": a, "to": b}, spans=len(hit), only_two=len(alone), seasons={str(k): v for k, v in sorted(collections.Counter(p["season"] for p, _ in hit).items())}, shift=(t.get("shift") or {}).get("season"))
            rows.append(r); spans += [(len(rows) - 1, p["season"], x) for p, x in hit]
    return rows, spans


def cast_ids(cast): return [c["id"] for c in cast]


def tie_motion(rows, spans, P):
    """The one thing thin text might still show: is what is said about a pair in one season more alike than across seasons?"""
    shows = [rows[i]["show"] for i, _, _ in spans]; masked = sources.mask.mask_names([x for *_, x in spans], shows, sources.roster_ner([x for *_, x in spans])); out = {}
    for m in ("minilm", "bge-small"):
        V = vectors.embed(m, masked, MODEL_DIR, 4); who = np.array([i for i, *_ in spans]); when = np.array([s for _, s, _ in spans]); rng = np.random.default_rng(0); real, null, pairs, near = [], [], 0, []
        for i in np.unique(who):
            j = np.flatnonzero(who == i); s = when[j]; c = collections.Counter(s)
            if sum(v >= 2 for v in c.values()) < 2: continue
            G = V[j] @ V[j].T; iu = np.triu_indices(len(j), 1)
            def gap(s): q = s[iu[0]] == s[iu[1]]; return G[iu][q].mean() - G[iu][~q].mean()
            real.append(gap(s)); null.append([gap(rng.permutation(s)) for _ in range(1000)]); pairs += 1
            seas = sorted(k for k, v in c.items() if v >= 2)
            if len(seas) >= 3 and rows[i]["shift"] in seas[1:]:
                mean = {k: V[j][s == k].mean(0) for k in seas}; jump = [np.linalg.norm(mean[b] - mean[a]) for a, b in zip(seas, seas[1:])]; near.append((seas[1:][int(np.argmax(jump))] == rows[i]["shift"], 1 / len(jump)))
        n = np.array(null).mean(0); out[m] = dict(pairs=pairs, gap=float(np.mean(real)), p=float((1 + (n >= np.mean(real)).sum()) / 1001), shift_tested=len(near), shift_hit=int(sum(h for h, _ in near)), shift_by_luck=float(sum(p for _, p in near)))
    return out


def tidy(x):
    if isinstance(x, dict): return {str(k): tidy(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)): return [tidy(v) for v in x]
    if isinstance(x, (bool, np.bool_)): return bool(x)
    if isinstance(x, (float, np.floating)): return None if not np.isfinite(x) else round(float(x), 4)
    return int(x) if isinstance(x, np.integer) else x


def main():
    t0 = time.time(); say = lambda m: print(f"{time.time() - t0:5.0f}s  {m}", flush=True)
    P = sources.passages(); text = [p["masked"] for p in P]; keys = [(p["show"], p["season"]) for p in P]; episode = np.array([p["episode"] for p in P])
    X = {"word vectors": sources.word_vectors(text), "minilm": vectors.embed("minilm", text, MODEL_DIR, 4).astype(float), "bge": vectors.embed("bge-small", text, MODEL_DIR, 4).astype(float)}
    R = {}
    for k, x in X.items(): K, R[k] = S.all_seasons(x, keys, episode)
    say(f"{len(P)} passages, {len(K)} seasons walked in {len(X)} readings")
    LOOK = (("passages", "all"), ("passages", "episodes"), ("passages", "inside"), ("episodes", "all"))
    tests = [dict(reading=k, unit=u, shuffle=q, measure=m, **S.verdict(R[k], u, q, i)) for k in X for u, q in LOOK for i, m in enumerate(S.MEASURES)]
    beats = {m: all(t["p"] < .05 for t in tests if t["measure"] == m and (t["unit"], t["shuffle"]) in (("passages", "episodes"), ("episodes", "all"))) for m in S.MEASURES}

    # how far along the season does the likeness reach?
    lags = {}
    for k, x in X.items():
        acc = collections.defaultdict(list)
        for key in K:
            i = [j for j, q in enumerate(keys) if q == key]; e = episode[i]; E = np.array([x[i][e == n].mean(0) for n in dict.fromkeys(e)])
            if len(E) < 6: continue
            D = paths.distances(E); mean = D[np.triu_indices(len(E), 1)].mean()
            for l in range(1, 6): acc[l].append(np.diag(D, l).mean() / mean)
        lags[k] = [float(np.mean(acc[l])) for l in range(1, 6)]

    shows = np.array([k[0] for k in K]); T = np.array([r["passages"]["T"] for r in R["minilm"]], float)
    words = np.array([sum(len(p["text"].split()) for p, q in zip(P, keys) if q == key) for key in K], float)
    F = {k: {"speed": np.array([r["passages"]["real"][0] for r in R[k]]), "circuitousness": np.array([r["passages"]["real"][1] for r in R[k]]), "volume": np.array([r["passages"]["volume"] for r in R[k]]),
             "order: speed": S.ratios(R[k], "passages", "episodes", 0), "order: circuitousness": S.ratios(R[k], "passages", "episodes", 1)} for k in X}
    def flat(v):                    # what the number of passages does not already decide
        B = np.stack([np.ones(len(T)), np.log(T), np.log(T) ** 2, np.log(words / T)], 1); return v - B @ np.linalg.lstsq(B, v, rcond=None)[0]
    kinds = {}
    for m in F["minilm"]:
        a = {k: flat(np.log(F[k][m])) for k in X}
        kinds[m] = dict(with_length={k: rho(F[k][m], T) for k in X}, agreement={f"{i} / {j}": rho(a[i], a[j]) for i, j in itertools.combinations(X, 2)}, trait={k: trait(a[k], shows) for k in X})
    kinds["note"] = dict(speed_vs_circuitousness_order={k: rho(F[k]["order: speed"], F[k]["order: circuitousness"]) for k in X})
    say("shape as a trait")

    # first seasons only, one row per show: later seasons exist only for shows that lasted
    info = {i: json.load(open(os.path.join(ROOT, f"data/shows/{i}.json"))) for i in set(shows)}; row = [j for j, k in enumerate(K) if k[1] == 1]; ids = [K[j][0] for j in row]
    yr = np.array([int(info[i]["first_release"][:4]) for i in ids], float); group = np.array([info[i].get("world") or i for i in ids])
    runs = np.array([info[i]["seasons"] or 0 for i in ids]); kind = np.array([info[i]["status_kind"] for i in ids])
    ask = {"studio": (np.array([1 if info[i]["platform"].startswith("Apple") else -1 for i in ids]), np.ones(len(ids), bool), "Apple", "HBO"),
           "cancelled": (np.where(kind == "cancelled", 1, -1), kind != "limited", "cancelled", "not cancelled"),
           "long": (np.where(runs >= 3, 1, -1), (runs >= 3) | ((runs == 1) & np.isin(kind, ["cancelled", "ended"])) | ((runs == 2) & np.isin(kind, ["cancelled", "ended"])), "three seasons or more", "ended sooner")}
    zs = lambda M: (M - M.mean(0)) / np.maximum(1e-9, M.std(0)); outcomes = {}
    for q, (y, use, pos, neg) in ask.items():
        if min((y[use] > 0).sum(), (y[use] < 0).sum()) < 5: outcomes[q] = dict(positive=pos, negative=neg, n=int(use.sum()), positives=int((y[use] > 0).sum()), too_few=True); continue
        plain = np.stack([yr[use], np.log(T[row])[use], np.log(words[row] / T[row])[use]], 1); res = {}
        for k in X:
            M = np.stack([np.log(F[k][m])[row][use] for m in F[k]], 1)
            res[f"shape: {k}"] = engine.test(engine.linear(zs(M)), y[use], group[use], 1000); res[f"shape, plain facts out: {k}"] = engine.test(engine.linear(zs(M)), y[use], group[use], 1000, B=plain)
        res["plain facts"] = engine.test(engine.linear(zs(plain)), y[use], group[use], 1000)
        outcomes[q] = dict(positive=pos, negative=neg, n=int(use.sum()), positives=int((y[use] > 0).sum()), results={k: {a: b for a, b in v.items() if a != "scores"} for k, v in res.items()})
    say("asked the outcomes")
    arc, lines = arcs(P, keys, episode); say("arcs")
    rows, spans = ties(P); motion = tie_motion(rows, spans, P); say("ties")

    # for the view: each show's episodes on a flat picture of its own (two main directions), and every season's numbers
    view = {}
    for s in dict.fromkeys(shows):
        i = [j for j, k in enumerate(keys) if k[0] == s]; x = X["minilm"][i]; pts, lab = [], []
        for sn in dict.fromkeys(keys[j][1] for j in i):
            for e in dict.fromkeys(int(episode[j]) for j in i if keys[j][1] == sn):
                pts.append(np.mean([X["minilm"][j] for j in i if keys[j][1] == sn and episode[j] == e], 0)); lab.append((sn, e, next(P[j]["title"] for j in i if keys[j][1] == sn and episode[j] == e)))
        Z = np.array(pts); Z = Z - Z.mean(0); U, sv, _ = np.linalg.svd(Z, full_matrices=False); xy = U[:, :2] * sv[:2]; xy = xy / np.abs(xy).max()
        view[s] = dict(keeps=float((sv[:2] ** 2).sum() / (sv ** 2).sum()), episodes=[dict(season=a, episode=b, title=c, xy=q) for (a, b, c), q in zip(lab, xy)])
    seasons = []
    for j, key in enumerate(K):
        r = dict(show=key[0], season=key[1], passages=T[j], words=words[j], order={})
        for k in X:
            for i, m in enumerate(S.MEASURES):
                n = R[k][j]["passages"]["null"]["episodes"][:, i]; v = R[k][j]["passages"]["real"][i]; c = np.exp(np.log(n).mean())
                r["order"].setdefault(m, {})[k] = dict(ratio=v / c, low=np.quantile(n, .025) / c, high=np.quantile(n, .975) / c)
        r["volume"] = {k: F[k]["volume"][j] for k in X}; r["speed"] = {k: F[k]["speed"][j] for k in X}
        if key in lines: r["arc"] = {k: (v - v.mean()) / v.std() for k, v in lines[key].items()}
        seasons.append(r)
    out = dict(evidence=dict(tag="calculated", method=f"{len(P)} passages of Wikipedia episode summary, names masked, read in order. Measures as defined by Toubia, Berger and Eliashberg (PNAS 2021); word vectors by Mikolov et al. 2018, checked with two sentence models; {S.N} shuffles per season."),
               size=dict(passages=len(P), seasons=len(K), shows=len(set(shows)), words_per_season=float(np.median(words)), words_per_passage=float(words.sum() / T.sum()), longest_show=int(max(np.bincount(np.unique(shows, return_inverse=True)[1], words)))),
               readings=READINGS, tests=tests, beats=beats, lags=lags, kinds=kinds, outcomes=outcomes, arcs=arc, ties=dict(rows=rows, spans=len(spans), motion=motion), seasons=seasons, view=view)
    json.dump(tidy(out), open(os.path.join(ROOT, "public/data/shapes.json"), "w"), ensure_ascii=False, separators=(",", ":")); say("written")
    o = tidy(out); print("beats", o["beats"]); print("lags", o["lags"])
    for m, v in o["kinds"].items(): print(m, v)
    for q, v in o["outcomes"].items():
        print("\n", q, v["positives"], "of", v["n"], "too few" if v.get("too_few") else "")
        for k, r in v.get("results", {}).items(): print(f"    {k:36} AUC {r['auc']:.2f} chance {r['chance_low']:.2f}-{r['chance_high']:.2f} p {r['p']:.3f}")
    print("\narcs", o["arcs"]); print("\nties spans", len(spans), "pairs", len(rows), "5+ spans", sum(r["spans"] >= 5 for r in rows), "5+ with only two", sum(r["only_two"] >= 5 for r in rows), sum(r["only_two"] for r in rows), motion)


if __name__ == "__main__":
    main()
