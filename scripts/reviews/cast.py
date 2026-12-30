"""Main cast of each first season and what they had done before it -> data/cast/<show>.json   (facts from Wikipedia)

For up to 8 billed leads: titles their own page names in its introduction with a year before the premiere, the number of
screen credits in their filmography before that year, and mean monthly views of their page in the 12 months that end two
months before the premiere. The views are the only one of the three that was fixed before the show aired.
Nothing about private life is read or stored.
"""
import datetime as D, glob, json, os, re, statistics, sys, time, urllib.error, urllib.parse, urllib.request
import find as F
from pull import AGENT

LEADS = 8
VIEWS = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/{}/monthly/{}/{}"
LINK = r"\[\[([^\]|#]+)(?:\|([^\]]+))?\]\]"


def clean(t): return re.sub(r"<!--.*?-->", "", re.sub(r"<ref\b[^>]*/>|<ref\b[^>]*>.*?</ref>", "", t, flags=re.S | re.I), flags=re.S)


def in_first(section, name, title):
    """True, False or None (the page does not say) for: a main part in the first season."""
    for line in re.split(r"\n(?=\s*[*|;]|\|-)", section):
        if f"[[{title}" not in line and name not in line: continue
        m = re.search(r"\((?:main:? |recurring:? |guest:? )*(?:seasons?|series) ([\d–\-, &and]+)", line, re.I)
        if m: return bool(re.match(r"\s*1\b", m[1])) and not re.search(r"\(guest|recurring:? (?:season|series)s? 1", line, re.I)
        after = section[section.index(line) + len(line):][:260]
        cell = re.search(r"\{\{\s*c?(Main|Guest|Recurring|N/?A|none|Does|Star)", after.split("|-")[0], re.I)
        if cell: return cell[1].lower() in ("main", "star")
        return None
    return None


def leads(show, pages):
    out, note = [], None
    for p in pages:
        t = clean(p["text"]); box = re.search(r"\|\s*starring\s*=(.*?)\n\s*\|\s*\w+\s*=", t, re.S)
        heads = list(re.finditer(r"^(==+)\s*(.*?)\s*==+\s*$", t, re.M)); sect = ""
        for i, h in enumerate(heads):
            if re.match(r"(cast|main cast|characters)", h[2], re.I):
                end = next((x.start() for x in heads[i + 1:] if len(x[1]) <= len(h[1])), len(t)); sect = t[h.start():end]; break
        names = re.findall(LINK, box[1]) if box and "#" not in box[1] else []
        if not names:
            main = re.search(r"^===+\s*(?:Main|Starring).*?===+\s*$(.*?)(?=^==|\Z)", sect, re.S | re.M)
            names = re.findall(r"^\s*[*;|]\s*" + LINK, main[1] if main else sect, re.M)
        for a, b in names:
            if re.match(r"(file|image|category|season)", a, re.I) or a in [x["page"] for x in out]: continue
            name = b or re.sub(r" \(.*?\)$", "", a)
            first = in_first(sect, name, a) if "season 1" not in p["title"] else True
            out.append(dict(name=F.plain(name), page=a, first_season=first))
        if out: return [x for x in out if x["first_season"] is not False][:LEADS], p
    return [], pages[0]


def before(text, year):
    """(titles named in the introduction with an earlier year, screen credits in the filmography before that year or None)"""
    t = clean(text); intro = re.split(r"^==[^=]", t, maxsplit=1, flags=re.M)[0]
    named = []
    for m in re.finditer(r"''+\s*(.+?)\s*''+\s*\(((?:19|20)\d\d)(?:[–-](present|(?:19|20)?\d\d))?", intro):
        title = F.plain(m[1]).strip("' ")
        if int(m[2]) < year and title and len(title) < 80 and title not in [n["title"] for n in named]: named.append(dict(title=title, year=int(m[2])))
    m = re.search(r"^==\s*(?:.*filmography|.*credits|.*performances|acting.*|screen.*|film.*)\s*==\s*$", t, re.M | re.I)
    if not m: return named, None
    end = re.search(r"^==[^=]", t[m.end():], re.M); part = t[m.end():m.end() + end.start()] if end else t[m.end():]
    n, stop = 0, re.compile(r"^===+\s*.*(?:stage|theat|video game|music|audio|radio|podcast|award|director|producer|commercial)", re.I)
    for block in re.split(r"(?m)^(?====)", part):
        if stop.match(block): continue
        last, span = None, 0
        for row in re.split(r"\n\|-.*", block):
            y = re.search(r"(?:^|[|!\s])((?:19|20)\d\d)\b", row[:120])
            if y: last = int(y[1]); s = re.search(r'rowspan\s*=\s*"?(\d+)', row[:120]); span = int(s[1]) if s else 1
            elif span <= 1: continue
            else: span -= 1
            if "''" in row or "[[" in row: n += last < year
    return named, n or None


