"""Which pulled pages count as premiere reviews, and their sentences. Reads only the ignored cache."""
import datetime as D, hashlib, json, os, re
import find as F, pull

OUTLET = {"au.variety.com": "variety.com"}
JUNK = re.compile(r"recaptcha|vendors that may|who's in it:|how many episodes we watched|writing has appeared|has been (?:playing|writing) .{0,30}since|cookie|newsletter|subscribe|sign up|privacy policy|terms of (?:use|service)|all rights reserved|©|affiliate|related:|read more|read next|click here|follow us|advertis|also read|see also|watch the trailer|stream(?:s|ing) (?:on|now)|premieres? (?:on )?(?:sunday|monday|tuesday|wednesday|thursday|friday|saturday|january|february|march|april|may|june|july|august|september|october|november|december)|new episodes|executive producers?:|cast:|is (?:a|the) .{0,40}(?:editor|writer|critic|reporter|freelance|contributor) (?:at|for|of|based|who)|find (?:him|her|them) on|follow (?:him|her|them)|on twitter|grade:|rating:|score:|courtesy|photo(?: credit)?:|^image|\bphoto by\b|this (?:article|story|review) (?:was|originally|is)", re.I)


def days(date, premiere):
    try: return (D.date.fromisoformat(date) - D.date.fromisoformat(premiere)).days
    except (TypeError, ValueError): return None


def reviews():
    """Every page read, with why it does or does not count."""
    found = json.load(open(os.path.join(F.CACHE, "found.json"))); out, seen = [], set()
    for x in json.load(open(os.path.join(F.CACHE, "log.json"))):
        if not x["got"]: continue
        d = json.load(open(os.path.join(F.CACHE, "pages", pull.key(x["url"]) + ".json"))); prem = found[x["show"]]["premiere"]
        date, basis = d["date"], "the page itself"
        if days(date, prem) is None and x.get("cited"): date, basis = x["cited"]["cited_date"], "the Wikipedia citation"
        gap, head = days(date, prem), (d["headline"] or x.get("cited", {}).get("title") or "")
        ep = re.search(r"episodes? (\d+)", head, re.I) or re.search(r"episodes?-(\d+)", x["url"], re.I)
        o = OUTLET.get(d["host"], d["host"])
        why = ("undated" if gap is None else "outside 30 days before to 31 after" if not -F.BEFORE <= gap <= F.AFTER
               else "a later episode only" if ep and int(ep[1]) > 1 else "finale piece" if re.search("finale", head, re.I)
               else "report from a premiere party" if "/scene/" in x["url"] else "several shows at once" if re.search(r"TV Time|Apple TV Plus Reviews", head) else "not in English" if d["host"].endswith(".br")
               else "not a review" if not re.search(r"review|premiere|recap", head + x["url"], re.I) and x["via"] == "wikipedia" and not re.search(r"/reviews?/|criticism", x["url"]) else None)
        if not why and (x["show"], o) in seen: why = "second piece from the same outlet"
        if not why: seen.add((x["show"], o))
        out.append(dict(show=x["show"], url=x["url"], outlet=o, critic=d["critic"] or x.get("cited", {}).get("critic"), date=date, date_from=basis, days=gap, headline=head, via=x["via"],
                        retrieved=d["retrieved"], paragraphs=d["paragraphs"], id=pull.key(x["url"]), why=why))
    return out


ABBR = r"(?:\b[A-Z]|\b(?:Dr|Mr|Mrs|Ms|St|Jr|Sr|vs|No|Lt|Sgt|Capt|Gen|Prof|Bros|etc))$"
def split(p):
    out, start = [], 0
    for m in re.finditer(r"[.!?…][\"”’')]*\s+(?=[\"“‘'(]?[A-Z0-9])", p):
        if m[0][0] == "." and re.search(ABBR, p[start:m.start()]): continue
        out.append(p[start:m.end()].strip()); start = m.end()
    return [s for s in out + [p[start:].strip()] if s]


sid = lambda r, s: r["id"] + ":" + hashlib.sha256(s.encode()).hexdigest()[:10]


def sentences(r):
    """[(paragraph number, sentence)] without page furniture; very short ones join the one before."""
    out = []
    for i, p in enumerate(r["paragraphs"]):
        if JUNK.search(p) and len(p.split()) < 45: continue
        for s in split(p):
            if len(s.split()) < 5 and out and out[-1][0] == i: out[-1] = (i, out[-1][1] + " " + s)
            elif len(s.split()) >= 5: out.append((i, s))
    return out


if __name__ == "__main__":
    import collections
    R = reviews(); print(collections.Counter(r["why"] or "counts" for r in R))
    for r in R:
        if r["why"]: print("  ", r["show"], r["outlet"], r["days"], r["why"], "|", r["headline"][:80])
    n = collections.Counter(r["show"] for r in R if not r["why"]); print(sorted(n.items())); print(sum(len(sentences(r)) for r in R if not r["why"]), "sentences")
