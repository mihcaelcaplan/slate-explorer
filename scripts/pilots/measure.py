"""Paths and arcs through each script, each against the same script with its scenes in random order.

  scripts/embed/.venv/bin/python scripts/pilots/measure.py       (the environment `npm run embed` makes)

Path (Toubia, Berger & Eliashberg 2021, PNAS 118(26), doi 10.1073/pnas.2011695118; read from the authors' PDF):
  speed          = sum of Euclidean distances between consecutive points / (T - 1)
  volume         = geometric mean of the axis lengths of the minimum-volume ellipsoid around all points, found in the
                   subspace the points span when T is not larger than the dimension
  circuitousness = distance travelled / length of the shortest path with the same first and last point
They use windows of about 250 words, whole sentences, and mean word2vec vectors. Here the points are sentence-model
vectors, first per scene and then per 250-word window, so the numbers do not compare with theirs.

Arc (Reagan et al. 2016, arXiv 1606.07772): mean labMT happiness per stretch of text. They call 10,000 words the
minimum for one stable score. A whole script has about that many, so the arcs here are far below their minimum.
"""
import concurrent.futures as cf, hashlib, io, json, math, os, re, sys, tarfile, urllib.request, zipfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", ".."); OUT = os.path.join(ROOT, "data", "pilots"); CACHE = os.path.join(HERE, ".cache")
sys.path.insert(0, os.path.join(ROOT, "scripts", "embed"))
import embed
SHUFFLES, MODES, MIN_WORDS = 2000, 3, 5
PYPI = {"labmt": ("labMTsimple", "2.8.8", ".tar.gz", "labMT1.txt"), "vader": ("vaderSentiment", "3.3.2", ".whl", "vader_lexicon.txt")}


def lexicon(name):
    """Word -> score, from the published package. labMT: 1 to 9, words between 4 and 6 left out as its authors do. VADER: -4 to 4."""
    path = os.path.join(CACHE, name + ".txt")
    if not os.path.exists(path):
        pkg, ver, ext, member = PYPI[name]
        url = next(u["url"] for u in json.load(urllib.request.urlopen(f"https://pypi.org/pypi/{pkg}/{ver}/json"))["urls"] if u["url"].endswith(ext))
        raw = io.BytesIO(urllib.request.urlopen(url).read())
        if ext == ".whl": z = zipfile.ZipFile(raw); data = z.read(next(n for n in z.namelist() if n.endswith(member)))
        else: z = tarfile.open(fileobj=raw); data = z.extractfile(next(m for m in z.getmembers() if m.name.endswith("/" + member))).read()
        open(path, "wb").write(data)
    out = {}
    for l in open(path, encoding="utf8"):
        p = l.rstrip("\n").split("\t")
        try: w, v = (p[0], float(p[2])) if name == "labmt" else (p[0], float(p[1]))
        except (ValueError, IndexError): continue
        if name != "labmt" or not 4 < v < 6: out[w.lower()] = v
    assert len(out) > 3000, (name, len(out)); return out


def sentences(t): return [s for s in re.split(r"(?<=[.!?…])[\"”’)]*\s+(?=[\"“‘(A-Z0-9])", t) if s.strip()]


def scene_vector(emb, text):
    """Mean of the vectors of ~80-word pieces, weighted by length: a scene is longer than the models can read at once."""
    parts, now = [], []
    for s in sentences(text):
        if now and len(" ".join(now).split()) + len(s.split()) > 80: parts.append(" ".join(now)); now = []
        now.append(s)
    parts.append(" ".join(now)); w = np.array([len(p.split()) for p in parts], float)
    return (np.stack([emb(p) for p in parts]) * w[:, None]).sum(0) / w.sum()


def windows(texts, size=250):
    out, now, n = [], [], 0
    for s in (s for t in texts for s in sentences(t)):
        now.append(s); n += len(s.split())
        if n >= size: out.append(" ".join(now)); now, n = [], 0
    if n > size / 2: out.append(" ".join(now))
    return out


def dist(V): return np.sqrt(np.maximum(((V[:, None] - V[None]) ** 2).sum(-1), 0))


