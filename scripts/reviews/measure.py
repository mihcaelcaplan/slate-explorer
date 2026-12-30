"""Everything that is committed, made from the ignored cache: review facts and measures, passage vectors, and the tests.

data/reviews/shows/<show>.json   one row per review: outlet, critic, date, address, hash, length, shares, performers singled out
data/reviews/pulled.json         every address tried and why it was not read or does not count
data/reviews/vectors.npz         one vector per passage (names masked), no text
data/reviews/findings.json       does anything appear across shows?
"""
import collections, glob, hashlib, html, json, os, re, sys, time
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
import find as F, sort as Z, text
sys.path.insert(0, os.path.join(F.ROOT, "scripts", "clusters"))
import build as K, mask, vectors
vectors.HERE = F.HERE
from joblib import Parallel, delayed

OUT = os.path.join(F.ROOT, "data", "reviews")
PANEL = ["variety.com", "indiewire.com", "tvguide.com", "thewrap.com", "pastemagazine.com", "slantmagazine.com", "avclub.com", "denofgeek.com"]   # open outlets that cover most shows
KNOWS = re.compile(r"\b(?:already|has been|was|been) (?:renewed|green-?lit|picked up|ordered)|(?:second|2nd) season (?:is|has|was|already|in the works|has already)|renewed for|two-season (?:order|commitment)|season (?:two|2) (?:is|has|was) (?:already|in|been|on)", re.I)
TRAITS = "funny warm tender charming charismatic menacing vulnerable magnetic restrained subtle nuanced quiet understated intense raw weary haunted cold icy brittle sharp dry deadpan natural naturalistic believable convincing unrecognizable physical volcanic manic sly slippery oily grumpy gruff sad soulful heartbreaking moving compelling commanding commanding stiff flat wooden miscast underused wasted bland one-note over-the-top grounded lived-in effortless fierce playful goofy sincere earnest awkward lovable sympathetic".split()
GOOD = ["This is excellent.", "It is wonderful and a complete success.", "A brilliant, superb, impressive piece of work.", "The show is great.", "It works beautifully."]
BAD = ["This is terrible.", "It is awful and a complete failure.", "A dull, weak, disappointing piece of work.", "The show is bad.", "It does not work at all."]
FEEL = {"warmth": "It is warm, kind and affectionate.", "amusement": "It is funny and makes you laugh.", "wonder": "It is full of awe and wonder.", "hope": "It is hopeful and uplifting.",
        "longing": "It is full of longing and yearning.", "grief": "It is about grief and loss, and very sad.", "shame": "It is embarrassing and humiliating to watch, full of shame.",
        "anger": "It is angry and makes you furious at injustice.", "dread": "It is eerie, ominous and full of dread.", "tension": "It is tense, gripping and suspenseful."}
CORE = {os.path.basename(f)[:-5] for f in glob.glob(os.path.join(F.ROOT, "data/shows/*.json"))}
sha = lambda t: hashlib.sha256(t.encode()).hexdigest()


def passages(S, keep):
    """Kept sentences of one review gathered into pieces of about 60 words, in reading order."""
    out = []
    for rid in dict.fromkeys(s["review"] for s in S):
        now = []
        def close():
            if sum(len(x["text"].split()) for x in now) >= 25: out.append(list(now))
            now.clear()
        for s, k in ((s, k) for s, k in zip(S, keep) if s["review"] == rid):
            if not k: continue
            if now and s["para"] - now[-1]["para"] > 2: close()
            now.append(s)
            if sum(len(x["text"].split()) for x in now) >= 55: close()
        close()
    return out


def without(X, ways):
    """Takes directions out of every vector."""
    Q, _ = np.linalg.qr(np.stack(ways).T); X = X - X @ Q @ Q.T
    return X / np.linalg.norm(X, axis=1, keepdims=True)


