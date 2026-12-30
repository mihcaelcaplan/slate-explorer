"""Reads what a performer's Wikipedia page lists before a given year: films, series, main parts, and the page's own words for
what they do. Working life only. No request is made here."""
import re

STOP = re.compile(r"stage|theat|broadway|video ?game|music|audio|radio|podcast|award|nomination|director|producer|writer|commercial|advert|discograph|book|web|online|as (?:a )?(?:crew|host)|reference|note", re.I)
SECTION = re.compile(r"^==\s*(?:[^=\n]*filmography[^=\n]*|[^=\n]*credits[^=\n]*|[^=\n]*performances|acting[^=\n]*|screen[^=\n]*|film[^=\n]*|tv[^=\n]*|selected[^=\n]*(?:work|role)s?|works?|roles|television[^=\n]*)\s*==\s*$", re.M | re.I)
MAIN = re.compile(r"\b(?:main|lead(?:ing)?|regular|starring|star|title|titular)\s+(?:role|cast|character|part)|series regular|(?:^|\W)(?:main|regular)(?:\s*[;,(:]|\s*$)|co-?lead\b|\blead\b(?=\s*(?:$|;|,|\())", re.I | re.M)
LESS = re.compile(r"recurring|guest|cameo|minor|supporting role|voice", re.I)
WORK = ["comedian", "comic", "singer", "songwriter", "rapper", "musician", "dancer", "model", "filmmaker", "film director", "director", "screenwriter", "playwright", "writer", "producer", "television presenter", "presenter",
        "television personality", "internet personality", "wrestler", "professional wrestler", "footballer", "basketball player", "rugby", "athlete", "martial artist", "stuntman", "stunt performer", "magician", "poet", "journalist"]


def clean(t): return re.sub(r"<!--.*?-->", "", re.sub(r"<ref\b[^>]*/>|<ref\b[^>]*>.*?</ref>", "", t, flags=re.S | re.I), flags=re.S)
def intro(t): return re.split(r"^==[^=]", t, maxsplit=1, flags=re.M)[0]


def subpage(text, title):
    """The page a filmography was moved to, if the section only points there."""
    t = clean(text); m = re.search(r"\{\{\s*(?:main|see ?also|further|main ?article)\s*\|\s*([^}|]*(?:filmography|credits|performances|\bon (?:stage|screen)|roles)[^}|]*)", t, re.I)
    return m[1].strip() if m else None