def volume(V, tol=1e-4):
    """Khachiyan's algorithm for the minimum-volume ellipsoid (Moshtagh), inside the subspace the points span."""
    X = V - V.mean(0); U, s, _ = np.linalg.svd(X, full_matrices=False); r = int((s > s[0] * 1e-8).sum()); P = (U[:, :r] * s[:r]).T
    d, N = P.shape; Q = np.vstack([P, np.ones(N)]); u = np.full(N, 1 / N)
    for _ in range(200000):
        M = np.einsum("ij,ji->i", Q.T @ np.linalg.inv((Q * u) @ Q.T), Q); j = int(M.argmax())
        if M[j] - d - 1 < tol * (d + 1): break
        step = (M[j] - d - 1) / ((d + 1) * (M[j] - 1)); u *= 1 - step; u[j] += step
    c = P @ u; A = np.linalg.inv((P * u) @ P.T - np.outer(c, c)) / d
    return float(np.exp(np.mean(np.log(1 / np.sqrt(np.linalg.eigvalsh(A)))))), r


def shortest(D, rng, starts=30):
    """Shortest path found from first to last point: nearest neighbour and random starts, improved by 2-opt and moving runs of 1-3."""
    n = len(D); best = np.inf
    for k in range(starts):
        if k == 0:
            left, p = set(range(1, n - 1)), [0]
            while left: j = min(left, key=lambda j: D[p[-1], j]); p.append(j); left.remove(j)
            p.append(n - 1)
        elif k == 1: p = list(range(n))
        else: p = [0, *(rng.permutation(n - 2) + 1), n - 1]
        better = True
        while better:
            better = False
            for i in range(1, n - 2):
                a = np.array(p); js = np.arange(i + 1, n - 1)
                gain = D[a[i - 1], a[i]] + D[a[js], a[js + 1]] - D[a[i - 1], a[js]] - D[a[i], a[js + 1]]
                j = int(gain.argmax())
                if gain[j] > 1e-10: p[i:js[j] + 1] = p[i:js[j] + 1][::-1]; better = True
            for L in (1, 2, 3):
                for i in range(1, n - 1 - L):
                    seg = p[i:i + L]; rest = np.array(p[:i] + p[i + L:])
                    cut = D[p[i - 1], p[i]] + D[p[i + L - 1], p[i + L]] - D[p[i - 1], p[i + L]]
                    base = D[rest[:-1], rest[1:]]; f = D[rest[:-1], seg[0]] + D[seg[-1], rest[1:]] - base; b = D[rest[:-1], seg[-1]] + D[seg[0], rest[1:]] - base
                    j = int(np.minimum(f, b).argmin())
                    if cut - min(f[j], b[j]) > 1e-10: p = list(rest[:j + 1]) + (seg if f[j] <= b[j] else seg[::-1]) + list(rest[j + 1:]); better = True
        best = min(best, float(D[p[:-1], p[1:]].sum()))
    return best


def unrelated(id):
    """Pairs of scenes that share no speaker and no place word: True where a likeness cannot come from the same people or set."""
    S = [s for s in json.load(open(os.path.join(CACHE, "parsed", id + ".json")))["scenes"] if len(" ".join(b["text"] for b in s["blocks"]).split()) >= MIN_WORDS]
    who = [{b["who"] for b in s["blocks"] if b["kind"] == "dialogue"} for s in S]
    stop = {"int", "ext", "day", "night", "later", "continuous", "same", "time", "moments", "morning", "evening", "dawn", "dusk", "the", "chicago", "pripyat", "chernobyl"}
    place = [{w for w in re.findall(r"[a-z']{3,}", s["heading"].lower()) if w not in stop} for s in S]
    return np.array([[not (who[i] & who[j]) and not (place[i] & place[j]) for j in range(len(S))] for i in range(len(S))])


def unrelated_steps(D, M, rng):
    """Mean length of the steps between unrelated neighbours, against the same in random order."""
    n = len(D); f = lambda p: (lambda m: D[p[:-1], p[1:]][m].mean() if m.sum() > 2 else np.nan)(M[p[:-1], p[1:]])
    a = np.arange(n); true = f(a); steps = int(M[a[:-1], a[1:]].sum())
    if not true == true: return dict(steps=steps, p_slower=None)
    null = np.array([f(np.r_[0, rng.permutation(n - 2) + 1, n - 1]) for _ in range(SHUFFLES)]); null = null[~np.isnan(null)]
    return dict(steps=steps, mean_step=round(float(true), 4), shuffled=round(float(null.mean()), 4), z=round(float((true - null.mean()) / null.std()), 2), p_slower=round(float((1 + (null <= true).sum()) / (len(null) + 1)), 4))


