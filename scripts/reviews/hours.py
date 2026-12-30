"""Readers of Wikipedia pages, estimated from Wikimedia's bulk hourly counts -> .cache/hours.json {file: {title: views}}

One hour of each month from July 2015 on, at a different day and time each month, desktop and mobile together. Twelve such
hours stand for a year. This replaces the per-page service, which allows our shared address about ten requests a minute.
Files are streamed, two at a time, and only the counts for the performers' pages are kept."""
import concurrent.futures as cf, datetime as D, gzip, json, os, time, urllib.error, urllib.request
import find as F
from pull import AGENT

BASE, PATH = "https://dumps.wikimedia.org/other/pageviews/", os.path.join(F.CACHE, "hours.json")
HOURS = 730                                      # in a month


def name(y, m):
    n = y * 12 + m; return f"{y}/{y}-{m:02d}/pageviews-{y}{m:02d}{2 + n * 5 % 26:02d}-{n * 7 % 24:02d}0000.gz"


def one(f, want):
    for i in range(4):
        try:
            got = {}
            with urllib.request.urlopen(urllib.request.Request(BASE + f, headers={"User-Agent": AGENT}), timeout=60) as r:
                for line in gzip.GzipFile(fileobj=r):
                    if line[:3] == b"en " or line[:5] == b"en.m ":
                        p = line.split(b" ")
                        if p[1] in want: t = want[p[1]]; got[t] = got.get(t, 0) + int(p[2])
                    elif line[:3] > b"en." and line[:3] != b"en.": break          # the file is in alphabetical order
            return f, got
        except urllib.error.HTTPError as e:
            if e.code == 404: return f, None
            time.sleep(int(e.headers.get("Retry-After") or 20))
        except (urllib.error.URLError, OSError, EOFError): time.sleep(10)
    return f, "failed"


def fetch(titles, last):
    store = json.load(open(PATH)) if os.path.exists(PATH) else dict(titles=[], files={})
    if set(titles) - set(store["titles"]): store = dict(titles=sorted(set(titles) | set(store["titles"])), files={})       # new names mean reading the files again
    want = {t.replace(" ", "_").encode(): t for t in store["titles"]}; y, m, todo = 2015, 7, []
    while (y, m) <= last: todo.append(name(y, m)); y, m = (y, m + 1) if m < 12 else (y + 1, 1)
    todo = [f for f in todo if f not in store["files"]]; print(len(want), "titles,", len(todo), "files to read", flush=True)
    with cf.ThreadPoolExecutor(2) as ex:
        for n, (f, got) in enumerate(ex.map(lambda f: one(f, want), todo)):
            if got == "failed": print("failed", f, flush=True); continue
            store["files"][f] = got; json.dump(store, open(PATH + ".new", "w")); os.replace(PATH + ".new", PATH); print(n, time.strftime("%T"), f, len(got or {}), flush=True)


def estimate(store, titles, start, end):
    """(monthly readers, hours sampled) for the months from start up to end, all titles of one page together; None if none was read."""
    y, m, v = start.year, start.month, []
    while D.date(y, m, 1) < end:
        got = store["files"].get(name(y, m))
        if got is not None: v.append(sum(got.get(t, 0) for t in titles))
        y, m = (y, m + 1) if m < 12 else (y + 1, 1)
    return (round(sum(v) / len(v) * HOURS), len(v), sum(v)) if len(v) >= 3 else None
