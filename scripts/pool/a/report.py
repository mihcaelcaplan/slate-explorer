"""Counts for the report: python3 scripts/pool/a/report.py"""
import collections, glob, json, os, re
from build import CATS, OUT
import parse as P
C = collections.Counter
R = [json.load(open(f)) for n in CATS for f in glob.glob(os.path.join(OUT, n, "*.json"))]
dec = lambda r: "before 1980" if r["first_release"] < "1980" else r["first_release"][:3] + "0s"
cols = sorted({dec(r) for r in R}, key=lambda x: (x != "before 1980", x)); T = C((r["network"], dec(r)) for r in R)
print("network".ljust(10), *[c.rjust(11) for c in cols], "total".rjust(7), "3+ seasons".rjust(11))
for n in CATS: print(n.ljust(10), *[str(T[n, c]).rjust(11) for c in cols], str(sum(r["network"] == n for r in R)).rjust(7), str(sum(r["network"] == n and (r["seasons"] or 0) >= 3 for r in R)).rjust(11))
print("all".ljust(10), *[str(sum(dec(r) == c for r in R)).rjust(11) for c in cols], str(len(R)).rjust(7), str(sum((r["seasons"] or 0) >= 3 for r in R)).rjust(11))
pc = lambda f, rs=R: f"{sum(map(bool, map(f, rs)))} ({100 * sum(map(bool, map(f, rs))) / max(1, len(rs)):.0f}%)"
print("\npremise", pc(lambda r: r["premise_text"]), "| from a section", pc(lambda r: (r["premise_from"] or "").startswith("section")), "| opening", pc(lambda r: r["opening_text"]), "| opening says what it is about", pc(lambda r: r["opening_about"]), "| opening still leaks", pc(lambda r: r["opening_leaks"]))
for lab, test in (("1 season", lambda s: s == 1), ("2", lambda s: s == 2), ("3 or more", lambda s: s and s >= 3)):
    x = [r for r in R if test(r["seasons"])]; w = sorted(r["premise_words"] for r in x if r["premise_text"]); o = sorted(r["opening_words"] for r in x if r["opening_about"])
    print(f"  {lab}: {len(x)} shows, median premise {w[len(w)//2]} words, median opening {o[len(o)//2]} words, no premise {pc(lambda r: not r['premise_text'], x)}")
kin = ("part_of_franchise", "same_universe_as"); L = [(r, x) for r in R for x in r["lineage"]]
par = lambda x: x["kind"] not in kin
print("\nlineage: shows with any", pc(lambda r: r["lineage"]), "| with a stated source (not kin)", pc(lambda r: any(par(x) for x in r["lineage"])), "| links", len(L))
print("  by kind", dict(C(x["kind"] for _, x in L).most_common()))
S = {(r["network"] + r["id"], x["wikipedia_url"]) for r, x in L if x["target_is_show"] and par(x)}
print("  show-to-show source links (pairs):", len(S), "| target in pool A, B or roster:", len({(r["network"] + r["id"], x["wikipedia_url"]) for r, x in L if x["target_is_show"] and par(x) and x["pool_id"]}), "| shows with one:", len({a for a, _ in S}))
print("  where the targets are:", dict(C((x["pool_id"] or "nowhere yet").split("/")[0] if (x["pool_id"] or "").split("/")[0] in ("roster", "_targets") or not x["pool_id"] else "pool A" if x["pool_id"].split("/")[0] in CATS else "pool B" for _, x in L if x["target_is_show"] and par(x))))
print("  parent named in opening:", pc(lambda r: "opening_text" in r["parent_named_in"]), "| no footnote on", sum(not x["sourced"] for _, x in L), "of", len(L))
print("  category says derived, no lineage found:", len([r for r in R if r["lineage_categories"] and not r["lineage"]]))
print("  not found categories:", C(c for r in R if not r["lineage"] for c in r["lineage_categories"]).most_common(12))
print("\nchildren's", pc(lambda r: r["childrens"]), "| animated", pc(lambda r: r["animated"]), "| non-English", pc(lambda r: r["non_english"]), "| ended before 1980", pc(lambda r: r.get("ended_before_1980")), "| first network elsewhere", pc(lambda r: r.get("first_network_elsewhere")), "| overlap with pool B's channels", pc(lambda r: r.get("pool_overlap")), "| no season count", pc(lambda r: r["seasons"] is None))
E = json.load(open(os.path.join(P.HERE, "excluded.json"))); print("\nexcluded", len(E), dict(C(e["why"].split(":")[0] for e in E).most_common()))