def path_stats(V, rng):
    D = dist(V); n = len(D); true = float(D[np.arange(n - 1), np.arange(1, n)].sum()); short = shortest(D, rng); vol, r = volume(V)
    null = np.empty(SHUFFLES)
    for k in range(SHUFFLES):                                   # first and last stay put, so the shortest path stays the same
        p = np.r_[0, rng.permutation(n - 2) + 1, n - 1]; null[k] = D[p[:-1], p[1:]].sum()
    low = (1 + (null <= true).sum()) / (SHUFFLES + 1); high = (1 + (null >= true).sum()) / (SHUFFLES + 1)
    return dict(points=n, speed=round(true / (n - 1), 4), circuitousness=round(true / short, 4), volume=round(vol, 4), volume_dimensions=r,
                shuffled_speed=round(null.mean() / (n - 1), 4), shuffled_circuitousness=round(null.mean() / short, 4), z=round((true - null.mean()) / null.std(), 2), p_slower=round(low, 4), p_faster=round(high, 4)), D


def score(text, lex):
    v = [lex[w] for w in re.findall(r"[a-z']+", text.lower().replace("’", "'")) if w in lex]
    return sum(v), len(v)


def arc_stats(pairs, rng):
    """How much of the change in mood is a slow shape (the first three cosine waves), against scenes in random order."""
    tot, cnt = np.array(pairs, float).T; w = cnt; ok = w > 0; mean = tot[ok].sum() / w[ok].sum(); y = np.where(ok, tot / np.maximum(w, 1), mean) - mean
    def fit(y, w):
        x = (np.cumsum(w) - w / 2) / w.sum(); B = np.stack([np.ones_like(x)] + [np.cos(np.pi * k * x) for k in range(1, MODES + 1)], 1); s = np.sqrt(w)
        c, *_ = np.linalg.lstsq(B * s[:, None], y * s, rcond=None); return 1 - (w * (y - B @ c) ** 2).sum() / (w * (y - (w * y).sum() / w.sum()) ** 2).sum(), c
    y, w = y[ok], w[ok]; true, c = fit(y, w); null = np.empty(SHUFFLES)
    for k in range(SHUFFLES): p = rng.permutation(len(y)); null[k] = fit(y[p], w[p])[0]
    grid = np.linspace(0, 1, 21); curve = sum(c[k] * np.cos(np.pi * k * grid) for k in range(1, MODES + 1))
    names = {1: ("fall", "rise"), 2: ("fall then rise", "rise then fall"), 3: ("fall, rise, fall", "rise, fall, rise")}
    k = int(np.abs(c[1:]).argmax()) + 1
    return dict(rated_words=int(cnt.sum()), smooth_share=round(true, 4), shuffled_smooth_share=round(null.mean(), 4), p=round((1 + (null >= true).sum()) / (SHUFFLES + 1), 4), main_shape=names[k][0 if c[k] > 0 else 1], curve=[round(float(v), 4) for v in curve])


def one(job):
    id, name, V, Vw, seed = job; rng = np.random.default_rng(seed)
    a, D = path_stats(V, rng); b, _ = path_stats(Vw, rng); a["unrelated_steps"] = unrelated_steps(D, unrelated(id), rng); return id, name, a, b, [round(float(D[i, i + 1]), 4) for i in range(len(D) - 1)]


def scene_texts(id):
    S = json.load(open(os.path.join(CACHE, "parsed", id + ".json")))["scenes"]
    return [t for t in (" ".join(b["text"] for b in s["blocks"]) for s in S) if len(t.split()) >= MIN_WORDS]


