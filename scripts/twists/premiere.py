"""Does the opening text still predict a long run when it is the page as it stood BEFORE the premiere?
Reads data/pool/_premiere (pool-b lane) and its fixed sample; writes data/twists/premiere.json.

The predictor learns from today's openings of other shows (the whole sample is held out), then scores each sampled show twice:
on the text of before the premiere and on today's text, the SAME shows, story sentences only, tense and status words out, one
length. Beside both: network, period and genre alone, and whether a page existed at all. Sample is balanced, so 0.5 is a coin.
"""
import json, os, re, subprocess, sys
import numpy as np
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
import outcome, pairs, pool, tests
from pool import roster

STATUS = re.compile(r"\b(upcoming|forthcoming|planned|proposed|will (?:be |also )?|is (?:set|expected|scheduled|due|slated) to|was|were|is|are|had|has|have|been|currently|former(?:ly)?|new|original|ended|ran|running|short-lived|cult|hit|popular)\b\s*", re.I)
UK, STREAM = {"bbc", "itv", "channel-4", "sky"}, {"netflix", "amazon", "disney-plus", "hulu", "peacock", "paramount-plus"}


def neutral(raw, ids, titles):
    M = roster.masked([re.sub(r"(?<![.!?\"”'’)])\s*\n+", ". ", t).replace("\n", " ") for t in raw], ids, titles=titles)
    return [roster.opening(re.sub(r"\s+", " ", STATUS.sub("", pool.telling(pool.BRACKETS.sub("", m)))), pool.WORDS) for m in M]


def best(open_, prem, ids, titles):
    """The opening, or the start of the premise where the opening keeps too little story: the same rule on both sides."""
    a, b = neutral(open_, ids, titles), neutral(prem, ids, titles)
    return [x if len(x.split()) >= 20 or len(x.split()) >= len(z.split()) else z for x, z in zip(a, b)]


def auc(y, s): return float(roc_auc_score(y, s)) if 0 < sum(y) < len(y) else None


def today(git):
    """The sampled shows' current records, from the pool branches as they are now. The frozen snapshot is not touched."""
    import io, tarfile, shutil
    roots = []
    for b in pool.BRANCHES:
        git("fetch", "-q", "origin", f"+refs/heads/{b}:refs/remotes/origin/{b}"); w = os.path.join(pool.CACHE, "now-" + b.split("/")[1]); shutil.rmtree(w, ignore_errors=True); os.makedirs(w)
        tar = subprocess.run(["git", "archive", "origin/" + b, "data/pool", ":(exclude)data/pool/_premiere"], cwd=pool.ROOT, capture_output=True).stdout
        tarfile.open(fileobj=io.BytesIO(tar)).extractall(w, filter="data"); roots.append(os.path.join(w, "data/pool"))
    R = {r["url"]: r for r in pool.records(roots) if r["url"] and r["year"]}
    for r in R.values(): r["kinds"] = pool.kinds(r)
    return R


