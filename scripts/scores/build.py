"""Two scores for each show on the map, never blended: critics and audience. -> data/scores/scores.json, and .cache/imdb.json for the private copy only.
  critics    Rotten Tomatoes (share of good reviews) and Metacritic (average mark), as the show's Wikipedia page states them; seasons averaged first
  audience   TVmaze's rating times ten; the private copy (private.py) averages it with IMDb's
IMDb ratings may be used personally and not republished, so they stay out of git."""
import collections, glob, gzip, json, os, re, sqlite3, sys
from parse import critics
from pages import ROOT, norm, title
HERE = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(HERE, ".cache"); VOTES = 25
mean = lambda v: sum(v) / len(v)

shows = json.load(open(os.path.join(ROOT, "public/data/pool-shows.json")))["shows"]
db = sqlite3.connect(f"file:{ROOT}/scripts/pool/b/.cache/index.db?mode=ro", uri=True)
def page(t):
    for _ in range(3):
        r = db.execute("select body from page where title=?", (t[:1].upper() + t[1:],)).fetchone(); p = r and json.loads(r[0])
        if not p or not p["redirect"]: return p
        t = p["redirect"].split("#")[0]

rates = {a: (float(r), int(n)) for a, r, n in (l.rstrip().split("\t") for l in gzip.open(f"{C}/title.ratings.tsv.gz", "rt") if l.startswith("tt"))}; imdb, named = {}, collections.defaultdict(set)
for l in gzip.open(f"{C}/title.basics.tsv.gz", "rt"):
    a = l.rstrip("\n").split("\t")
    if a[1] in ("tvSeries", "tvMiniSeries", "tvMovie", "tvSpecial") and a[0] in rates:
        imdb[a[0]] = int(a[5]) if a[5].isdigit() else None
        for n in {norm(a[2]), norm(a[3])}: named[n].add(a[0])
maze, by_imdb = collections.defaultdict(list), {}
for x in json.load(open(f"{C}/tvmaze.json")):
    if x["imdb"]: by_imdb[x["imdb"]] = x
    if x["premiered"]: maze[norm(x["name"])].append(x)
near = lambda a, b, d=1: a is not None and b is not None and abs(a - b) <= d

def find_imdb(text, name, year):
    for m in re.finditer(r"\{\{\s*IMDb title\s*\|\s*(?:id\s*=\s*)?(?:tt)?(\d{5,9})", text, re.I):
        t = "tt" + m[1].zfill(7)
        if near(imdb.get(t), year, 2): return t, "page"
    c = sorted((t for t in named[norm(name)] if near(imdb[t], year)), key=lambda t: -rates[t][1])
    if c and (len(c) == 1 or rates[c[0]][1] >= 5 * rates[c[1]][1]): return c[0], "title and year"
    return None, "several" if c else None

names = collections.defaultdict(set)
for n_, ts in named.items():
    for t in ts: names[t].add(n_)
out, private, also, n = {}, {}, {}, collections.Counter()
for s in shows:
    p = page(title(s["id"])); text = p["text"] if p else ""; r = {}; n["page"] += bool(p); c = critics(text)
    parts = {k: round(mean([v for v, _ in x]), 1) for k, x in c.items() if x}
    if parts: r["critics"] = dict(score=round(mean(list(parts.values())), 1), **parts, seasons={k: x for k, x in c.items() if x}, revid=p["revid"])
    t, how = find_imdb(text, s["title"], s["year"]); n[f"imdb: {how}"] += 1
    if t: also[s["id"]] = sorted(names[t])
    if t and rates[t][1] >= VOTES: private[s["id"]] = round(rates[t][0] * 10, 1)
    m = by_imdb.get(t) if t else None
    if not m: q = [x for x in maze[norm(s["title"])] if near(int(x["premiered"][:4]), s["year"])]; m = q[0] if len(q) == 1 and not (t and q[0]["imdb"] and q[0]["imdb"] != t) else None
    if m and m["rating"] is not None: r["audience"] = dict(tvmaze=round(m["rating"] * 10, 1), tvmaze_id=m["id"])
    if r: out[s["id"]] = r
    n["critics"] += "critics" in r; n["tvmaze"] += "audience" in r; n["imdb"] += s["id"] in private; n["any audience"] += "audience" in r or s["id"] in private; n["both scores"] += "critics" in r and ("audience" in r or s["id"] in private)
os.makedirs(f"{ROOT}/data/scores", exist_ok=True)
json.dump(dict(sources=dict(critics="Rotten Tomatoes and Metacritic figures as each show's Wikipedia page gives them, enwiki-20261201 (CC BY-SA 4.0); revid names the version. Pairs are [figure, number of reviews or null], one a season where the page gives them.", audience="TVmaze (tvmaze.com), CC BY-SA; its rating times ten."), evidence=dict(critics="fact", audience="fact", averages="calculated"), shows=out), open(f"{ROOT}/data/scores/scores.json", "w"), ensure_ascii=False, separators=(",", ":"))
json.dump(private, open(f"{C}/imdb.json", "w")); json.dump(also, open(f"{C}/names.json", "w")); print(len(shows), dict(n))
