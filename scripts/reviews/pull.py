"""Reads the review pages that may be read -> .cache/pages/<hash>.json (never committed) and .cache/log.json

A page is left alone if: the outlet's robots file bars this script or Claude-User from it, the robots file reserves text
and data mining, the outlet is known to be paid or to refuse Claude, or the page says it is not free to read.
One request at a time per outlet, 4 seconds apart. A refusal is final: no second address, no archive copy.
"""
import concurrent.futures as cf, gzip, hashlib, html, json, os, re, sys, time, urllib.error, urllib.request, urllib.robotparser
import lxml.html

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, ".cache")
AGENT = "slate-explorer/0.1 (small non-commercial research script; follows robots.txt)"
GAP = 4
PAID = "nytimes washingtonpost wsj ft thetimes telegraph newyorker theatlantic economist latimes chicagotribune sfchronicle bostonglobe theglobeandmail wired newrepublic spectator nydailynews vogue gq gq-magazine vanityfair fortune independent.ie".split()
REFUSES = {"independent.co.uk": "refuses Claude's user agent", "the-independent.com": "refuses Claude's user agent"}
RESERVED = r"text (?:and|or|&) data mining|data mining|machine learning|artificial intelligence|\btdm\b"
key = lambda url: hashlib.sha256(re.sub(r"^https?://(www\.)?|[?#].*$|/$", "", url).encode()).hexdigest()[:16]
host = lambda url: re.sub(r"^www\.", "", url.split("/")[2].lower())


def get(url, wait=25):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "text/html,*/*"}), timeout=wait) as r:
        body = r.read()
        if body[:2] == b"\x1f\x8b": body = gzip.decompress(body)      # some servers compress without being asked
        return body.decode(r.headers.get_content_charset() or "utf8", "ignore"), r.geturl()


def rules(h):
    """(robot parser, reason to leave the whole outlet alone or None)"""
    if h in REFUSES: return None, REFUSES[h]
    if any(h == p or h.startswith(p + ".") for p in PAID): return None, "paid outlet"
    for i in range(2):
        try: text, _ = get(f"https://{h}/robots.txt", 20); break
        except urllib.error.HTTPError as e:
            if e.code == 404: text = ""; break
            return None, f"robots file refused ({e.code})"
        except Exception as e: text = None; err = type(e).__name__; time.sleep(3)
    if text is None: return None, f"robots file unreadable ({err})"
    if re.search(RESERVED, text, re.I): return None, "reserves text and data mining in its robots file"
    p = urllib.robotparser.RobotFileParser(); p.parse(text.splitlines())
    return p, None


def read(page):
    """(date, critic, headline, paragraphs, free to read?)"""
    t = lxml.html.fromstring(page)
    meta = {(m.get("property") or m.get("name") or "").lower(): m.get("content") for m in t.xpath("//meta[@content]")}
    ld = []
    for s in t.xpath('//script[@type="application/ld+json"]/text()'):
        try: d = json.loads(s, strict=False)
        except ValueError: continue
        todo = [d]
        while todo:
            x = todo.pop()
            if isinstance(x, list): todo += x
            elif isinstance(x, dict): ld.append(x); todo += [v for v in x.values() if isinstance(v, (dict, list))]
    first = lambda k: next((x[k] for x in ld if x.get(k)), None)
    date = first("datePublished") or meta.get("article:published_time") or meta.get("date") or meta.get("parsely-pub-date")
    who = next((x.get("author") for x in ld if x.get("author") and x.get("datePublished")), None) or first("author")
    who = who[0] if isinstance(who, list) and who else who
    who = who.get("name") if isinstance(who, dict) else who
    who = who[0] if isinstance(who, list) and who else who
    free = not any(str(x.get("isAccessibleForFree")).lower() == "false" for x in ld)
    for bad in t.xpath("//script|//style|//noscript|//aside|//footer|//nav|//figure|//figcaption|//form|//blockquote[contains(@class,'twitter')]"): bad.drop_tree()
    for bad in t.xpath("//header"):                   # one outlet keeps its whole article inside a header
        if sum(len(p.text_content().split()) for p in bad.xpath(".//p")) < 200 and bad.getparent() is not None: bad.drop_tree()
    best = []
    for box in t.xpath("//article|//main|//*[contains(@class,'article-content') or contains(@class,'entry-content') or contains(@class,'a-content') or contains(@class,'storytext') or contains(@id,'storytext')]") or [t]:
        ps = [re.sub(r"\s+", " ", p.text_content()).strip() for p in box.xpath(".//p")]
        ps = [p for p in ps if len(p.split()) >= 12]
        if sum(map(len, ps)) > sum(map(len, best)): best = ps
    if sum(len(p.split()) for p in best) < 200:       # some sites keep the article outside those blocks
        best = [re.sub(r"\s+", " ", p.text_content()).strip() for p in t.xpath("//p")]; best = [p for p in best if len(p.split()) >= 12]
    ps = list(dict.fromkeys(best))
    if sum(len(p.split()) for p in ps) < 200 and first("articleBody"):
        ps = [p.strip() for p in re.split(r"\n+", html.unescape(first("articleBody"))) if len(p.split()) >= 12]
    head = first("headline") or meta.get("og:title")
    return (date or "")[:10] or None, who if isinstance(who, str) else None, html.unescape(head) if isinstance(head, str) else None, ps, free


