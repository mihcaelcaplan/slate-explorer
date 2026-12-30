"""Earlier works that critics themselves name when they describe a show -> data/reviews/parents.json

pairs.txt was filled by reading every sentence that two word patterns picked out of the reviews (about 480 for the 24 shows, 199 for the 17 linked ones). This checks each quote
against the cached page, refuses long ones, and counts.
"""
import collections, json, os, re
import find as F, text

norm = lambda s: re.sub(r"\s+", " ", re.sub("[“”]", '"', re.sub("[‘’]", "'", s))).strip().lower()
R = [r for r in text.reviews() if not r["why"]]; rows, seen = [], collections.Counter()
for line in open(os.path.join(F.HERE, "pairs.txt")):
    if line.startswith("#") or not line.strip(): continue
    show, outlet, kind, scope, parents, change, quote = [x.strip() for x in line.split(" | ")]
    r = next(r for r in R if r["show"] == show and r["outlet"].startswith(outlet) or r["show"] == show and outlet in r["outlet"])
    assert norm(quote) in norm(" ".join([r["headline"] or ""] + r["paragraphs"])), f"not on the page: {show} {outlet}: {quote}"
    assert len(quote.split()) < 15 and kind in ("mix", "change", "like") and scope in ("whole", "part"), line
    ps = [p.strip() for p in parents.split(";")]; seen[r["id"]] += 1
    rows.append(dict(show=show, parents=[dict(title=p.lstrip("*"), same_source_franchise_or_maker=p.startswith("*")) for p in ps], kind=kind, scope=scope, change=None if change == "-" else change, quote=quote, critic=r["critic"], outlet=r["outlet"], date=r["date"], url=r["url"], review=r["id"], tag="said"))
rate = lambda f, S=R: dict(reviews=len({x["review"] for x in rows if f(x) and x["review"] in {r["id"] for r in S}}), of=len(S))
even = [r for r in R if r["show"] != "the-last-of-us"]
votes = collections.defaultdict(lambda: collections.defaultdict(set))
for x in rows:
    for p in x["parents"]: votes[x["show"]][p["title"]].add(x["outlet"])
twice = [dict(show=s, parent=p, outlets=sorted(o)) for s, d in votes.items() for p, o in d.items() if len(o) > 1]
form = lambda x: x["scope"] == "whole" and x["kind"] in ("mix", "change")
new = lambda x: any(not p["same_source_franchise_or_maker"] for p in x["parents"])
core = [r for r in R if os.path.exists(os.path.join(F.ROOT, "data/shows", r["show"] + ".json"))]; more = [r for r in R if r not in core]; first = {r["id"] for r in core}
group = lambda S: dict(any_comparison=rate(lambda x: True, S), about_the_whole_show=rate(lambda x: x["scope"] == "whole", S), earlier_show_plus_change=rate(form, S), earlier_show_plus_change_new_parent=rate(lambda x: form(x) and new(x), S))
res = dict(evidence=dict(tag="said", reason="Each row is a critic's published comparison with a short quote. Which sentences count, the kind, the scope and the few words for the change are judged by a language model; no person has checked them."),
           not_counted="Mentions of the source, the franchise or an actor's earlier parts that do not describe the show; denials that a show is like another; reader comments.",
           counts=dict(the_24=group(core), the_17_linked=group(more), all=group(R), without_the_last_of_us=dict(any_comparison=rate(lambda x: True, even), earlier_show_plus_change=rate(form, even)),
                       shows_with_any=len({x["show"] for x in rows}), shows_with_plus_change=len({x["show"] for x in rows if form(x)}), of_shows=len({r["show"] for r in R}), rows=len(rows), kinds=collections.Counter(x["kind"] + " " + x["scope"] for x in rows)),
           named_by_two_or_more_outlets=twice, pairs=rows)
json.dump(res, open(os.path.join(F.ROOT, "data/reviews/parents.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps(res["counts"], indent=0)); [print(t) for t in twice]
