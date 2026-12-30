"""Copy of scripts/pool/b/lookup.py with the index read by split("\\n") (splitlines() broke on unusual title characters).

Any Wikipedia articles by title, from the bulk dump, without the API.

  python3 scripts/pool/b/lookup.py "Idris Elba" "Bryan Cranston" > pages.jsonl      or titles on standard input, one per line
  from lookup import pages; pages(["Idris Elba"])      -> {asked title: {title, revid, timestamp, text, dump} or None}

Follows redirects. The first run downloads the dump's own index (about 270 MB) and turns it into .cache/index.db; after that each
article costs one small ranged download (a block of 100 articles, about 1 MB). One connection at a time: the dump server allows
three per address, and other sessions share ours. Found blocks are not kept, found articles are."""
import bz2, html, json, os, re, sqlite3, sys, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.join(HERE, ".cache"); DATE = "20261201"
BASE = f"https://dumps.wikimedia.org/enwiki/{DATE}/"; AGENT = "slate-explorer/0.1 (small non-commercial research script)"


def get(name, span=None):
    h = {"User-Agent": AGENT, **({"Range": f"bytes={span[0]}-{span[1]}"} if span else {})}
    for n in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(BASE + name, headers=h), timeout=120).read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503): raise
            time.sleep(int(e.headers.get("Retry-After") or 20))
        except (urllib.error.URLError, TimeoutError, ConnectionError): time.sleep(10)
    raise SystemExit("the dump server keeps refusing; try again later")


def index():
    os.makedirs(CACHE, exist_ok=True); c = sqlite3.connect(os.path.join(CACHE, "index.db"))
    c.execute("create table if not exists at(title text primary key, file text, a int, b int) without rowid"); c.execute("create table if not exists done(file text primary key)")
    c.execute("create table if not exists page(title text primary key, body text)")
    files = json.loads(get("dumpstatus.json"))["jobs"]["articlesmultistreamdump"]["files"]
    for f in sorted(k for k in files if "-index" in k and re.search(r"index\d+\.txt", k)):
        if c.execute("select 1 from done where file=?", (f,)).fetchone(): continue
        rows = [l.split(":", 2) for l in bz2.decompress(get(f)).decode().split("\n") if l]; starts = sorted({int(r[0]) for r in rows})
        data = re.sub(r"-index(\d+)\.txt", r"\1.xml", f); end = dict(zip(starts, starts[1:] + [files[data]["size"]]))
        c.executemany("insert or replace into at values(?,?,?,?)", ((html.unescape(r[2]), data, int(r[0]), end[int(r[0])] - 1) for r in rows if not re.match(r"(?:Wikipedia|Template|Category|Portal|File|Draft|Module|Help|MediaWiki):", r[2])))
        c.execute("insert into done values(?)", (f,)); c.commit(); print("index", f, file=sys.stderr)
    return c


def pages(titles):
    c = index(); out = {}
    def fetch(want):
        want = {t for t in want if not c.execute("select 1 from page where title=?", (t,)).fetchone()}; blocks = {}
        for t in want:
            r = c.execute("select file,a,b from at where title=?", (t,)).fetchone()
            if r: blocks.setdefault(r, set()).add(t)
        for (f, a, b), ts in blocks.items():
            for p in bz2.decompress(get(f, (a, b))).decode().split("</page>"):
                m = re.search(r"<title>(.*?)</title>", p)
                if not m or html.unescape(m[1]) not in ts: continue
                r = re.search(r'<redirect title="(.*?)" />', p); rev = p[p.index("<revision>"):]; x = re.search(r"<text[^>]*>(.*)</text>", p, re.S)
                c.execute("insert or replace into page values(?,?)", (html.unescape(m[1]), json.dumps(dict(title=html.unescape(m[1]), redirect=html.unescape(r[1]) if r else None, revid=int(re.search(r"<id>(\d+)", rev)[1]), timestamp=re.search(r"<timestamp>(.*?)<", rev)[1], text=html.unescape(x[1]) if x else "", dump=DATE))))
            c.commit()
    def held(t): r = c.execute("select body from page where title=?", (t,)).fetchone(); return json.loads(r[0]) if r else None
    norm = {t: (t.strip()[:1].upper() + t.strip()[1:]).replace("_", " ").split("#")[0] for t in titles}
    fetch(set(norm.values())); hop = {p["redirect"].split("#")[0] for t in norm.values() for p in [held(t)] if p and p["redirect"]}; fetch(hop)
    for t, n in norm.items():
        p = held(n)
        out[t] = held(p["redirect"].split("#")[0]) if p and p["redirect"] else p
    return out


if __name__ == "__main__":
    for t, p in pages(sys.argv[1:] or [l.strip() for l in sys.stdin if l.strip()]).items(): print(json.dumps(dict(asked=t, **(p or {"missing": True})), ensure_ascii=False))
