"""Wikipedia articles from the December 2026 dump, through scripts/pool/b/lookup.py.

That reader splits its index with splitlines(), which also breaks on rarer line characters inside titles and then fails.
This one splits on newlines only and shares the same cache."""
import bz2, html, json, os, re, sqlite3, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "pool", "b"))
import lookup
_c = None


def index():
    global _c
    if _c: return _c
    os.makedirs(lookup.CACHE, exist_ok=True); c = sqlite3.connect(os.path.join(lookup.CACHE, "index.db"))
    c.execute("create table if not exists at(title text primary key, file text, a int, b int) without rowid"); c.execute("create table if not exists done(file text primary key)"); c.execute("create table if not exists page(title text primary key, body text)")
    files = json.loads(lookup.get("dumpstatus.json"))["jobs"]["articlesmultistreamdump"]["files"]
    for f in sorted(k for k in files if "-index" in k and re.search(r"index\d+\.txt", k)):
        if c.execute("select 1 from done where file=?", (f,)).fetchone(): continue
        rows = [l.split(":", 2) for l in bz2.decompress(lookup.get(f)).decode().split("\n") if l]; starts = sorted({int(r[0]) for r in rows})
        data = re.sub(r"-index(\d+)\.txt", r"\1.xml", f); end = dict(zip(starts, starts[1:] + [files[data]["size"]]))
        c.executemany("insert or replace into at values(?,?,?,?)", ((html.unescape(r[2]), data, int(r[0]), end[int(r[0])] - 1) for r in rows if not re.match(r"(?:Wikipedia|Template|Category|Portal|File|Draft|Module|Help|MediaWiki):", r[2])))
        c.execute("insert into done values(?)", (f,)); c.commit(); print("index", f, file=sys.stderr, flush=True)
    _c = c; return c


lookup.index = index; pages = lookup.pages
if __name__ == "__main__": index()
