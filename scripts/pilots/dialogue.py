"""Path and arc on dialogue alone, the same way for scripts and subtitles -> data/pilots/dialogue.json

  scripts/embed/.venv/bin/python scripts/pilots/dialogue.py

Units are windows of about 250 words of dialogue, whole sentences, as in Toubia et al. Definitions are in measure.py.
Part 1 compares the two sources on episodes that have both. Part 2 asks, as a first look only, whether the numbers differ
between studios or between cancelled and other shows once length and pace of talk are taken out.
"""
import concurrent.futures as cf, hashlib, json, os
import numpy as np
from scipy.stats import spearmanr
import measure as M
from measure import CACHE, OUT, PYPI, embed
KEYS = ["speed", "circuitousness", "volume", "z", "smooth_labmt", "smooth_vader", "mood_labmt", "mood_vader"]
_m = {}


def text(kind, id):
    if kind == "subtitles": return json.load(open(os.path.join(CACHE, "subtitles", id + ".json")))["lines"]
    return [b["text"] for s in json.load(open(os.path.join(CACHE, "parsed", id + ".json")))["scenes"] for b in s["blocks"] if b["kind"] == "dialogue"]


def work(job):
    kind, id = job; W = M.windows(text(kind, id)); rng = np.random.default_rng(int(hashlib.sha256(f"{kind}{id}".encode()).hexdigest()[:8], 16)); r = dict(id=id, text_from=kind, windows=len(W), paths={}, arc={})
    if len(W) < 6: return r
    for m, spec in enumerate(embed.MODELS):
        p = os.path.join(CACHE, "vectors", "d" + hashlib.sha256(json.dumps([W, spec["revision"]]).encode()).hexdigest()[:16] + ".npy")
        if not os.path.exists(p):
            if m not in _m: _m[m] = embed.Embedder(spec)
            os.makedirs(os.path.dirname(p), exist_ok=True); np.save(p, np.stack([M.scene_vector(_m[m], t) for t in W]))
        r["paths"][spec["id"]] = M.path_stats(np.load(p), rng)[0]
    for k in PYPI:
        s = [M.score(t, M.lexicon(k)) for t in W]; r["arc"][k] = dict(M.arc_stats(s, rng), mean=round(sum(a for a, _ in s) / max(1, sum(b for _, b in s)), 4))
    return r


def flat(r, m): p = r["paths"][embed.MODELS[m]["id"]]; return dict(speed=p["speed"], circuitousness=p["circuitousness"], volume=p["volume"], z=p["z"], smooth_labmt=r["arc"]["labmt"]["smooth_share"], smooth_vader=r["arc"]["vader"]["smooth_share"], mood_labmt=r["arc"]["labmt"]["mean"], mood_vader=r["arc"]["vader"]["mean"])


def gap(y, g, X, rng, n=5000):
    """Difference between two groups in spread units, after a straight-line fit on X; p from dealing the groups at random."""
    X = np.c_[np.ones(len(y)), X]; e = y - X @ np.linalg.lstsq(X, y, rcond=None)[0]; e = e / e.std(); f = lambda g: e[g].mean() - e[~g].mean(); t = f(g)
    return round(float(t), 3), round(float((1 + sum(abs(f(rng.permutation(g))) >= abs(t) for _ in range(n))) / (n + 1)), 4)


