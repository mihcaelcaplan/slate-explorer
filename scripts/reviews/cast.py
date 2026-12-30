"""Main cast of each first season and what they had done before it -> data/cast/<show>.json, data/cast/profiles.json

  cast.py --pages    reads show, performer and filmography pages from Wikipedia's bulk dump of 1 December 2026 (dump.py), resumes
  cast.py --views    asks Wikimedia for monthly page views before the premiere (one page a request, resumes from the cache)
  cast.py            builds the files from the caches; asks for nothing

Facts are credited work only; nothing about private life is read or stored. A profile is a kind of casting, judged from those
facts by the rules below, with the inputs beside it. Profiles hold no names: a proposal may ask for a kind, never for a person.
"""
import collections, datetime as D, glob, json, os, re, statistics, sys, time, urllib.error, urllib.parse, urllib.request
import credits as C, dump, find as F
from pull import AGENT

LEADS, TOP, OUT = 8, 4, os.path.join(F.ROOT, "data", "cast")
VIEWS = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/{}/monthly/{}/{}"
VPATH = os.path.join(F.CACHE, "views.json")
LINK = r"\[\[([^\]|#]+)(?:\|([^\]]+))?\]\]"
FAME = [(5000, "little known"), (30000, "known to some"), (100000, "well known"), (10 ** 9, "very well known")]       # page views a month before the premiere
js = lambda p: json.load(open(p))


def shows():
    """{id: title, premiere, page, comedy, animated} for the 24 and both rosters."""
    out = {}
    for f in sorted(glob.glob(os.path.join(F.ROOT, "data/roster/*/*.json"))):
        d = js(f); url = d.get("wikipedia_url"); g = " ".join(d["genres"] or []) + " " + (d.get("list_section") or "")
        if url and d.get("first_release"): out[d["id"]] = dict(title=d["title"], premiere=d.get("premiere") or d["first_release"], url=url, genres=g, animated=bool(d.get("animated")), list="roster")
    for f in sorted(glob.glob(os.path.join(F.ROOT, "data/shows/*.json"))):
        d = js(f); prem = js(os.path.join(F.ROOT, f"data/seasons/{d['id']}.json"))["seasons"][0]["start"]
        out[d["id"]] = dict(title=d["title"], premiere=prem, url=d["evidence"]["title"]["source"], genres=d["layers"]["genre"], animated=False, list="the 24")
    for v in out.values():
        v["page"] = urllib.parse.unquote(v["url"].split("/wiki/")[1]).replace("_", " ").split("#")[0]; v["comedy"] = bool(re.search("comed|comic|satire|sitcom", v["genres"], re.I))
        v["base"] = re.sub(r" \((?:.*TV series|miniseries|.*series)\)$", "", v["page"]); v["premiere"] = (v["premiere"] + "-01-01")[:10]
    return out


def read(titles):
    """Pages by title from the dump, added to the cache next to those the API gave earlier."""
    path = os.path.join(F.CACHE, "pages.json"); store = js(path); todo = [t for t in dict.fromkeys(titles) if t not in store]
    print(len(todo), "pages to read", flush=True)
    if todo:
        for t, p in dump.pages(todo).items(): store[t] = dict(title=p["title"], revid=p["revid"], timestamp=p["timestamp"], fetched=time.strftime("%Y-%m-%d", time.gmtime()), dump=p["dump"], text=p["text"]) if p else None
        json.dump(store, open(path + ".new", "w")); os.replace(path + ".new", path)
    return {t: store[t] for t in titles}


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


def unlinked(line):
    """A billed name with no page of its own."""
    x = F.plain(re.sub(r"\{\{.*?\}\}|<.*?>", "", line)).strip(" *|'")
    return x if re.fullmatch(r"(?:[A-ZÀ-Ý][\w.'’-]*\s+){1,3}(?:[A-ZÀ-Ý][\w'’.-]*)", x) and not re.search(r"season|series|cast|list|below|main", x, re.I) else None


