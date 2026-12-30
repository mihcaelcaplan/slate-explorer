"""Polite, cached reads of Wikipedia wikitext. Many titles per request, one request at a time, waits when told to."""
import json, os, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, ".cache")
API = "https://en.wikipedia.org/w/api.php"
# No contact address, so Wikimedia allows 10 requests a minute. Batches of titles keep us far below that.
AGENT = "slate-explorer/0.1 (small non-commercial research script; batched, cached)"
GAP = 8
_last = 0.0


def call(params):
    global _last
    url = API + "?" + urllib.parse.urlencode({**params, "format": "json", "formatversion": 2, "maxlag": 5})
    for attempt in range(8):
        time.sleep(max(0, _last + GAP - time.time()))
        _last = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as r:
                d = json.load(r)
            if (d.get("error") or {}).get("code") != "maxlag":
                return d
            wait = 10
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503):
                raise
            wait = max(5, int(e.headers.get("Retry-After") or 0)) * (attempt + 1)
        print(f"  told to wait, {wait}s")
        time.sleep(wait)
    raise SystemExit("Wikipedia keeps refusing. Try again later; do not work around it.")


def pages(titles, refresh=False):
    """{asked title: {title, revid, timestamp, fetched, text} or None when the page does not exist}"""
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, "pages.json")
    store = json.load(open(path)) if os.path.exists(path) else {}
    todo = [t for t in dict.fromkeys(titles) if refresh or t not in store]
    for i in range(0, len(todo), 40):
        batch, cont, got, alias = todo[i:i + 40], {}, {}, {}
        while True:
            d = call({"action": "query", "prop": "revisions", "rvprop": "ids|timestamp|content", "rvslots": "main",
                      "redirects": 1, "titles": "|".join(batch), **cont})
            q = d["query"]
            for m in q.get("normalized", []) + q.get("redirects", []):
                alias[m["from"]] = (m["to"], m.get("tofragment"))
            for p in q.get("pages", []):
                if p.get("revisions"):
                    r = p["revisions"][0]
                    got[p["title"]] = dict(title=p["title"], revid=r["revid"], timestamp=r["timestamp"],
                                           fetched=time.strftime("%Y-%m-%d", time.gmtime()), text=r["slots"]["main"]["content"])
            if "continue" not in d:
                break
            cont = d["continue"]
        for t in batch:
            end, hops = t, 0
            while end in alias and hops < 5:
                end, hops = alias[end][0], hops + 1
            store[t] = got.get(end)
        json.dump(store, open(path, "w"))
        print(f"  fetched {len(batch)} titles, {sum(store[t] is not None for t in batch)} exist")
    return {t: store[t] for t in titles}
