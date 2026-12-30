"""The finder and the blind reader against parents that critics named (data/reviews/parent_truth.json, data-hbo lane).
Its rules: any parent_refs entry is a hit; contrasts left out; whole and part apart; shared maker or franchise apart; hits only,
because critics name what comes to mind and another answer is not wrong. Writes data/twists/critics.json.
"""
import collections, json, os, sys
import numpy as np
import pairs, parents, pool


def main():
    side = bool(os.environ.get("TWIST_SNAPSHOT")); f = os.environ.get("TWIST_CRITICS") or os.path.join(pool.ROOT, "data/reviews/parent_truth.json")
    X = json.load(open(f)); d = pairs.setup(); R = d["R"]; at = {k: i for i, r in enumerate(R) for a in r["alias"] for k in (f"pool/{a}", f"roster/{a}")}; byid = {r["id"]: i for i, r in enumerate(R)}
    E, lost = [], 0
    for e in X["edges"]:
        if e["grade"] == "contrast" or not e["parent_refs"] or not e["child_ref"]: continue
        c = at.get(e["child_ref"]); P = [at[p] for p in e["parent_refs"] if p in at]; P = [p for p in P if c is not None and pool.earlier(R[p]["when"], R[c]["when"])]
        if c is None or not P: lost += 1; continue
        E.append(dict(c=c, P=P, grade=e["grade"], maker=bool(e["same_source_franchise_or_maker"]), about=e["about"]))
    kids = sorted({e["c"] for e in E}); side_key = os.path.join(pool.OUT, "asked", "critics-side-key.json")
    if "--ask" in sys.argv:          # the premise question, over the finder's first fifteen, for these children on this snapshot
        import pick
        rows = [(f"s{j + 1:03d}", c, pick.shortlist(d, c)) for j, c in enumerate(kids)]
        open(side_key.replace("-key.json", ".md"), "w").write(pick.PROMPT.format(n=len(rows), k=pick.LIST, shows="\n".join(f"{s}\nB: {R[c]['text']}\n" + "\n".join(f"{q + 1}. {R[p]['text']}" for q, p in enumerate(L)) + "\n" for s, c, L in rows)))
        json.dump([dict(show=s, child=R[c]["id"], list=[R[p]["id"] for p in L]) for s, c, L in rows], open(side_key, "w"), indent=0); print("asked", len(rows))
    ans = os.path.join(pool.CACHE, "answers", "critics-side.json")
    if side: d["picks"] = {}
    if side and os.path.exists(ans):
        A = {x["show"]: x for x in json.load(open(ans))}; at_ = lambda L, n: L[n - 1] if isinstance(n, int) and 1 <= n <= len(L) else None
        d["picks"] = {k["child"]: dict(best=at_(k["list"], A[k["show"]]["best"]), second=at_(k["list"], A[k["show"]]["second"]), list=k["list"]) for k in json.load(open(side_key)) if k["show"] in A}
    out = {}
    if "--stated" in sys.argv: t = parents.test({k: S for k, S in d["F"].items() if k in ("text", pairs.CHOSEN, "baseline: same genre, nearest year")}, d["lin"]); print("stated", len(d["lin"]), "pool", len(R), pool.tidy(t, 2)); out["stated by Wikipedia"] = dict(children=len(d["lin"]), tests=t)
    for name, W in (("all", E), ("whole show", [e for e in E if e["grade"] == "whole"]), ("one part", [e for e in E if e["grade"] == "part"]), ("no shared maker", [e for e in E if not e["maker"]]), ("shared maker", [e for e in E if e["maker"]]), ("about tone", [e for e in E if "tone" in e["about"]]), ("about story", [e for e in E if "story" in e["about"]])):
        truth = collections.defaultdict(set); [truth[e["c"]].update(e["P"]) for e in W]
        if not truth: continue
        t = parents.test({k: S for k, S in d["F"].items() if k in ("text", pairs.CHOSEN, "names left in (cheating)", "baseline: same genre, nearest year")}, truth)
        rd = [(c, d["picks"][R[c]["id"]]) for c in truth if R[c]["id"] in d["picks"]]; hit = lambda x, c, k: byid.get(x[k]) in truth[c]
        t["blind reader"] = dict(shows=len(rd), top1=float(np.mean([hit(x, c, "best") for c, x in rd])), first_two=float(np.mean([hit(x, c, "best") or hit(x, c, "second") for c, x in rd])), parent_on_the_list=float(np.mean([bool({byid.get(i) for i in x["list"]} & truth[c]) for c, x in rd]))) if rd else dict(shows=0)
        out[name] = dict(pairs=len(W), children=len(truth), tests=t)
    pool.save("critics-complete-pools.json" if side else "critics.json", dict(evidence=dict(tag="calculated", method="Hits only; a child counts once, any critic-named parent is right."), pairs_not_in_snapshot=lost, tests=out))
    for n, o in out.items():
        print("==", n, o.get("pairs", ""), "pairs", o["children"], "children")
        for k, v in o["tests"].items(): print(f"   {k:38s}", {a: round(b, 2) for a, b in v.items() if a not in ("mean_reciprocal_rank",)})
    print("lost", lost)


if __name__ == "__main__": main()