_models = {}
def vectors(job):
    """Vectors of the scenes and of the 250-word windows of one script, kept in the cache until its text or this rule changes."""
    id, m = job; texts = scene_texts(id); key = hashlib.sha256(json.dumps([texts, embed.MODELS[m]["revision"], "80 words"]).encode()).hexdigest()[:16]
    path = os.path.join(CACHE, "vectors", key + ".npz")
    if not os.path.exists(path):
        if m not in _models: _models[m] = embed.Embedder(embed.MODELS[m])
        os.makedirs(os.path.dirname(path), exist_ok=True)
        np.savez(path, s=np.stack([scene_vector(_models[m], t) for t in texts]), w=np.stack([scene_vector(_models[m], t) for t in windows(texts)]))
    z = np.load(path); return job, (z["s"], z["w"])


def fisher(ps):
    from scipy.stats import chi2; return float(chi2.sf(-2 * sum(math.log(p) for p in ps), 2 * len(ps)))


def main():
    parse = {s["id"]: s for s in json.load(open(os.path.join(OUT, "parse.json")))["scripts"]}; ids = [i for i in parse if parse[i]["quality"]["passed"]]
    jobs, arcs = [], {}; lex = {n: lexicon(n) for n in PYPI}
    with cf.ProcessPoolExecutor(os.cpu_count() or 1) as ex: got = dict(ex.map(vectors, [(i, m) for m in range(len(embed.MODELS)) for i in ids]))
    for m, spec in enumerate(embed.MODELS):
        for n, i in enumerate(ids):
            jobs.append((i, spec["id"], *got[i, m], 1000 * m + n))
            if m == 0: arcs[i] = {k: arc_stats([score(t, l) for t in scene_texts(i)], np.random.default_rng(n)) for k, l in lex.items()}
    res = {i: dict(id=i, show=parse[i]["show"], episode=parse[i]["episode"], pilot=parse[i]["pilot"], paths={}, arc=arcs[i]) for i in ids}
    with cf.ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as ex:
        for i, name, a, b, steps in ex.map(one, jobs): res[i]["paths"][name] = dict(scenes=a, windows=b, scene_steps=steps)
    for i in ids: res[i]["arc_agreement"] = round(float(np.corrcoef(*[arcs[i][k]["curve"] for k in PYPI])[0, 1]), 3)
    R = list(res.values()); S = dict(scripts=len(R), shows=len({r["show"] for r in R}))
    for name in (s["id"] for s in embed.MODELS):
        for unit in ("scenes", "windows"):
            ps = [r["paths"][name][unit]["p_slower"] for r in R]; S[f"path, {unit}, {name}"] = dict(slower_than_shuffled_p05=sum(p <= .05 for p in ps), faster_than_shuffled_p05=sum(r["paths"][name][unit]["p_faster"] <= .05 for r in R), median_z=float(np.median([r["paths"][name][unit]["z"] for r in R])), fisher_p=fisher(ps))
        u = [r["paths"][name]["scenes"]["unrelated_steps"] for r in R]; ps = [x["p_slower"] for x in u if x["p_slower"]]
        S[f"path, scenes that share no speaker or place, {name}"] = dict(scripts=len(ps), slower_than_shuffled_p05=sum(p <= .05 for p in ps), median_z=float(np.median([x["z"] for x in u if x["p_slower"]])), fisher_p=fisher(ps))
    for k in PYPI:
        ps = [r["arc"][k]["p"] for r in R]; S[f"arc, {k}"] = dict(beats_shuffled_p05=sum(p <= .05 for p in ps), expected_by_chance=round(.05 * len(R), 2), fisher_p=fisher(ps))
    S["arc, both word lists"] = dict(median_agreement=float(np.median([r["arc_agreement"] for r in R])), both_beat_shuffled=sum(all(r["arc"][k]["p"] <= .05 for k in PYPI) for r in R))
    json.dump(dict(note="Numbers only. First and last scene stay in place when scenes are shuffled, so speed and circuitousness are one test and not two; volume does not depend on order and cannot be tested this way.", evidence={"scripts": {"tag": "calculated", "method": f"scripts/pilots/measure.py; {SHUFFLES} shuffles per script; models {', '.join(s['id'] for s in embed.MODELS)}"}}, summary=S, scripts=R), open(os.path.join(OUT, "measures.json"), "w"), indent=1, ensure_ascii=False, default=lambda v: v.item())
    for k, v in S.items(): print(k, v)


if __name__ == "__main__": main()
