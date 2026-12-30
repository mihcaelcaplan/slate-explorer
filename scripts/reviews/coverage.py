"""Who gets reviewed, and what could be read: counts by studio side, outcome and year -> data/reviews/coverage.json"""
import collections, glob, json, os, re, statistics as st
import find as F
OUT = os.path.join(F.ROOT, "data/reviews"); P = [x for x in json.load(open(os.path.join(OUT, "pulled.json"))) if os.path.exists(os.path.join(F.ROOT, "data/shows", x["show"] + ".json"))]; rows = []
for f in sorted(glob.glob(os.path.join(OUT, "shows/*.json"))):
    d = json.load(open(f))
    if not d["in_the_24"]: continue
    s = json.load(open(os.path.join(F.ROOT, f"data/shows/{d['show']}.json"))); p = [x for x in P if x["show"] == d["show"]]
    cited = json.load(open(os.path.join(F.CACHE, "found.json")))[d["show"]]["reviews"]
    rows.append(dict(show=d["show"], side="Apple TV" if s["platform"].startswith("Apple") else "HBO", status_kind=s["status_kind"], year=d["premiere"][:4], cited_on_wikipedia=len(cited), tried=len(p), counted=len(d["reviews"]), from_panel=sum(r["panel"] for r in d["reviews"]), words=sum(r["words"] for r in d["reviews"]), mention_renewal=sum(r["mentions_renewal"] for r in d["reviews"])))
def group(k):
    g = collections.defaultdict(list); [g[r[k]].append(r) for r in rows]
    return {a: dict(shows=len(v), **{c + "_median": st.median(x[c] for x in v) for c in ("cited_on_wikipedia", "counted", "from_panel")}) for a, v in sorted(g.items())}
why = collections.Counter(x["why"] for x in P if not x["counts"]); outlets = collections.Counter(x["outlet"] for x in P if x["counts"])
res = dict(evidence=dict(tag="calculated", method="Counted from pulled.json and the per-show files."), shows=rows, by_side=group("side"), by_outcome=group("status_kind"), by_year=group("year"), left_out=dict(why.most_common()), outlets=dict(outlets.most_common()),
           left_out_by_outlet=dict(collections.Counter(f"{x['outlet']}: {x['why']}" for x in P if not x["counts"]).most_common()))
json.dump(res, open(os.path.join(OUT, "coverage.json"), "w"), indent=1, ensure_ascii=False)
for k in ("by_side", "by_outcome", "by_year"): print(k, res[k])
print([(r["show"], r["counted"], r["from_panel"], r["mention_renewal"]) for r in rows]); print(outlets.most_common(12), sum(outlets.values()))
