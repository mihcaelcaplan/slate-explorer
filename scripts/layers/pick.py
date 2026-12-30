"""Which shows get layer texts, best known first.  python scripts/layers/pick.py OUT_DIR HOW_MANY PER_BATCH [pool folders, comma between]
Nobody records how well known a show is, so it is guessed from what the files hold: seasons run, being named by Wikipedia as another show's
parent, being named by critics as one, a long page, being on the Apple or HBO roster, and a judged list of titles (well-known.txt). No network or decade may take more than its share.
Shows that already have texts are left out, so running it again carries on. Writes batch files for the writers, mixed so that shows by one
maker or of one network do not sit together."""
import collections, glob, json, math, os, random, re, sys
import source
R = source.records(); T = {u: source.shown(d) for u, d in R.items()}; out, many, per = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
load = lambda f: json.load(open(os.path.join(source.ROOT, f)))
done = {u for f in glob.glob(os.path.join(source.ROOT, "data/layers/*.json")) for d in [json.load(open(f))] if "shows" in d and "evidence" in d for u in d["shows"]}
detailed = {os.path.basename(f)[:-5] for f in glob.glob(os.path.join(source.ROOT, "data/shows/*.json"))}
parent = collections.Counter(e["parent"] for e in load("data/twists/graph.json")["edges"] if e.get("parent") and (e["how"] == "stated" or (e["how"] == "read" and (e.get("confidence") or 0) >= 1)))
named = collections.Counter(q["title"] for p in load("data/reviews/parents.json")["pairs"] for q in p["parents"])
twice = collections.Counter(d.get("title") for d in R.values()); roster = lambda d: d["_net"] in ("apple", "hbo")
asked = {t.strip() for l in open(os.path.join(source.HERE, 'well-known.txt')) if l[0] != '#' for t in l.split(';')}; bare = lambda t: re.sub(r'\s*\(.*?\)$', '', t)
decade = lambda d: str(d.get("first_release") or "?")[:3]


def known(u):
    d = R[u]; s = d["seasons"] if isinstance(d.get("seasons"), int) else 1
    return min(12, s) + 3 * min(5, parent[u]) + (3 * min(4, named[d["title"]]) if twice[d["title"]] == 1 else 0) + 2 * math.log2(1 + len((d.get("premise_text") or "").split()) / 60) + (4 if roster(d) else 0) + (30 if bare(d['title']) in asked else 0)


only = set(sys.argv[4].split(",")) if len(sys.argv) > 4 else None
usable = [u for u, d in R.items() if u not in done and (not only or d["_net"] in only) and d.get("title") and len(T[u].split()) >= 30 and not re.search(r"\bfilm\b|\bshort\b|miniature|game show|talk show|reality", f"{d['title']} {d.get('format')}", re.I) and not (roster(d) and d.get("id") in detailed)]
usable.sort(key=lambda u: (-known(u), u)); per_net, per_dec, take = collections.Counter(), collections.Counter(), []
for u in usable:
    n, d = R[u]["_net"], decade(R[u])
    if per_net[n] >= many * .16 or per_dec[d] >= many * .32: continue
    per_net[n] += 1; per_dec[d] += 1; take.append(u)
    if len(take) == many: break
rows = [dict(n=i, u=u, genres=R[u].get("genres") or [], year=str(R[u].get("first_release") or "")[:4], text=T[u]) for i, u in enumerate(take)]
json.dump(rows, open(os.path.join(out, "rows.json"), "w")); step = 6 * per
for a in range(0, len(rows), step):     # six writers share each stretch of the ranking
    part = rows[a:a + step]; random.Random(a).shuffle(part)
    for k in range(math.ceil(len(part) / per)): json.dump([{x: r[x] for x in ("n", "year", "genres", "text")} for r in part[k * per:(k + 1) * per]], open(os.path.join(out, f"in{a // per + k:02d}.json"), "w"), indent=1, ensure_ascii=False)
print(len(usable), "usable,", len(take), "taken;", dict(per_net), dict(per_dec))
found = {bare(R[u]["title"]) for u in list(usable) + list(done)}; print("asked for, not usable:", sorted(asked - found))
for a in range(0, len(take), max(1, len(take) // 5)): print(a, "; ".join(R[u]["title"] for u in take[a:a + 45]))