def main():
    t0 = time.time(); say = lambda m: print(f"{time.time() - t0:4.0f}s {m}", flush=True)
    every = text.reviews(); R, S, cast = Z.load(); M = Z.masked(S)
    V = vectors.embed("bge-small", M, Z.MODELS, 4); X = np.hstack([V * 3, Z.cues(S)])
    at = {s["id"]: i for i, s in enumerate(S)}; L = [l for l in json.load(open(os.path.join(OUT, "labels.json")))["labels"] if l["id"] in at]
    ix = [at[l["id"]] for l in L]; topic = Z.model().fit(X[ix], [l["topic"] for l in L]).predict(X); jm = Z.model().fit(X[ix], [l["judges"] for l in L]); judges = jm.predict(X)
    say(f"{len(S)} sentences sorted: {dict(collections.Counter(topic))}, judging {judges.mean():.2f}")

    os.makedirs(os.path.join(OUT, "shows"), exist_ok=True)
    how = {"tag": "calculated", "method": "Sentences sorted by a small classifier trained on data/reviews/labels.json; held-out accuracy is in findings.json."}
    by = collections.defaultdict(list)
    for i, s in enumerate(S): by[s["review"]].append(i)
    full = {sid: {} for sid in cast}
    for sid, names in cast.items():
        for n in names: full[sid].setdefault(n.split()[-1], n)
    for sid in sorted(cast):
        rows, people = [], collections.defaultdict(lambda: dict(reviews=set(), judged=set(), words=collections.Counter()))
        for r in (r for r in R if r["show"] == sid):
            ii = by[r["id"]]; n = max(1, len(ii)); body = " ".join(r["paragraphs"])
            named = set()
            for i in ii:
                if topic[i] != "P": continue
                who = {a if " " in a else full[sid].get(a, a) for a in S[i]["actor"]}; named |= who
                for w in who:
                    people[w]["reviews"].add(r["id"])
                    if judges[i]: people[w]["judged"].add(r["id"])
                    if len(who) == 1: people[w]["words"].update({t for t in TRAITS if re.search(rf"\b{t}\b", S[i]["text"], re.I)})
            rows.append(dict(id=r["id"], outlet=r["outlet"], critic=html.unescape(r["critic"]) if r["critic"] else None, date=r["date"], days_from_premiere=r["days"], url=r["url"], retrieved=r["retrieved"], sha256=sha(body), words=len(body.split()),
                             found_through=r["via"], panel=r["outlet"] in PANEL, mentions_renewal=bool(KNOWS.search(body)),
                             shares={k: round(sum(topic[i] == t for i in ii) / n, 2) for t, k in dict(S="story", P="performance", E="experience", C="craft", B="background", V="verdict").items()},
                             judging=round(float(np.mean([judges[i] for i in ii])), 2), performers=sorted(named),
                             evidence={"date": {"tag": "fact", "source": r["url"], "reason": f"Publication date from {r['date_from']}, checked against the premiere."}, "shares": how, "judging": how, "performers": how}))
        singled = [dict(name=k, reviews=len(v["reviews"]), judged_in=len(v["judged"]), words=[w for w, c in sorted(v["words"].items(), key=lambda kv: (-kv[1], kv[0]))[:6]]) for k, v in sorted(people.items(), key=lambda kv: (-len(kv[1]["reviews"]), kv[0])) if len(v["reviews"]) > 1 or v["words"]]
        prem = json.load(open(os.path.join(F.CACHE, "found.json")))[sid]["premiere"]
        json.dump(dict(show=sid, premiere=prem, reviews=sorted(rows, key=lambda r: r["date"]), performers=singled,
                       in_the_24=sid in CORE, evidence={"premiere": {"tag": "fact", "source": json.load(open(os.path.join(F.ROOT, f"data/shows/{sid}.json")))["evidence"]["title"]["source"]} if sid in CORE else {"tag": "fact", "source": min((r for r in rows), key=lambda r: abs(r["days_from_premiere"]))["url"], "reason": "Date from scripts/reviews/extra.json, held against the dates of the reviews; not yet checked on Wikipedia."},
                                 "performers": {**how, "reason": "How many reviews discuss a performer, in how many of them with a judgement, and which words from a fixed list stand in sentences about that performer alone. The words are not always praise."}}),
                  open(os.path.join(OUT, "shows", sid + ".json"), "w"), indent=2, ensure_ascii=False)
    pulled = [dict(show=r["show"], url=r["url"], outlet=r["outlet"], counts=not r["why"], why=r["why"]) for r in every] + \
             [dict(show=x["show"], url=x["url"], outlet=x["host"], counts=False, why=x["why"]) for x in json.load(open(os.path.join(F.CACHE, "log.json"))) if not x["got"]]
    json.dump(pulled, open(os.path.join(OUT, "pulled.json"), "w"), indent=1, ensure_ascii=False)

    # ---- the unsupervised step: panel outlets only, so no show has more than eight reviews ----
    panel = {r["id"] for r in R if r["outlet"] in PANEL}
    keep = [t in "ECP" and s["review"] in panel for t, s in zip(topic, S)]; P = passages(S, keep)
    json.dump([(p[0]["show"], p[0]["outlet"], " ".join(x["text"] for x in p)) for p in P], open(os.path.join(F.CACHE, "passages_all.json"), "w"), ensure_ascii=False)
    P = [p for p in P if p[0]["show"] in CORE]             # the findings stay on the 24 shows that have hand scores
    masked = dict(zip([s["id"] for s in S], M)); shows = np.array([p[0]["show"] for p in P]); rev = np.array([p[0]["review"] for p in P]); outlet = np.array([p[0]["outlet"] for p in P])
    world = {s: json.load(open(os.path.join(F.ROOT, f"data/shows/{s}.json"))).get("world") or s for s in set(shows)}; worlds = np.array([world[s] for s in shows])
    names = [" ".join(" ".join(masked[x["id"]] for x in p).split()[:200]) for p in P]; own = mask.own_words(names, worlds); words = mask.mask_words(names, own)
    raw = [" ".join(" ".join(x["text"] for x in p).split()[:200]) for p in P]
    pj = np.array([np.mean([judges[at[x["id"]]] for x in p]) for p in P]); kinds = ["".join(topic[at[x["id"]]] for x in p) for p in P]
    two = ["minilm", "bge-small"]; E = {m: vectors.embed(m, words, Z.MODELS, 4) for m in two}; N = {m: vectors.embed(m, names, Z.MODELS, 4) for m in two}; W = vectors.embed("minilm", raw, Z.MODELS, 4)
    say(f"{len(P)} passages from {len(set(shows))} shows, {len(own)} show-only words masked")
    clean = {}
    for m in two:
        g, b = vectors.embed(m, GOOD, Z.MODELS, 4), vectors.embed(m, BAD, Z.MODELS, 4); praise = g.mean(0) - b.mean(0)
        XX = E[m] - E[m].mean(0); lean = (XX * (pj - pj.mean())[:, None]).sum(0)               # the direction that judging passages share
        clean[m] = without(E[m], [praise / np.linalg.norm(praise), lean / np.linalg.norm(lean)])
    np.savez_compressed(os.path.join(OUT, "vectors.npz"), id=np.array([sha(r)[:16] for r in raw]), show=shows, review=rev, vector=E["minilm"].astype(np.float16))
    A, B = clean["minilm"], clean["bge-small"]; sweep = [3, 4, 5, 6, 7, 8, 10]
    jobs = [delayed(K.trial)(A, B, k, shows, worlds) for k in sweep] + [delayed(K.trial)(E["minilm"], E["bge-small"], k, shows, worlds) for k in sweep] + [delayed(K.trial)(K.centred(A, shows), K.centred(B, shows), k, shows, worlds) for k in sweep] + [delayed(K.shuffled_run)(A, B, shows, worlds, s) for s in range(4)]
    done = Parallel(4)(jobs); n = len(sweep); real, with_verdict, bare, noise = done[:n], done[n:2 * n], done[2 * n:3 * n], done[3 * n:]
    best = K.choose(real); a, k = best["labels"], best["k"]; vocab = K.words_of(words, a, k, shows); say("clusters tested")
    ladder = [K.ladder_step(nm, v, shows, worlds) for nm, v in (("As written", W), ("Names masked", N["minilm"]), ("Words of one show masked too", E["minilm"]), ("Verdict directions out too", A))]
    def share(l, X):       # how much of the spread a grouping explains
        X = X - X.mean(0); return float(sum((l == g).sum() * (X[l == g].mean(0) ** 2).sum() for g in np.unique(l)) / (X ** 2).sum())
    ids = sorted(set(shows)); mix = {s: np.bincount(a[shows == s], minlength=k) / (shows == s).sum() for s in ids}
    feel = K.against_feelings(mix, ids, k)
    # a direct reading: how close each show's passages sit to a plain sentence for each of the ten feelings
    H = []
    for s in ids:
        ps = json.load(open(os.path.join(F.ROOT, f"data/feelings/{s}.json")))["periods"]; H.append([ps[0]["elements"][e]["score"] for e in FEEL])
    H = np.array(H, float); direct = {}
    for m in two:
        Q = without(vectors.embed(m, list(FEEL.values()), Z.MODELS, 4), [np.eye(E[m].shape[1])[0] * 0 + (vectors.embed(m, GOOD, Z.MODELS, 4).mean(0) - vectors.embed(m, BAD, Z.MODELS, 4).mean(0))])
        sim = clean[m] @ Q.T; T = np.array([np.sort(sim[shows == s], 0)[-max(3, (shows == s).sum() // 4):].mean(0) for s in ids]); T = T - T.mean(1, keepdims=True)
        rk = K.rank(T).T @ K.rank(H); d = np.diag(rk); rng = np.random.default_rng(0); null = np.array([np.diag(K.rank(T).T @ K.rank(H)[rng.permutation(len(ids))]) for _ in range(4000)])
        direct[m] = dict(rho=dict(zip(FEEL, d)), mean=float(d.mean()), p_mean=float((1 + (null.mean(1) >= d.mean()).sum()) / 4001), p_each=dict(zip(FEEL, [(1 + (np.max(null, 1) >= x).sum()) / 4001 for x in d])))
    small = lambda ts: [dict(k=t["k"], holds=int(t["holds"].sum()), covers=t["covers"], second_model=float(t["second"].mean())) for t in ts]
    clusters = [dict(id=c, size=int((a == c).sum()), holds=bool(best["holds"][c]), words=vocab[c], judging=float(pj[a == c].mean()), about={t: float(np.mean([x.count(t) / len(x) for x, y in zip(kinds, a) if y == c])) for t in "ECP"},
                     tests={x: float(best[y][c]) for x, y in dict(reseed="reseed", second_model="second", show_only="show_only", quarter_dropped="drop", worlds="worlds").items()}, top_shows=[s for s, _ in sorted(mix.items(), key=lambda kv: -kv[1][c])[:5]]) for c in range(k)]
    held = json.load(open(os.path.join(OUT, "separation.json"))) if os.path.exists(os.path.join(OUT, "separation.json")) else None
    res = dict(evidence=dict(tag="calculated", method="Passages about experience, craft and performance from eight outlets; names, show-only words and the praise direction removed; k-means; same tests as scripts/clusters."), passages=len(P), shows=len(ids), panel=PANEL,
               ladder=ladder, explained_by=dict(show=share(shows, A), outlet=share(outlet, A), review=share(rev, A), show_by_chance=(len(ids) - 1) / (len(P) - 1), outlet_by_chance=(len(set(outlet)) - 1) / (len(P) - 1)),
               sweep=small(real), sweep_with_verdict=small(with_verdict), sweep_show_removed=small(bare), shuffled=noise, chosen=k, clusters=clusters, against_feelings=feel, direct_reading=direct, separation=held)
    json.dump(K.tidy(res), open(os.path.join(OUT, "findings.json"), "w"), indent=1, ensure_ascii=False)
    r = K.tidy(res); [print(x, r[x]) for x in ("ladder", "explained_by", "sweep", "sweep_with_verdict", "sweep_show_removed", "shuffled")]
    for c in r["clusters"]: print(c)
    print("feelings whole", feel["whole_r"], feel["whole_p"], "min p", feel["p"].min()); print(r["direct_reading"]); say("done")
    np.save(os.path.join(F.CACHE, "labels.npy"), a); json.dump(raw, open(os.path.join(F.CACHE, "passages.json"), "w"), ensure_ascii=False)


if __name__ == "__main__": main()