def leads(pages):
    for p in pages:
        t = C.clean(p["text"]); box = re.search(r"\|\s*(?:starring|voices|cast)\s*=(.*?)\n\s*\|\s*\w+\s*=", t, re.S); sect = ""; names = []
        heads = list(re.finditer(r"^(==+)\s*(.*?)\s*==+\s*$", t, re.M))
        for i, h in enumerate(heads):
            if re.match(r"(cast|main cast|voice cast|characters|episodes and cast)", h[2], re.I):
                end = next((x.start() for x in heads[i + 1:] if len(x[1]) <= len(h[1])), len(t)); sect = t[h.start():end]; break
        def take(lines):
            for l in lines:
                m = re.findall(LINK, l)
                if m: names.extend((a.strip(), (b or re.sub(r" \(.*?\)$", "", a)).strip()) for a, b in m)
                elif u := unlinked(l): names.append((None, u))
        if box and not re.search(r"\[\[(?:#|List of|[^\]|]*#)", box[1]): take(re.split(r"\n\s*\*|<br\s*/?>|\n", box[1]))
        if not names:
            main = re.search(r"^===+\s*(?:Main|Starring|Regular).*?===+\s*$(.*?)(?=^==|\Z)", sect, re.S | re.M); s = main[1] if main else sect
            for l in re.findall(r"^\s*[*;|]\s*(.+)$", s, re.M):
                m = re.match(LINK + r"(?=.{0,40}\bas\b|\s*$)", l) or (re.match(LINK, l) if main else None)
                if m: names.append((m[1].strip(), m[2] or re.sub(r" \(.*?\)$", "", m[1])))
                elif " as " in l and (u := unlinked(l.split(" as ")[0])): names.append((None, u))
        linked = {}                                   # a name left unlinked in the list is often linked elsewhere on the page
        for a, b in re.findall(LINK, t):
            for n in (b, a, re.sub(r" \(.*?\)$", "", a)):
                if n: linked.setdefault(n.strip(), a.strip())
        names = [(a or linked.get(b), b) for a, b in names]; out = []
        for a, b in names:
            if a and re.match(r"(file|image|category|season|list of|:)", a, re.I) or b in [x["name"] for x in out]: continue
            out.append(dict(name=F.plain(b), page=a, first_season=True if "season 1" in p["title"] else in_first(sect, b, a or "\0")))
        out = [x for x in out if x["first_season"] is not False][:LEADS]
        if out: return out, p
    return [], pages[0] if pages else None


def alphabetical(c):
    last = [x["name"].split()[-1].lower() for x in c]; return len(c) >= 4 and last == sorted(last)      # such billing says nothing about who leads


def front(c): return c if alphabetical(c) else c[:TOP]


def window(premiere):
    """The 12 months that end two months before the premiere; Wikimedia counts start in July 2015."""
    end = (D.date.fromisoformat(premiere).replace(day=1) - D.timedelta(days=32)).replace(day=1); start = max(end.replace(year=end.year - 1), D.date(2015, 7, 1))
    return (start, end) if (end - start).days > 85 else None


def fetch_views(todo):
    store = js(VPATH) if os.path.exists(VPATH) else {}; todo = [t for t in dict.fromkeys(todo) if "|".join(map(str, t)) not in store]; print(len(todo), "to ask", flush=True); gap = 6            # without a contact address Wikimedia allows about 10 a minute
    for n, (page, start, end) in enumerate(todo):
        time.sleep(gap); url = VIEWS.format(urllib.parse.quote(page.replace(" ", "_"), safe=""), start.strftime("%Y%m%d00"), (end - D.timedelta(days=1)).strftime("%Y%m%d00"))
        for i in range(8):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=30) as r: got = [x["views"] for x in json.load(r)["items"]]; break
            except urllib.error.HTTPError as e:
                if e.code == 404: got = []; break
                if e.code not in (429, 503): raise
                time.sleep(int(e.headers.get("Retry-After") or 20) + 2 + 5 * i)
            except (TimeoutError, urllib.error.URLError, ConnectionError): time.sleep(10)
        else: raise SystemExit("Wikimedia keeps refusing. Try again later; do not work around it.")
        store[f"{page}|{start}|{end}"] = got
        if n % 10 == 0 or n == len(todo) - 1: json.dump(store, open(VPATH + ".new", "w")); os.replace(VPATH + ".new", VPATH); print(n, time.strftime("%T"), flush=True)
    json.dump(store, open(VPATH, "w"))


