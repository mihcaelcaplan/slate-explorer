"""npm run tone                              reads every show -> data/tone/shows.json and scripts/tone/scale.json
npm run -s tone -- pitches.json [--out f]    reads new texts: [{ "id", "text", "title"? }]. data/tone/README.md explains the answer.
"""
import argparse, collections, glob, json, math, os, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np
import reader as T, views

OUT, SCALE = views.OUT, os.path.join(T.HERE, "scale.json"); FE = T.FEELINGS
POOLS = os.environ.get("POOL_DIRS", os.path.join(T.ROOT, "data", "pool")).split(os.pathsep)      # the pool lanes' folders, before they are merged
SURE = 0.8                       # say high or low only if the full reading would be on that side four times in five


def tests(): return json.load(open(os.path.join(OUT, "tests.json")))


def openings(rows, low=None):
    """The first 35 words of story, names and production facts out: the same treatment for shows and pitches."""
    m = T.roster.masked([r["text"] for r in rows], [r["id"] for r in rows], low, titles=[r.get("title") for r in rows]); return [T.roster.opening(t) for t in m]


def raw(texts):
    """texts x feelings for each model: closeness to seven wordings, against the text's own mean over ten feelings"""
    return {m: (lambda s: s - s.mean(1, keepdims=True))(T.closeness(T.vectors.embed(m, texts, T.MODEL_DIR, 4), m)[0].mean(2)) for m in T.MODELS}


def scale(s, k):
    """Both models on the roster's scale, then their mean on that scale too. Mean 0, spread 1 over the roster shows."""
    each = np.array([(s[m] - k["mean"][m]) / k["sd"][m] for m in T.MODELS]); return each, each.mean(0) / np.array(k["mix"])


def reading(each, z, i, f, e, r, ref):
    likely, spread = r * z[i, f], math.sqrt(1 - r * r); side = .5 * (1 + math.erf(abs(likely) / spread / math.sqrt(2)))
    one_side = bool(np.sign(each[0, i, f]) == np.sign(each[1, i, f]))
    return dict(z=round(float(z[i, f]), 2), above=round(float((ref[:, f] < z[i, f]).mean()), 2), likely=round(float(likely), 2), likely_low=round(float(likely - 1.28 * spread), 2), likely_high=round(float(likely + 1.28 * spread), 2),
                sure=round(side, 2), models_agree=one_side, says=("high" if likely > 0 else "low") if side >= SURE and one_side else "cannot say")


