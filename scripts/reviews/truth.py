"""The parents critics name, as a scoring set for a parent finder -> data/reviews/parent_truth.json

Run after parents.py:  truth.py <folder that holds data/pool and data/roster>   (default: this repository)
Joins pairs.txt with meant.txt (story, tone or maker; judged), finds the parent in the pools, and sets the critics' parents
beside what Wikipedia states for the 17 linked shows (stated.txt). No review text: quotes stay in parents.json.
"""
import collections, glob, json, os, re, subprocess, sys
import find as F

ROOT = sys.argv[1] if len(sys.argv) > 1 else F.ROOT
NOT_TV = {"film": "Her;A.I.;Gravity;Interstellar;Inception;The Wolf of Wall Street;Margin Call;Blonde;In the Loop;Major League;Being John Malkovich;Office Space;The Andromeda Strain;Invasion of the Body Snatchers;The Godfather Part II;The Martian;The Big Short;The Player;Birdman;The Bourne films;The Conversation;Scarface (1932);Joker;No Way Out;The Suicide Squad;Blade Runner;The Lord of the Rings",
          "book": "George Smiley stories;Brave New World;Agatha Christie whodunits", "game": "Fallout (games)", "comics": "Batman", "not one work": "USA Network's light dramas;Star Wars series"}
MEDIUM = {t: k for k, v in NOT_TV.items() for t in v.split(";")}
US_OR_UK = "The critic does not say which version. The American one is listed first because the review is American."
PICK = {"The Office": (["pool/nbc/the-office", "pool/bbc/the-office"], US_OR_UK), "The Riches": (["pool/fx/the-riches"], None), "The Prisoner": (["pool/itv/the-prisoner"], None), "Law & Order": (["pool/nbc/law-and-order"], None), "Dark Shadows": (["pool/abc/dark-shadows"], None), "Melrose Place": (["pool/fox/melrose-place"], None),
        "Fargo": (["pool/fx/fargo"], "The critic may mean the 1996 film.")}
SURE_US = {"47", "100"}          # Michael Scott is named, so the American version
plain = lambda s: re.sub(r"\W+", " ", re.sub(r"^(the|a) ", "", re.sub(r" \((?:[^)]*)\)$", "", s).lower().replace("&", "and"))).strip()


def lines(name):
    for l in open(os.path.join(F.HERE, name)):
        if l.strip() and not l.startswith("#"): yield [x.strip() for x in l.rstrip("\n").split("|")]