def kind(x, comedy):
    """(kind, extra marks) of one lead, from the counts alone."""
    b = x["before"]; marks = []
    if x["calling"] and "comedian" in x["calling"] and not comedy: marks.append("comedy performer in a drama")
    if x["calling"] and set(x["calling"]) & {"singer", "rapper", "musician", "songwriter"}: marks.append("also a music performer")
    if x["calling"] and set(x["calling"]) & {"wrestler", "professional wrestler", "footballer", "basketball player", "rugby", "athlete", "martial artist"}: marks.append("also an athlete")
    if x["page"] is None: return "no page of their own", marks
    if b is None: return "work before not listed", marks
    f, s, m = b["films"], b["series"], b["main_parts_in_series"]
    if f + s == 0: return "first screen role", marks
    if f + s <= 5: return "newcomer", marks
    if m is None: return "working actor, earlier main parts not stated", marks
    if m == 0: return "film actor in a first main part in a series" if f >= 8 and f >= 1.5 * s else "supporting player in a first main part in a series", marks
    if f >= 15 and f >= 2 * s: return "film actor who has had main parts in series", marks
    return "series regular many times over" if m >= 4 else "series regular before", marks


def fame(x):
    v = x["views_before"]
    if v: return next(n for top, n in FAME if v["monthly_mean"] < top)
    if x["page"] is None: return "little known"
    if x["views_asked"] and x["before"] and x["before"]["films"] + x["before"]["series"] <= 12: return "little known"      # no page under this title yet, and little work
    return None


def profile(cast, animated):
    """The kind of casting, as judged."""
    face = front(cast); known = [x for x in face if x["fame"]]; order = [n for _, n in FAME]; level = lambda x: order.index(x["fame"]); v = [(x["views_before"] or {}).get("monthly_mean", 0) for x in known]
    if not cast: return None
    if len(known) < max(1, len(face) * 0.7): shape = None
    elif len(known) == 1: shape = "one lead"
    else:
        top = max(range(len(known)), key=lambda i: v[i]); rest = [level(x) for i, x in enumerate(known) if i != top]; mid = statistics.median(rest)
        shape = ("little-known ensemble" if max(map(level, known)) == 0 or (mid == 0 and level(known[top]) == 1) else "ensemble of well-known faces" if mid >= 2
                 else "one well-known name among lesser-known players" if level(known[top]) >= 2 and v[top] >= 3 * sorted(v)[-2] else "a few well-known names among lesser-known players" if level(known[top]) >= 2 else "familiar faces, no big name")
    abc = alphabetical(cast)
    lead = max(known, key=lambda x: (x["views_before"] or {}).get("monthly_mean", 0)) if abc and known else cast[0]; c = collections.Counter(x["kind"] for x in cast); most, n = c.most_common(1)[0]; marks = [m for m in dict.fromkeys(m for x in cast[:3] for m in x["marks"])]
    new = sum(x["kind"] in ("first screen role", "newcomer", "no page of their own") for x in cast)
    text = (shape[0].upper() + shape[1:] if shape else "How well known they were cannot be told") + f". {'Best known (billing is alphabetical)' if abc and known else 'First billed'}: {lead['kind']}" + (f", {lead['fame']}" if lead["fame"] else "")
    text += (f". {new} of {len(cast)} leads new to the screen" if new >= 2 else "") + (f". Among the first three: {', '.join(marks)}" if marks else "") + ("." if not animated else ". Voice cast.")
    return dict(shape=shape, first_lead=lead["kind"], first_lead_known=lead["fame"], new_to_screen=new, leads=len(cast), marks=marks, commonest_kind=most if n > 1 else None, billing_alphabetical=abc, text=text)


