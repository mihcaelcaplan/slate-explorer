"""Polite, cached reads of Wikipedia for pool A. One request at a time, up to 50 pages each, waits when told to.
Same manners as scripts/corpus/wiki.py; the cache is SQLite because several thousand pages do not fit one JSON file."""
import json, os, sqlite3, time, urllib.error, urllib.parse, urllib.request, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, ".cache")
API = "https://en.wikipedia.org/w/api.php"
AGENT = "slate-explorer/0.1 (small non-commercial research script; batched, cached)"
GAP = 7          # seconds between requests: under the 10 a minute allowed without a contact address
_last = 0.0


def db():
    os.makedirs(CACHE, exist_ok=True)
    c = sqlite3.connect(os.path.join(CACHE, "wiki.db"), timeout=60)
    c.execute("pragma journal_mode=wal")
    c.execute("create table if not exists page(title text primary key, revid int, ts text, fetched text, body blob)")
    c.execute("create table if not exists alias(asked text primary key, title text)")
    c.execute("create table if not exists cat(name text primary key, fetched text, members text)")
    return c


def call(params):
    global _last
    data = urllib.parse.urlencode({**params, "format": "json", "formatversion": 2, "maxlag": 5})
    for attempt in range(30):
        time.sleep(max(0, _last + GAP - time.time()))
        _last = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(API + "?" + data, headers={"User-Agent": AGENT}), timeout=90) as r:
                d = json.load(r)
            code = (d.get("error") or {}).get("code", "")
            if not code: return d
            if code not in ("maxlag", "cirrussearch-too-busy-error", "ratelimited", "readonly"): raise SystemExit(d["error"])
            wait = 15 + 10 * attempt
            print("  " + code, flush=True)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 502, 503, 504): raise
            wait = int(e.headers.get("Retry-After") or 30) + 1      # what the server asks; its quota refills once a minute
        except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError) as e:
            wait = 10 + 5 * attempt
        print(f"  told to wait, {wait}s", flush=True)
        time.sleep(wait)
    raise SystemExit("Wikipedia keeps refusing. Try again later; do not work around it.")


def category(name, c=None):
    """[(ns, title)] of a category, cached."""
    c = c or db()
    got = c.execute("select members from cat where name=?", (name,)).fetchone()
    if got: return json.loads(got[0])
    out, cont = [], {}
    while True:
        d = call({"action": "query", "list": "categorymembers", "cmtitle": "Category:" + name, "cmlimit": 500, "cmprop": "title", **cont})
        out += [(m["ns"], m["title"]) for m in d["query"]["categorymembers"]]
        if "continue" not in d: break
        cont = d["continue"]
    c.execute("insert or replace into cat values(?,?,?)", (name, time.strftime("%Y-%m-%d", time.gmtime()), json.dumps(out))); c.commit()
    return out


def fetch(titles, c=None):
    """Makes sure every title is in the cache."""
    c = c or db()
    have = {r[0] for r in c.execute("select asked from alias")}
    todo = [t for t in dict.fromkeys(titles) if t not in have]
    for i in range(0, len(todo), 50):
        batch, cont, got, alias = todo[i:i + 50], {}, set(), {}
        while True:
            d = call({"action": "query", "prop": "revisions", "rvprop": "ids|timestamp|content", "rvslots": "main",
                      "redirects": 1, "titles": "|".join(batch), **cont})
            q = d["query"]
            for m in q.get("normalized", []) + q.get("redirects", []): alias[m["from"]] = m["to"]
            for p in q.get("pages", []):
                if p.get("revisions"):
                    r = p["revisions"][0]; got.add(p["title"])
                    c.execute("insert or replace into page values(?,?,?,?,?)", (p["title"], r["revid"], r["timestamp"], time.strftime("%Y-%m-%d", time.gmtime()), zlib.compress(r["slots"]["main"]["content"].encode())))
            if "continue" not in d: break
            cont = d["continue"]
        for t in batch:
            end, hops = t, 0
            while end in alias and hops < 5: end, hops = alias[end], hops + 1
            c.execute("insert or replace into alias values(?,?)", (t, end if end in got else None))
        c.commit()
        print(f"  {i + len(batch)}/{len(todo)} fetched, {len(got)} of {len(batch)} exist", flush=True)


def page(title, c):
    a = c.execute("select title from alias where asked=?", (title,)).fetchone()
    if not a or not a[0]: return None
    r = c.execute("select title,revid,ts,fetched,body from page where title=?", (a[0],)).fetchone()
    return dict(title=r[0], revid=r[1], timestamp=r[2], fetched=r[3], text=zlib.decompress(r[4]).decode())