def everyone():
    rows = [dict(id=r["id"], title=r["title"], text=r["raw"], where="roster", record=r["record"]) for r in T.roster.read() if r["raw"]]; have = {r["id"] for r in rows}
    for f in sorted(f for p in POOLS for f in glob.glob(os.path.join(p, "**/*.json"), recursive=True)):
        d = json.load(open(f))
        for p in d if isinstance(d, list) else d.get("shows", [d]) if isinstance(d, dict) else []:
            # the pool names its records network/id, because two networks can have a show of the same name
            i = f"{os.path.basename(os.path.dirname(f))}/{p['id']}" if isinstance(p, dict) and p.get("id") else None
            # The premise first, as on the roster: a page's opening is often only "a British sitcom created by ...", which leaves no story.
            if i and i not in have:
                x = next((x for x in (p.get("premise_text"), p.get("opening_text")) if x and len(T.roster.opening(T.roster.story(x, p.get("title"))).split()) >= T.roster.SHORT), None)
                if x: have.add(i); rows.append(dict(id=i, title=p.get("title"), text=x, where="pool", record=p))
    return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("file", nargs="?"); ap.add_argument("--out"); a = ap.parse_args(); t = tests(); short = t["read_from_short_text"]["opening"]; rel = t["short"]["both_models"]["opening"]
    if a.file:
        d = json.load(open(a.file)); rows = d if isinstance(d, list) else d.get("pitches") or sys.exit("Expected a list of { id, text }.")
        if not all(isinstance(r.get("id"), str) and isinstance(r.get("text"), str) for r in rows): sys.exit("Expected a list of { id, text }, both strings.")
        k = json.load(open(SCALE)); low = collections.Counter({w: 3 for w in k["words"]}); op = openings(rows, low); each, z = scale(raw([x or "something" for x in op]), k); ref = np.array(k["reference"])
        res = dict(coordinates=short, not_read=[e for e in FE if e not in short], trust={e: rel[e] for e in short}, read=[dict(id=r["id"], read_text=op[i], **({"tone": {e: reading(each, z, i, FE.index(e), e, rel[e], ref) for e in short}} if len(op[i].split()) >= T.roster.SHORT else {"tone": None, "note": "fewer than 12 words of story left"})) for i, r in enumerate(rows)])
        s = json.dumps(res, indent=1, ensure_ascii=False)
        if a.out: open(a.out, "w").write(s + "\n"); print(f"{len(rows)} texts read -> {a.out}. Coordinates: {', '.join(short)}.")
        else: print(s)
        return
    rows = everyone(); op = openings(rows); keep = [i for i, x in enumerate(op) if len(x.split()) >= T.roster.SHORT]; left = [rows[i]["id"] for i in range(len(rows)) if i not in set(keep)]; rows, op = [rows[i] for i in keep], [op[i] for i in keep]
    s = raw(op); ros = np.array([r["where"] == "roster" for r in rows]); k = dict(mean={m: s[m][ros].mean(0).tolist() for m in s}, sd={m: s[m][ros].std(0).tolist() for m in s}); k["mix"] = np.array([(s[m][ros] - k["mean"][m]) / k["sd"][m] for m in T.MODELS]).mean(0).std(0).tolist()
    each, z = scale(s, k); ref = z[ros]; k["reference"] = np.round(ref, 3).tolist(); k["words"] = sorted(w for w, c in T.mask.lower_counts([r["text"] for r in rows]).items() if c > 2); json.dump(k, open(SCALE, "w"), separators=(",", ":"))
    shows = {r["id"]: dict(title=r["title"], where=r["where"], from_opening={e: reading(each, z, i, FE.index(e), e, rel[e], ref) for e in short}) for i, r in enumerate(rows)}
    # the 22 with premiere reviews and episode summaries: read from everything, on the scale of those 22
    R, rs, _ = views.reviews(); texts, ps = views.plots(); P = views.closeness_of(texts, ps); ids = t["shows"]; full = 0
    for m in T.MODELS:
        for sim, who in ((R[m][0], rs), (P[m][0], ps)): x = T.gather(sim, who, ids).mean(2); x = x - x.mean(1, keepdims=True); full = full + (x - x.mean(0)) / x.std(0)
    full = full / full.std(0)
    for i, s_ in enumerate(ids): shows.setdefault(s_, dict(title=s_, where="roster", from_opening=None))["from_full_text"] = {e: round(float(full[i, FE.index(e)]), 2) for e in t["read_from_full_text"]}
    json.dump(dict(evidence=dict(tag="calculated", method="Closeness of the first 35 words of the premise (names, brands, years and production facts out) to seven plain sentences per feeling, in two language models; tests in data/tone/tests.json."),
                   coordinates=short, from_full_text_only=[e for e in t["read_from_full_text"] if e not in short], not_read=[e for e in FE if e not in t["read_from_full_text"]], trust={e: rel[e] for e in short}, too_short=sorted(left), shows=shows), open(os.path.join(OUT, "shows.json"), "w"), indent=1, ensure_ascii=False)
    c = collections.Counter((e, v["from_opening"][e]["says"]) for v in shows.values() if v["from_opening"] for e in short); print(len(rows), "shows read,", len(left), "too short;", dict(c))
    for e in short: o = np.argsort(-z[:, FE.index(e)]); print(e, "most:", [rows[i]["title"] for i in o[:8]], "least:", [rows[i]["title"] for i in o[-6:]])


if __name__ == "__main__": main()