def main():
    todo = shows(); path = os.path.join(F.CACHE, "pages.json"); ask = "--pages" in sys.argv
    if ask: read(sorted({v["page"] for v in todo.values()} | {v["base"] + " season 1" for v in todo.values() if v["list"] == "the 24" or not v["animated"]}))
    store = js(path); cast = {s: leads([store[k] for k in (v["base"] + " season 1", v["page"]) if store.get(k)]) for s, v in todo.items()}
    people = sorted({x["page"] for c, _ in cast.values() for x in c if x["page"]})
    if ask:
        got = read(people); read(sorted({s for p in got.values() if p and (s := C.subpage(p["text"], p["title"]))})); store = js(path)
    if "--views" in sys.argv:
        order = sorted(cast, key=lambda s: todo[s]["list"] != "the 24")
        fetch_views([(store[x["page"]]["title"], *w) for s in order if (w := window(todo[s]["premiere"])) for x in front(cast[s][0]) if x["page"] and store.get(x["page"])])
    seen = js(VPATH) if os.path.exists(VPATH) else {}; os.makedirs(OUT, exist_ok=True); brief, waiting = {}, 0
    for sid, (c, src) in cast.items():
        v = todo[sid]; year, w, out = int(v["premiere"][:4]), window(v["premiere"]), []
        if not c or src is None: continue
        if any(x["page"] and x["page"] not in store for x in c): waiting += 1; continue
        for i, x in enumerate(c, 1):
            p = store.get(x["page"]) if x["page"] else None; real = p["title"] if p else None
            if real and re.search(r"\|\s*num_episodes\s*=|\{\{\s*(?:disambig|hndis|human name disambiguation|infobox television)\b", p["text"], re.I): continue        # not a person
            sub = C.subpage(p["text"], real) if p else None; q = store.get(sub) if sub else None; key = f"{real}|{w[0]}|{w[1]}" if w else None
            n = seen.get(key); b = C.before((q or p)["text"], year, bool(q)) if p else None
            fact = {"tag": "fact", "source": "https://en.wikipedia.org/w/index.php?oldid=%d" % (q or p or src)["revid"], "date": (q or p or src)["fetched"]}
            r = dict(billing=i, name=x["name"], page=real, first_season=x["first_season"], calling=C.calling(p["text"]) if p else None, named_before=C.named(p["text"], year, F.plain) if p else [], before=b, views_asked=n is not None,
                     views_before=dict(monthly_mean=round(statistics.mean(n)), months=len(n), start=str(w[0]), end=str(w[1])) if n else None)
            r["fame"] = fame(r); r["kind"], r["marks"] = kind(r, v["comedy"])
            r["evidence"] = dict(before={"tag": "calculated", "method": "Rows of the film and television tables or lists dated before the premiere year. A main part is one the page calls main, lead or regular, or 8 or more episodes a year.", "source": fact["source"]}, calling={**fact, "reason": "Words from the page's first sentence as it stands today, so they may describe later fame."},
                                 views_before={"tag": "fact", "source": "https://wikimedia.org/api/rest_v1/", "date": "2026-12-30", "reason": "Mean monthly readers of the English page before the premiere." if n else "No count under today's title: no page yet, or it was moved." if n == [] else "Wikimedia has no counts before July 2015." if not w else "Not asked: only the first four billed are asked for." if x not in front(c) else "Not asked yet."},
                                 kind={"tag": "judged", "reason": "Sorted by the rules in scripts/reviews/cast.py from the counts beside it."}, fame={"tag": "judged", "reason": "Cut at 5,000, 30,000 and 100,000 readers a month; cut-offs chosen by hand."})
            out.append(r)
        if not out: continue
        pr = profile(out, v["animated"]); doc = dict(show=sid, title=v["title"], premiere=v["premiere"], list=v["list"], animated=v["animated"], comedy=v["comedy"],
                   source=dict(page=src["title"], url="https://en.wikipedia.org/w/index.php?oldid=%d" % src["revid"], fetched=src["fetched"]), leads=out, profile=pr,
                   evidence={"leads": {"tag": "fact", "source": "https://en.wikipedia.org/w/index.php?oldid=%d" % src["revid"], "date": src["fetched"], "reason": f"Billing order on the page, at most {LEADS}. first_season is null where the page does not say; then later regulars may be among them."},
                             "profile": {"tag": "judged", "reason": "A kind of casting read off the leads by the rules in scripts/reviews/cast.py.", "inputs": "leads"}})
        json.dump(doc, open(os.path.join(OUT, sid + ".json"), "w"), indent=2, ensure_ascii=False); brief[sid] = dict(pr, year=year, comedy=v["comedy"], list=v["list"])
    json.dump(dict(evidence={"tag": "judged", "reason": "Kinds of casting, no names. Inputs are in data/cast/<show>.json."}, kinds=dict(collections.Counter(x["first_lead"] for x in brief.values()).most_common()), shapes=dict(collections.Counter(str(x["shape"]) for x in brief.values()).most_common()), shows=brief),
              open(os.path.join(OUT, "profiles.json"), "w"), indent=1, ensure_ascii=False)
    print(len(brief), "shows built,", waiting, "wait for pages,", sum(not c for c, _ in cast.values()), "without a readable cast"); print(collections.Counter(x["shape"] for x in brief.values()))


if __name__ == "__main__": main()