def main():
    subs = {x["id"]: x for f in ("subtitles_api.json", "subtitles.json") if os.path.exists(os.path.join(OUT, f)) for x in json.load(open(os.path.join(OUT, f)))["episodes"] if x["usable"]}; scripts = {x["id"]: x for x in json.load(open(os.path.join(OUT, "parse.json")))["scripts"]}
    with cf.ProcessPoolExecutor(os.cpu_count() or 1) as ex: R = {(r["text_from"], r["id"]): r for r in ex.map(work, [("script", i) for i in scripts] + [("subtitles", i) for i in subs], chunksize=2)}
    both = [i for i in scripts if i in subs and R["script", i]["paths"] and R["subtitles", i]["paths"]]; cmp = {}
    for m in (0, 1):
        for k in KEYS:
            a, b = (np.array([flat(R[s, i], m)[k] for i in both]) for s in ("script", "subtitles")); rho = spearmanr(a, b) if len(both) > 3 else None
            cmp[f"{k}, {embed.MODELS[m]['id']}"] = dict(episodes=len(both), median_script=round(float(np.median(a)), 4), median_subtitles=round(float(np.median(b)), 4), rank_agreement=round(float(rho.statistic), 3) if rho else None, p=round(float(rho.pvalue), 4) if rho else None)
    curves = [round(float(np.corrcoef(R["script", i]["arc"][k]["curve"], R["subtitles", i]["arc"][k]["curve"])[0, 1]), 3) for i in both for k in PYPI]
    words = [(sum(len(t.split()) for t in text("script", i)), sum(len(t.split()) for t in text("subtitles", i))) for i in both]
    P = [i for i, x in subs.items() if x["pilot"] and R["subtitles", i]["paths"]]; sig = {}
    for k in PYPI: sig[f"arc, {k}"] = dict(pilots=len(P), beats_shuffled_p05=sum(R["subtitles", i]["arc"][k]["p"] <= .05 for i in P), expected_by_chance=round(.05 * len(P), 1))
    sig["arc, both word lists"] = dict(pilots=len(P), beats_shuffled_p05=sum(all(R["subtitles", i]["arc"][k]["p"] <= .05 for k in PYPI) for i in P))
    for spec in embed.MODELS: sig[f"path, {spec['id']}"] = dict(pilots=len(P), slower_than_shuffled_p05=sum(R["subtitles", i]["paths"][spec["id"]]["p_slower"] <= .05 for i in P), expected_by_chance=round(.05 * len(P), 1))
    Q = [i for i in P if not subs[i]["non_english"] and subs[i]["words_per_minute"]]; X = np.array([[np.log(R["subtitles", i]["windows"]), subs[i]["words_per_minute"], subs[i]["year"]] for i in Q], float); rng = np.random.default_rng(7); groups = {}
    for name, g in (("Apple TV against HBO", [subs[i]["studio"] == "Apple TV" for i in Q]), ("cancelled against all others", [subs[i]["status_kind"] == "cancelled" for i in Q]), ("cancelled against ended or running", [subs[i]["status_kind"] == "cancelled" for i in Q])):
        g = np.array(g); keep = np.array([subs[i]["status_kind"] != "limited" for i in Q]) if "running" in name else np.ones(len(Q), bool); rows = []
        for m in (0, 1):
            for k in KEYS:
                if m and k.startswith(("smooth", "mood")): continue
                d, p = gap(np.array([flat(R["subtitles", i], m)[k] for i in Q])[keep], g[keep], X[keep], rng); rows.append(dict(measure=k, model=embed.MODELS[m]["id"] if not k.startswith(("smooth", "mood")) else None, difference=d, p=p))
        o = sorted(rows, key=lambda r: r["p"]); q = 1
        for n in range(len(o), 0, -1): q = min(q, o[n - 1]["p"] * len(o) / n); o[n - 1]["q"] = round(q, 4)
        groups[name] = dict(first_group=int(g[keep].sum()), second_group=int((~g[keep]).sum()), tests=rows)
    keep = ("windows", "paths", "arc"); out = [dict(id=i, show=(subs.get(i) or scripts[i])["show"], pilot=(subs.get(i) or scripts[i])["pilot"], text_from=s, **{k: r[k] for k in keep}) for (s, i), r in sorted(R.items())]
    json.dump(dict(note="Dialogue only, windows of about 250 words. Differences are in standard deviations after taking out length, words per minute and year; q is corrected for the number of tests in each comparison.",
                   evidence={k: {"tag": "calculated", "method": "scripts/pilots/dialogue.py"} for k in ("script_against_subtitles", "against_shuffled", "groups", "texts")},
                   script_against_subtitles=dict(measures=cmp, arc_curve_agreement=dict(median=float(np.median(curves)) if curves else None, values=curves), words=[dict(id=i, script=a, subtitles=b) for i, (a, b) in zip(both, words)]), against_shuffled=sig, groups=groups, texts=out),
              open(os.path.join(OUT, "dialogue.json"), "w"), indent=1, ensure_ascii=False, default=lambda v: v.item())
    print("both sources:", len(both)); [print("  ", k, v) for k, v in cmp.items()]; print("   curve agreement", np.median(curves) if curves else None, "words", words); [print(k, v) for k, v in sig.items()]
    for k, v in groups.items(): print(k, v["first_group"], v["second_group"], [(t["measure"], t["difference"], t["p"], t["q"]) for t in sorted(v["tests"], key=lambda t: t["p"])[:5]])


if __name__ == "__main__": main()