def views(page, premiere):
    end = (premiere.replace(day=1) - D.timedelta(days=32)).replace(day=1); start = end.replace(year=end.year - 1)
    path = os.path.join(F.CACHE, "views.json"); store = json.load(open(path)) if os.path.exists(path) else {}
    k = f"{page}|{start}|{end}"
    if k not in store:
        time.sleep(1.2); url = VIEWS.format(urllib.parse.quote(page.replace(" ", "_"), safe=""), start.strftime("%Y%m%d00"), (end - D.timedelta(days=1)).strftime("%Y%m%d00"))
        for i in range(5):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=30) as r: store[k] = [x["views"] for x in json.load(r)["items"]]; break
            except urllib.error.HTTPError as e:
                if e.code == 404: store[k] = []; break
                if e.code in (429, 503): time.sleep(int(e.headers.get("Retry-After") or 10 * (i + 1))); continue
                raise
        else: return None, url
        json.dump(store, open(path, "w"))
    v = store[k]
    return (dict(monthly_mean=round(statistics.mean(v)), months=len(v), start=str(start), end=str(end)) if v else None), None


def main():
    st = F.wiki.pages([]); store = json.load(open(os.path.join(F.CACHE, "pages.json"))); todo = {}
    for f in sorted(glob.glob(os.path.join(F.ROOT, "data/shows/*.json"))):
        d = json.load(open(f)); prem = json.load(open(os.path.join(F.ROOT, f"data/seasons/{d['id']}.json")))["seasons"][0]["start"]
        page = d["evidence"]["title"]["source"].split("/wiki/")[1].replace("_", " "); page = urllib.parse.unquote(page)
        base = re.sub(r" \((?:.*TV series|miniseries)\)$", "", page)
        pages = [store[k] for k in (f"{base} season 1", page) if store.get(k)]
        todo[d["id"]] = (prem, d["title"], *leads(d["id"], pages)) if pages else (prem, d["title"], [], None)
    people = F.wiki.pages(sorted({x["page"] for v in todo.values() for x in v[2]}))
    os.makedirs(os.path.join(F.ROOT, "data/cast"), exist_ok=True)
    for sid, (prem, title, cast, page) in todo.items():
        rows = []
        for i, x in enumerate(cast, 1):
            p = people.get(x["page"]); real = p["title"] if p else None
            named, n = before(p["text"], int(prem[:4])) if p else ([], None)
            v, _ = views(real, D.date.fromisoformat(prem)) if p else (None, None)
            fact = {"tag": "fact", "source": "https://en.wikipedia.org/wiki/" + (real or page["title"]).replace(" ", "_"), "date": p["fetched"] if p else page["fetched"]}
            rows.append(dict(billing=i, name=x["name"], page=real, first_season=x["first_season"], named_before=named, screen_credits_before=n, views_before=v,
                             evidence=dict(named_before=fact, screen_credits_before={"tag": "calculated", "method": "Rows of the film and television tables on the person's page dated before the premiere year.", "source": fact["source"]},
                                           views_before={"tag": "fact", "source": "https://wikimedia.org/api/rest_v1/", "reason": "Mean monthly views by people of the English Wikipedia page, 12 months ending two months before the premiere."})))
        doc = dict(show=sid, premiere=prem, source=dict(page=page["title"], revid=page["revid"], fetched=page["fetched"]) if page else None, leads=rows,
                   evidence={"leads": {"tag": "fact", "source": "https://en.wikipedia.org/w/index.php?oldid=%d" % page["revid"], "date": page["fetched"], "reason": f"Billing order on the page, first season only, at most {LEADS}. first_season is null where the page does not mark seasons."}} if page else {})
        json.dump(doc, open(os.path.join(F.ROOT, f"data/cast/{sid}.json"), "w"), indent=2, ensure_ascii=False)
        print(sid, [(r["name"], len(r["named_before"]), r["screen_credits_before"], (r["views_before"] or {}).get("monthly_mean"), r["first_season"]) for r in rows], flush=True)


if __name__ == "__main__": main()
