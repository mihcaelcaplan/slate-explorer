"""Review citations around each premiere, from the shows' Wikipedia pages -> scripts/reviews/.cache/found.json

A citation counts if it is dated from 30 days before to 31 days after the first episode, and it either says "review" in
its title or address, or is cited in a reception section. Ratings, awards, interviews and lists are dropped.
"""
import datetime as D, glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CACHE = os.path.join(HERE, ".cache")
sys.path.insert(0, os.path.join(HERE, "..", "corpus"))
import wiki
wiki.CACHE = CACHE
from fetch import plain, template_at

BEFORE, AFTER = 30, 31
MONTHS = "january february march april may june july august september october november december".split()
AGGREGATE = r"rottentomatoes|metacritic|wikipedia|archive\.org|tvseriesfinale|showbuzz|nielsen|programminginsider|goldenglobes|emmys\.com|barb\.co|spotted|youtube|twitter|x\.com|instagram|press|justwatch|parrotanalytics|imdb"
NOT_REVIEW = r"\b(ratings|viewers|viewership|renew|nominat|award|emmy|globes?|casting|joins? cast|trailer|teaser|premiere date|soundtrack|explained|interview|how to watch|when is|where to watch|everything we know|best (?:tv|new|shows)|most[- ]watched|canceled|cancelled|what to watch|score chart|box office|podcast|recap)\b"


def date(s):
    s = plain(s or "").strip().lower()
    m = re.search(r"(\d{4})-(\d\d)-(\d\d)", s)
    if m: return D.date(*map(int, m.groups()))
    m = re.search(r"([a-z]+)\.? (\d{1,2}),? (\d{4})", s) or re.search(r"(\d{1,2}) ([a-z]+)\.?,? (\d{4})", s)
    if not m: return None
    a, b, y = m.groups()
    mon, day = (a, b) if a.isalpha() else (b, a)
    i = next((i for i, x in enumerate(MONTHS) if x.startswith(mon[:3])), None)
    try: return D.date(int(y), i + 1, int(day)) if i is not None else None
    except ValueError: return None


def cites(text):
    """(arguments, was it cited or written in a reception section) for each citation template."""
    spans, names = [], set()
    heads = [(m.start(), len(m[1]), m[2].lower()) for m in re.finditer(r"^(=+)\s*(.*?)\s*=+\s*$", text, re.M)]
    for i, (at, lv, h) in enumerate(heads):
        if re.search(r"recept|critical|review", h) and not re.search(r"viewers|ratings|award|accolade", h):
            end = next((a for a, l, _ in heads[i + 1:] if l <= lv), len(text)); spans.append((at, end))
    for a, b in spans: names |= {n.strip().strip('"') for n in re.findall(r"<ref name\s*=\s*([^>/]+)", text[a:b])}
    for m in re.finditer(r"\{\{\s*cite (?:web|news|magazine|journal|av media)", text, re.I):
        ref = re.search(r"<ref name\s*=\s*([^>/]+)>\s*$", text[max(0, m.start() - 200):m.start()])
        inside = any(a <= m.start() < b for a, b in spans) or bool(ref and ref[1].strip().strip('"') in names)
        yield template_at(text, m.start()), inside


def main():
    shows = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "data/shows/*.json"))):
        d = json.load(open(f)); s = json.load(open(os.path.join(ROOT, f"data/seasons/{d['id']}.json")))["seasons"][0]
        page = d["evidence"]["title"]["source"].split("/wiki/")[1].replace("_", " ")
        base = re.sub(r" \((?:.*TV series|miniseries)\)$", "", page)
        shows[d["id"]] = dict(title=d["title"], premiere=s["start"], pages=[page, f"{base} season 1"])
    got = wiki.pages([p for s in shows.values() for p in s["pages"]])
    out = {}
    for sid, s in shows.items():
        p0, seen, rows = D.date.fromisoformat(s["premiere"]), set(), []
        for t in s["pages"]:
            page = got.get(t)
            if not page or page["title"] in seen: continue
            seen.add(page["title"])
            for a, inside in cites(page["text"]):
                url, title = a.get("url", "").strip(), plain(a.get("title", ""))
                when = date(a.get("date"))
                if not url or not when or not -BEFORE <= (when - p0).days <= AFTER: continue
                if re.search(AGGREGATE, url) or not (inside or re.search("review", title + url, re.I)): continue
                if re.search(NOT_REVIEW, title, re.I) and not re.search(r"review", title, re.I): continue
                who = plain(a.get("author", "") or a.get("author1", "") or " ".join(x for x in (a.get("first", a.get("first1", "")), a.get("last", a.get("last1", ""))) if x))
                out_ = dict(url=url, title=title, critic=who or None, outlet=plain(a.get("website", "") or a.get("work", "") or a.get("newspaper", "") or a.get("magazine", "") or a.get("publisher", "")) or None,
                            cited_date=str(when), days=(when - p0).days, wiki=dict(title=page["title"], revid=page["revid"]))
                if url not in {r["url"] for r in rows}: rows.append(out_)
        out[sid] = dict(premiere=s["premiere"], reviews=rows)
    for sid, (_, prem) in json.load(open(os.path.join(HERE, "extra.json")))["shows"].items(): out[sid] = dict(premiere=prem, reviews=[])
    os.makedirs(CACHE, exist_ok=True)
    json.dump(out, open(os.path.join(CACHE, "found.json"), "w"), indent=1, ensure_ascii=False)
    return out


if __name__ == "__main__":
    import collections
    o = main(); hosts = collections.Counter()
    for k, v in o.items():
        print(k, v["premiere"], len(v["reviews"]))
        for r in v["reviews"]: hosts[re.sub(r"^www\.", "", r["url"].split("/")[2])] += 1
    print(hosts.most_common())