def one_host(h, jobs):
    cached = lambda j: os.path.exists(os.path.join(CACHE, "pages", key(j["url"]) + ".json"))
    if all(map(cached, jobs)): return [dict(j, host=h, got=True) for j in jobs]
    p, no = rules(h); out = []
    for j in jobs:
        path = os.path.join(CACHE, "pages", key(j["url"]) + ".json")
        if no: out.append(dict(j, host=h, got=False, why=no)); continue
        if os.path.exists(path): out.append(dict(j, host=h, got=True)); continue
        if not (p.can_fetch("slate-explorer", j["url"]) and p.can_fetch("Claude-User", j["url"])): out.append(dict(j, host=h, got=False, why="robots file bars this page")); continue
        time.sleep(GAP)
        try: page, final = get(j["url"])
        except Exception as e: out.append(dict(j, host=h, got=False, why=f"refused or failed ({getattr(e, 'code', type(e).__name__)})")); continue
        try: date, who, head, ps, free = read(page)
        except Exception as e: out.append(dict(j, host=h, got=False, why=f"could not be read ({type(e).__name__})")); continue
        n = sum(len(x.split()) for x in ps)
        if sum(ch.isalpha() or ch.isspace() for x in ps for ch in x) < 0.9 * sum(map(len, ps)): ps, n = [], 0      # not readable text
        why = "says it is not free to read" if not free else "no article text on the page" if n < 200 else None
        if why: out.append(dict(j, host=h, got=False, why=why)); continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        json.dump(dict(url=j["url"], final=final, host=h, date=date, critic=who, headline=head, paragraphs=ps, words=n, retrieved=time.strftime("%Y-%m-%d", time.gmtime())), open(path, "w"), ensure_ascii=False)
        out.append(dict(j, host=h, got=True))
    return out


def main():
    found = json.load(open(os.path.join(CACHE, "found.json"))); jobs, seen = [], set()
    for sid, v in found.items():
        for r in v["reviews"]:
            if (sid, key(r["url"])) not in seen: seen.add((sid, key(r["url"]))); jobs.append(dict(show=sid, url=r["url"], via="wikipedia", cited=r))
    for f in ("seeds.txt",):
        for line in open(os.path.join(HERE, f)):
            if line.startswith("#") or not line.strip(): continue
            sid, *urls = line.split()
            for u in urls:
                if (sid, key(u)) not in seen: seen.add((sid, key(u))); jobs.append(dict(show=sid, url=u, via="search"))
    # A refusal is remembered, so no site is asked twice. --again <host> clears it for one outlet after a fix here.
    again = sys.argv[sys.argv.index("--again") + 1] if "--again" in sys.argv else None
    path = os.path.join(CACHE, "log.json"); old = {(x["show"], x["url"]): x for x in json.load(open(path))} if os.path.exists(path) else {}
    kept = [old[k] for j in jobs if (k := (j["show"], j["url"])) in old and not old[k]["got"] and old[k]["host"] != again]
    known = {(x["show"], x["url"]) for x in kept}; jobs = [j for j in jobs if (j["show"], j["url"]) not in known]
    by = {}
    for j in jobs: by.setdefault(host(j["url"]), []).append(j)
    with cf.ThreadPoolExecutor(12) as ex: out = [x for r in ex.map(lambda kv: one_host(*kv), by.items()) for x in r] + kept
    json.dump(out, open(os.path.join(CACHE, "log.json"), "w"), indent=1, ensure_ascii=False)
    import collections
    print(len(out), "addresses,", sum(x["got"] for x in out), "read"); print(collections.Counter((x["why"]) for x in out if not x["got"]).most_common())
    print(collections.Counter((x["host"], x["why"]) for x in out if not x["got"]).most_common()); print(sorted(collections.Counter(x["show"] for x in out if x["got"]).items()))


if __name__ == "__main__": main()