def calling(text):
    """Words from a fixed list in the page's first 'is an American actor and ...' sentence. They are today's words."""
    m = re.search(r"\b(?:is|was) (?:an?|the)\b(.{0,400}?)(?:\.\s|\.$|\n|,? (?:who|known|best) )", re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", intro(clean(text))), re.S)
    if not m: return None
    s = m[1].lower(); hit = [w for w in WORK if re.search(rf"\b{w}\b", s)]
    return [w for w in hit if not any(w != o and w in o for o in hit)] + (["actor"] if re.search(r"\bact(?:or|ress)\b", s) else [])


def named(text, year, plain):
    out = []
    for m in re.finditer(r"''+\s*(.+?)\s*''+\s*\(((?:19|20)\d\d)(?:[–-](?:present|(?:19|20)?\d\d))?", intro(clean(text))):
        x = plain(m[1]).strip("' ")
        if int(m[2]) < year and x and len(x) < 80 and x not in [o["title"] for o in out]: out.append(dict(title=x, year=int(m[2])))
    return out


def rows(text, whole=False):
    """[(year, 'film' | 'tv' | None, main part? True/False/None)] from tables and lists of screen work, or None if the page has none."""
    t = clean(text); found = []; part = [t] if whole else []       # whole: the page is nothing but a list of work
    for m in () if whole else SECTION.finditer(t):
        if STOP.search(m[0]) and not re.search("filmography|film|televis|acting|credits", m[0], re.I): continue
        end = re.search(r"^==[^=]", t[m.end():], re.M); part.append(t[m.end():m.end() + end.start()] if end else t[m.end():])
    if not part and re.search(r"\{\|", t) and re.search(r"^===*\s*(?:film|television)", t, re.M | re.I):         # tables under a career section, or a page that is one long filmography
        part = [t[re.search(r"^===*\s*(?:film|television)", t, re.M | re.I).start():]]
    for p in part:
        kind = None; skip = False
        for block in re.split(r"(?m)^(?===)|^(?=\{\|)|^(?=;)|^(?='''[^'\n]+'''\s*$)", p):
            head = re.match(r"(?:=+\s*(.*?)\s*=+|;(.*)|'''(.*?)''')\s*\n", block); cap = re.search(r"^\|\+(.*)$", block, re.M)
            label = next((x for x in (head.groups() if head else ()) if x), None) or (cap[1] if cap else None)
            if label:
                f, v = re.search(r"film|movie|feature", label, re.I), re.search(r"televis|\btv\b|series|streaming", label, re.I)
                skip = bool(STOP.search(label)) and not (f or v) or bool(re.search(r"award|video ?game|director|producer", label, re.I)); kind = "film" if f and not v else "tv" if v and not f else None
            if skip: continue
            if block.lstrip().startswith("{|") or "\n{|" in block or "\n|-" in block:
                year, left, span = None, 0, 1
                for r in re.split(r"\n\s*\|-[^\n]*", block)[1:]:
                    cells = [c for c in re.split(r"\n\s*[|!]|\|\||!!", "\n" + r.strip()) if c.strip()]
                    if not cells: continue
                    if left > 0: left -= 1
                    else:
                        year = None
                        for c in cells[:2]:
                            y = re.search(r"\b((?:19|20)\d\d)\b", re.sub(r"''.*?''|\w+\s*=\s*\"?[^|\"]*\"?", "", c))
                            if y: year = int(y[1]); z = re.search(r"\d{4}\s*[–-]\s*(\d{2,4})\b", c); span = 1 + max(0, int(z[1][-2:]) - year % 100) if z else 1; s = re.search(r'rowspan\s*=\s*"?\s*(\d+)', c); left = int(s[1]) - 1 if s else 0; break
                    if year is None or not re.search(r"''|\[\[|\{\{", r): continue
                    k = kind or ("tv" if re.search(r"televis|\btv\b|series|episode|season", r, re.I) else "film")
                    note = "\n".join(re.sub(r"^[^|\[]*\|(?!\|)", "", c) for c in cells[2:]); n = re.search(r"(\d+) episodes", note)
                    big = True if MAIN.search(note) or (n and int(n[1]) >= 8 * span and not LESS.search(note)) else False if n or LESS.search(note) or re.search(r"episode|television film|tv movie|pilot", note, re.I) else None
                    found.append((year, k, big))
            else:
                for r in re.findall(r"^\s*\*+\s*(.+)$", block, re.M):
                    y = re.search(r"\(\s*[^()]*?\b((?:19|20)\d\d)\b", r) or re.match(r"\W*((?:19|20)\d\d)\b", r)
                    if not y or not re.search(r"''|\[\[", r): continue
                    k = kind or ("tv" if re.search(r"televis|\btv\b|series|episode|season", r, re.I) else "film"); found.append((int(y[1]), k, True if MAIN.search(r) else None))
    return found or None


def before(text, year, whole=False):
    """dict of counts for the years before the premiere, or None where the page lists no screen work."""
    r = rows(text, whole)
    if r is None: return None
    b = [x for x in r if x[0] < year]; tv = [x for x in b if x[1] == "tv"]; told = [x for x in tv if x[2] is not None]
    return dict(films=sum(x[1] == "film" for x in b), series=len(tv), main_parts_in_series=sum(x[2] is True for x in tv) if not tv or len(told) * 2 >= len(tv) or any(x[2] for x in tv) else None,
                first_year=min((x[0] for x in b), default=None))