def main():
    git = lambda *a: subprocess.run(["git", *a], cwd=pool.ROOT, capture_output=True, text=True).stdout; ref = "origin/lane/pool-b"
    git("fetch", "-q", "origin", "+refs/heads/lane/pool-b:refs/remotes/" + ref); sample = json.loads(git("show", ref + ":scripts/pool/b/premiere_sample.json")); held = {s["wikipedia_url"] for s in sample}
    got = [json.loads(git("show", f"{ref}:{f}")) for f in git("ls-tree", "-r", "--name-only", ref, "data/pool/_premiere").split("\n") if f.endswith(".json") and not os.path.basename(f).startswith("_")]
    got = [g for g in got if g.get("wikipedia_url") in held and g.get("page_then")]
    print("fetched", len(got), "of", len(sample)); y_all = np.array([g["seasons"] >= outcome.LONG for g in got], int); had = np.array([g["page_then"] != "no page yet" for g in got], int)
    d = pairs.setup(); R = d["R"]; N = today(git); R = list(R); by = {}
    for u in held:
        if u in N: by[u] = len(R); R.append(N[u])          # added at the end: scored, never trained on
    ok = lambda r: bool(r["seasons"]) and 1980 <= r["year"] <= 2021 and not (r["limited"] or r["animated"] or r["childrens"] or (r["running"] and r["seasons"] < outcome.LONG))
    tr = [i for i, r in enumerate(d["R"]) if ok(r) and r["url"] not in held]; yt = np.array([R[i]["seasons"] >= outcome.LONG for i in tr], int)
    then = lambda g: (g.get("opening_text") or g.get("premise_text") or "").strip()
    G = [g for g in got if g.get("as_of_premiere") and then(g) and g["wikipedia_url"] in by]; I = [by[g["wikipedia_url"]] for g in G]
    rec = [R[i] for i in tr + I]; ids = [R[i]["id"] for i in tr + I]; ti = [R[i]["title"] for i in tr + I]
    A = best([r["opening_raw"] for r in rec], [r["premise"] for r in rec], ids, ti); a, b = A[:len(tr)], A[len(tr):]; c = best([g.get("opening_text") or "" for g in G], [g.get("premise_text") or "" for g in G], ids[len(tr):], ti[len(tr):]) if G else []
    n = [min(len(x.split()), len(z.split())) for x, z in zip(b, c)]; use = [j for j in range(len(G)) if n[j] >= roster.SHORT]          # same shows, same length on both sides
    if "--why" in sys.argv:
        print("not in snapshot or no story text now:", [g["id"] for g in got if g["wikipedia_url"] not in by])
        for g, x, z in zip(G, b, c): print(g["id"], "| NOW", x, "| THEN", z)
    out = dict(fetched=len(got), of=len(sample), page_existed=dict(shows=len(got), share=float(had.mean()) if len(had) else None, auc=auc(y_all, had)), usable=len(use), trained_on=len(tr)); print(json.dumps(pool.tidy(out)))
    if len(use) >= 20:
        cut = lambda t: [" ".join(t[j].split()[:n[j]]) for j in use]; B, Cc = cut(b), cut(c); J = [I[j] for j in use]; y = np.array([G[j]["seasons"] >= outcome.LONG for j in use], int)
        ten = lambda i: (R[i]["owner"], R[i]["year"] // 5); per = lambda i: R[i]["year"] // 5; kin = lambda i: (tests.main_kind(R[i]), R[i]["year"] // 10)
        def rate(i):          # from the training shows only
            e = yt.mean()
            for k in (per, ten, kin): m = np.array([k(q) == k(i) for q in tr]); e = (yt[m].sum() + outcome.PULL * e) / (m.sum() + outcome.PULL)
            return e
        ft, fs = (np.log(np.clip([rate(i) for i in X], .02, .98) / (1 - np.clip([rate(i) for i in X], .02, .98))) for X in (tr, J)); S = {"facts": np.array(fs)}; words = {}
        for m in ("bge-small", "minilm"):
            keep = [q for q, t in enumerate(a) if len(t.split()) >= roster.SHORT]; pca = PCA(50, random_state=0).fit(pool.embed(m, [a[q] for q in keep])); X = pca.transform(pool.embed(m, [a[q] for q in keep])); sd = X.std(0)
            clf = LogisticRegression(C=.3, max_iter=2000).fit(X / sd, yt[keep]); mix = LogisticRegression(C=.3, max_iter=2000).fit(np.c_[X / sd, ft[keep]], yt[keep])
            for name, T in (("today", B), ("before the premiere", Cc)): Z = pca.transform(pool.embed(m, T)) / sd; S[f"{m}, {name}"] = clf.decision_function(Z); S[f"{m} with facts, {name}"] = mix.decision_function(np.c_[Z, fs])
        rng = np.random.default_rng(0); boots = [q for q in (rng.integers(0, len(y), len(y)) for _ in range(1000)) if 0 < y[q].sum() < len(q)]
        seg = {"all": np.ones(len(y), bool), "UK": np.array([R[i]["owner"] in UK for i in J]), "streamers": np.array([R[i]["owner"] in STREAM for i in J])}; seg["US networks and cable"] = ~seg["UK"] & ~seg["streamers"]
        seg["page strictly before the premiere"] = np.array([(G[j].get("revision") or {}).get("when") == "before" for j in use])
        mate = {}                                       # the sample lists matched pairs one after the other: same network, near years, one of each outcome
        for q in range(0, len(sample) - 1, 2): mate[sample[q]["wikipedia_url"]] = sample[q + 1]["wikipedia_url"]; mate[sample[q + 1]["wikipedia_url"]] = sample[q]["wikipedia_url"]
        U = [G[j]["wikipedia_url"] for j in use]; seg["both halves of the matched pair"] = np.array([mate.get(u) in set(U) for u in U])
        out["scores"] = {g: dict(shows=int(m.sum()), ran_long=int(y[m].sum()), **{k: dict(auc=auc(y[m], s[m]), low_high=[float(v) for v in np.quantile([roc_auc_score(y[q], s[q]) for q in boots], [.05, .95])] if g == "all" else None) for k, s in S.items()}) for g, m in seg.items() if m.sum() >= 20}
        from sklearn.model_selection import StratifiedKFold; within = {}          # trained on these texts alone, so no change of style between training and test; few shows
        for m in ("bge-small", "minilm"):
            for name, T in (("today", B), ("before the premiere", Cc)):
                E = pool.embed(m, T); sc = []
                for r_ in range(20):
                    o = np.zeros(len(y))
                    for tr_, te in StratifiedKFold(5, shuffle=True, random_state=r_).split(E, y): p_ = PCA(10, random_state=0).fit(E[tr_]); Z = p_.transform(E); o[te] = LogisticRegression(C=.3, max_iter=1000).fit(Z[tr_] / Z[tr_].std(0), y[tr_]).decision_function(Z[te] / Z[tr_].std(0))
                    sc.append(roc_auc_score(y, o))
                within[f"{m}, {name}"] = float(np.mean(sc))
        out["trained_within_these_shows"] = within; print("within", pool.tidy(within))
        out["overlap_of_the_two_texts"] = float(np.mean([len(set(x.lower().split()) & set(z.lower().split())) / len(set(x.lower().split()) | set(z.lower().split())) for x, z in zip(B, Cc)])); print("same words in both texts", round(out["overlap_of_the_two_texts"], 2))
        k = [c for c, r in enumerate(d["R"]) if ok(r) and r["url"] not in held]; from sklearn.model_selection import cross_val_predict
        X = pca.transform(pool.embed("minilm", [a[q] for q in keep])); out["the predictor on its own training shows, held out"] = float(roc_auc_score(yt[keep], cross_val_predict(LogisticRegression(C=.3, max_iter=2000), X / X.std(0), yt[keep], cv=10, method="decision_function"))); print("held out, today's texts, training shows", round(out["the predictor on its own training shows, held out"], 3))
        out["change"] = {m: dict(today_less_before=auc(y, S[f"{m}, today"]) - auc(y, S[f"{m}, before the premiere"]), low_high=[float(v) for v in np.quantile([roc_auc_score(y[q], S[f"{m}, today"][q]) - roc_auc_score(y[q], S[f"{m}, before the premiere"][q]) for q in boots], [.05, .95])]) for m in ("bge-small", "minilm")}
        for g, v in out["scores"].items(): print("==", g, v["shows"], v["ran_long"]); [print(f"   {k:44s}", pool.tidy(x)) for k, x in v.items() if isinstance(x, dict)]
        print(pool.tidy(out["change"]))
    pool.save("premiere.json", dict(evidence=dict(tag="calculated", method=__doc__.strip().replace("\n", " ")), **out))


if __name__ == "__main__": main()