def main():
    index, when = collections.defaultdict(list), {}
    for f in sorted(glob.glob(os.path.join(ROOT, "data/pool/*/*.json")) + glob.glob(os.path.join(ROOT, "data/roster/*/*.json"))):
        d = json.load(open(f))
        if os.path.basename(os.path.dirname(f)).startswith("_"): continue            # helper folders, not shows of a pool
        if isinstance(d, dict) and d.get("title") and d.get("id"):
            ref = os.path.relpath(f, os.path.join(ROOT, "data"))[:-5]; index[plain(d["title"])].append(ref); when[ref] = d.get("first_release") or ""
    pairs = json.load(open(os.path.join(F.ROOT, "data/reviews/parents.json")))["pairs"]; prem = {k: v["premiere"] for k, v in json.load(open(os.path.join(F.CACHE, "found.json"))).items()}
    core = {os.path.basename(f)[:-5] for f in glob.glob(os.path.join(F.ROOT, "data/shows/*.json"))}; title = {os.path.basename(f)[:-5]: json.load(open(f))["title"] for f in glob.glob(os.path.join(F.ROOT, "data/shows/*.json"))}
    title.update({k: v[0] for k, v in json.load(open(os.path.join(F.HERE, "extra.json")))["shows"].items()})
    def child(s): return next((r for r in index[plain(title[s])] if abs(int(when[r][:4] or 0) - int(prem[s][:4])) <= 1), None)
    def parent(t, row, s):
        if MEDIUM.get(t): return [], None
        if t in PICK:
            refs, note = PICK[t]
            if t == "The Office" and row in SURE_US: refs, note = refs[:1], None
            return [r for r in refs if r in when], note
        return [r for r in index[plain(t)] if when[r][:7] < prem[s][:7]], None
    meant = {(i, p): (s, a, g) for i, s, p, a, g in lines("meant.txt")}; rows = []
    for i, x in enumerate(pairs):
        for p in x["parents"]:
            s, about, flags = meant.pop((str(i), p["title"])); assert s == x["show"], (i, s)
            refs, note = parent(p["title"], str(i), s); against = "against" in flags
            rows.append(dict(child=s, child_ref=child(s), parent=p["title"], medium=MEDIUM.get(p["title"], "series"), parent_refs=refs, note=note, about=[a.strip() for a in about.split(",")], same_source_franchise_or_maker=p["same_source_franchise_or_maker"],
                             relation="contrast" if against else "likeness", voice="reported" if "reported" in flags else "critic", scope=x["scope"], change=x["change"], outlet=x["outlet"], critic=x["critic"], date=x["date"], url=x["url"], review=x["review"]))
    assert not meant, meant
    edges = {}
    for r in rows:
        e = edges.setdefault((r["child"], r["parent"]), dict(child=r["child"], child_ref=r["child_ref"], in_the_24=r["child"] in core, parent=r["parent"], medium=r["medium"], parent_refs=[], note=None, about=[], outlets=[], grade="contrast", same_source_franchise_or_maker=r["same_source_franchise_or_maker"]))
        e["parent_refs"] = r["parent_refs"] if not e["parent_refs"] or len(r["parent_refs"]) < len(e["parent_refs"]) else e["parent_refs"]; e["note"] = r["note"] if len(e["parent_refs"]) != 1 or e["parent"] == "Fargo" else None
        e["about"] = sorted({*e["about"], *r["about"]} - ({"unclear"} if {*e["about"], *r["about"]} - {"unclear", "maker"} else set())); e["outlets"] = sorted({*e["outlets"], r["outlet"]})
        g = "contrast" if r["relation"] == "contrast" else r["scope"]; e["grade"] = max(e["grade"], g, key=["contrast", "part", "whole"].index)
    E = sorted(edges.values(), key=lambda e: (e["child"], e["parent"])); tv = [e for e in E if e["medium"] == "series"]; hit = [e for e in tv if e["parent_refs"]]
    use = [e for e in hit if e["child_ref"] and e["grade"] != "contrast"]
    # ---- Wikipedia beside the critics, 17 shows ----
    named = collections.defaultdict(dict)
    for e in E:
        if not e["in_the_24"]: named[e["child"]][e["parent"]] = e
    page = json.load(open(os.path.join(F.CACHE, "stated_pages.json"))); W = collections.defaultdict(list)
    for s, t, m, w, h in lines("stated.txt"): W[s] += [] if t == "-" else [dict(title=t, medium=m, where=w, how=h, critics_name_it=t in named[s])]
    beside = [dict(show=s, page=page[s], wikipedia=w, critics=[dict(parent=p, about=e["about"], grade=e["grade"], outlets=len(e["outlets"]), wikipedia=next((x["where"] for x in w if x["title"] == p), None)) for p, e in named[s].items()]) for s, w in W.items()]
    flat = [c for b in beside for c in b["critics"]]; count = lambda L: dict(collections.Counter(a for c in L for a in c["about"]).most_common())
    formal = [x for b in beside for x in b["wikipedia"] if x["where"] == "formal"]; screen = [x for x in formal if x["medium"] in ("series", "film", "franchise")]; body = [x for b in beside for x in b["wikipedia"] if x["where"] == "body"]
    summary = dict(critics_parents=len(flat), also_formal_on_wikipedia=sum(c["wikipedia"] == "formal" for c in flat), also_in_the_body=sum(c["wikipedia"] == "body" for c in flat), not_on_wikipedia=sum(c["wikipedia"] is None for c in flat),
                   formal_screen_parents=len(screen), of_those_named_by_critics=sum(x["critics_name_it"] for x in screen), formal_page_sources=len(formal) - len(screen), body_mentions=len(body), of_those_named_by_critics_body=sum(x["critics_name_it"] for x in body),
                   about_when_both=count([c for c in flat if c["wikipedia"]]), about_when_only_critics=count([c for c in flat if not c["wikipedia"]]))
    counts = dict(rows=len(rows), edges=len(E), children=len({e["child"] for e in E}), series=len(tv), not_series=dict(collections.Counter(e["medium"] for e in E if e["medium"] != "series")), series_in_pools=len(hit), different_series=len({e["parent"] for e in tv}), different_series_in_pools=len({e["parent"] for e in hit}),
                  usable_for_scoring=len(use), usable_children=len({e["child"] for e in use}), usable_whole=sum(e["grade"] == "whole" for e in use), usable_new_makers=sum(not e["same_source_franchise_or_maker"] for e in use), missing_series=sorted({e["parent"] for e in tv if not e["parent_refs"]}), children_not_in_pools=sorted({e["child"] for e in E if not e["child_ref"]}))
    doc = dict(evidence=dict(rows={"tag": "said", "reason": "Published comparisons; the quote for each is in parents.json under the same review id."}, about={"tag": "judged", "reason": "Read from the sentence around the quote by a language model; no person has checked it."}, parent_refs={"tag": "calculated", "method": "Same title, on the air before the child; doubtful cases settled by hand in truth.py."}, wikipedia={"tag": "fact", "date": "2026-12-30", "reason": "Page revision beside each show; formal or body is judged."}),
               how_to_score="Take edges with parent_refs, child_ref and a grade other than contrast. Any of parent_refs is a hit. Report grade whole and part apart, and pairs with a shared maker or franchise apart. A contrast can still be a true parent (Girls against Sex and the City); it is left out because the critic says the child plays differently. Critics name what comes to mind, not every parent, so a finder's other answers are not wrong: count hits, not misses. Source works (the novel, the comic) were left out when the pairs were collected.",
               pools=json.load(open(os.path.join(ROOT, "commit.json")))["main"] if os.path.exists(os.path.join(ROOT, "commit.json")) else None, counts=counts, edges=E, rows=rows, beside_wikipedia=dict(summary=summary, shows=beside))
    json.dump(doc, open(os.path.join(F.ROOT, "data/reviews/parent_truth.json"), "w"), indent=1, ensure_ascii=False); print(json.dumps(counts, indent=0, ensure_ascii=False)); print(json.dumps(summary, indent=0))
    for e in E: print(e["child"], "<", e["parent"], e["medium"], e["grade"], e["about"], e["parent_refs"], e["note"] or "")


if __name__ == "__main__": main()
