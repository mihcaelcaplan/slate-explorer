"""Average viewers of a first broadcast, in millions, from Wikipedia's tables, the show's own country. -> data/scores/viewers.json
Read from the show's page, its list of episodes and its season pages. For each season the first of: the average a season-ratings table states;
the mean of the episode table's Viewers column (at least three episodes). The show's figure is the mean over its seasons with a figure.
  python3 scripts/scores/viewers.py want     fetch the extra pages (about 15 minutes the first time)
  python3 scripts/scores/viewers.py          build"""
import collections, json, os, re, sqlite3, sys
from pages import ROOT, title
P = json.load(open(os.path.join(ROOT, "public/data/pool-shows.json")))["shows"]
db = sqlite3.connect(f"file:{ROOT}/scripts/pool/b/.cache/index.db?mode=ro", uri=True, timeout=60)
def page(t):
    for _ in range(3):
        r = db.execute("select body from page where title=?", (t[:1].upper() + t[1:],)).fetchone(); p = r and json.loads(r[0])
        if not p or not p["redirect"]: return p
        t = p["redirect"].split("#")[0]
def clean(t): t = re.sub(r"<!--.*?-->", "", t, flags=re.S); return re.sub(r"<ref[^>]*/>|<ref.*?</ref>", "", t, flags=re.S | re.I)
base = lambda t: re.sub(r" \([^)]*\)$", "", t).lower()
def core(x): x = re.sub(r"^list of |\s+episodes$", "", x.lower()); x = re.sub(r"\s*\(?(?:season|series) \d+\)?$", "", x); return re.sub(r"^the |[^a-z0-9]", "", re.sub(r"\s*\([^)]*\)", "", x))
def once(ps): return list({q["title"]: q for q in ps if q}.values())  # several names may lead to one page
def lists(p):
    t = p["text"]; own = base(p["title"]); f = lambda L: {x for x in (html(m) for m in L) if core(x) == core(own) and (not (y := re.search(r"\((\d{4})", x)) or y[1] in p["title"])}  # this show's own, not another whose name contains it
    return sorted(f(re.findall(r"(List of [^|\]\n{}#]{2,80} episodes)", t))), sorted(f(re.findall(r"(?:\|\s*link\d+\s*=\s*|\{\{\s*Main\s*\|\s*|\[\[)([^|\]\n{}#]*(?:season|series) \d+\)?)", t)), key=lambda x: int(re.findall(r"\d+", x)[-1]))
html = lambda s: s.replace("&nbsp;", " ").strip()
STREAM = {"netflix", "amazon", "hulu", "apple", "disney-plus", "peacock", "paramount-plus", "hbo-max", "max"}
NUM = r"(\d{1,3}(?:\.\d+)?)"
def ratings(t):
    """{{Television season ratings|viewers1=7.6|...}}: the stated average of each season, in millions."""
    m = re.search(r"\{\{\s*Television season ratings", t, re.I)
    return [float(v) for _, v in re.findall(r"\|\s*viewers(\d+)\s*=\s*" + NUM + r"\s*(?=[\n|}<{])", t[m.start():m.start() + 12000])] if m else []
def episodes(t):
    v = [float(x) for x in re.findall(r"\|\s*Viewers\s*=\s*(?:\{\{\s*(?:nowrap|n/a)\s*\|)?\s*" + NUM + r"(?!\d*,\d|\d*\s*(?:%|k\b|thousand))", t)]
    return v
if __name__ == "__main__":
    pages = {s["id"]: page(title(s["id"])) for s in P}
    if sys.argv[1:] == ["want"]:
        from lookup import pages as fetch
        want = sorted({x for p in pages.values() if p for l in lists(p) for x in l}); print(len(want), flush=True)
        for i in range(0, len(want), 200): print(i, sum(v is not None for v in fetch(want[i:i + 200]).values()), flush=True)
        sys.exit()
    out, how = {}, collections.Counter()
    for s in P:
        p = pages[s["id"]]
        if not p or s["network"] in STREAM: continue  # streamers publish no broadcast figures; their tables hold other counts
        t = clean(p["text"]); r = ratings(t); src = [p]
        L, S = lists(p); lp = [q for q in once(map(page, L[:3])) if q["title"] != p["title"]]
        for q in lp:
            if not r: r = ratings(clean(q["text"])); src = [q]
        if r: v, k = r, "season averages"
        else:
            e = episodes(t); src = [p]; k = "episode table"
            sp = [q for q in once(map(page, S)) if q["title"] not in {p["title"], *(x["title"] for x in lp)}]; each = [(q, episodes(clean(q["text"]))) for q in sp]; each = [(q, x) for q, x in each if len(x) >= 3]
            le = [(q, episodes(clean(q["text"]))) for q in lp]; best = max([(len(e), [(p, e)])] + [(len(x), [(q, x)]) for q, x in le] + [(sum(len(x) for _, x in each), each)], key=lambda z: z[0])
            if best[0] < 3: how["none"] += 1; continue
            src = [q for q, _ in best[1]]; v = [sum(x) / len(x) for _, x in best[1]]
        m = sum(v) / len(v)
        if not 0 < m <= 130: how["odd"] += 1; print("odd", s["title"], v[:5]); continue
        out[s["id"]] = dict(millions=round(m, 3), n=len(v) if r else best[0], how=k, revids=[q["revid"] for q in src][:30]); how[k] += 1
    json.dump(dict(source="Wikipedia's season-ratings and episode tables, enwiki-20261201 (CC BY-SA 4.0); revids name the versions.", evidence=dict(tag="calculated", method="mean over seasons with a stated average, else over episodes with a figure; millions of viewers of the first broadcast, home country"), shows=out), open(f"{ROOT}/data/scores/viewers.json", "w"), separators=(",", ":"))
    n = {s["id"]: s for s in P}; print(len(out), dict(how), collections.Counter(n[u]["network"] for u in out).most_common(14)); o = sorted(out.items(), key=lambda t: -t[1]["millions"])
    for u, x in o[:12] + o[len(o) // 2:len(o) // 2 + 6] + o[-6:]: print(n[u]["title"], n[u]["network"], n[u]["year"], {k: x[k] for k in ("millions", "n", "how")})
