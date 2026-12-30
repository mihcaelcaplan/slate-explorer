"""Every released scripted Apple TV original on Wikipedia's list page -> data/roster/apple/<id>.json

  python3 scripts/roster/apple/fetch.py              reads Wikipedia through scripts/roster/apple/.cache
  python3 scripts/roster/apple/fetch.py --refresh    asks Wikipedia again

Needs mwparserfromhell. Nothing is written by hand or by a model. See README.md for the rules.
"""
import argparse, collections, datetime, glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts", "corpus"))
import wiki, fetch as corpus            # the corpus reader and its text cleaner, so both datasets are cleaned alike
wiki.CACHE = os.path.join(HERE, ".cache")
LIST = "List of Apple TV original programming"
OUT = os.path.join(ROOT, "data", "roster", "apple")
LICENCE = "CC BY-SA 4.0, by the contributors to the Wikipedia pages listed"
CHANGES = "Markup, links and footnotes removed. Wording unchanged."
# Sections of the list page that hold scripted series for adults. Everything else is reported as excluded.
KEEP = {"Drama", "Comedy", "Non-English language scripted", "Co-productions", "Adult animation"}
MONTHS = {m: i + 1 for i, m in enumerate("January February March April May June July August September October November December".split())}
PREMISE = ["premise", "plot", "synopsis", "plot summary", "overview", "plot overview", "story", "summary", "premise and synopsis", "plot synopsis", "series overview", "setting", "background and premise"]
PLATFORM = r"\bApple(?: ?TV\+?| Inc\.?| Studios)?|\bstreaming\b|\b(?:tele)?series\b|\bminiseries\b|\btelevision\b|\bseasons?\b|\bepisodes?\b|\bstar(?:s|ring|red)?\b|\bcreated by\b|\bbased on\b"


def strip_refs(t):
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    return re.sub(r"<ref\b[^>]*/>|<ref\b[^>]*>.*?</ref>", "", t, flags=re.S | re.I)


def date(s):
    m = re.search(r"(January|February|March|April|May|June|July|August|September|October|November|December) (\d+), (\d{4})", s)
    return f"{m[3]}-{MONTHS[m[1]]:02d}-{int(m[2]):02d}" if m else None


def split_row(row):
    """Cells of one table row, keeping | inside links and templates."""
    cells, depth, now, i = [], 0, "", 0
    row = "\n" + row
    while i < len(row):
        two = row[i:i + 2]
        if two in ("{{", "[["): depth += 1; now += two; i += 2; continue
        if two in ("}}", "]]"): depth -= 1; now += two; i += 2; continue
        if not depth and (two in ("\n|", "\n!") or two == "||"):
            cells.append(now); now = ""; i += 2; continue
        now += row[i]; i += 1
    cells.append(now)
    return [c.strip() for c in cells[1:]]


def names(cell):
    """Text of a cell with sort keys resolved and list templates opened."""
    cell = re.sub(r"\{\{\s*(?:sort|ubl|abbr)\s*\|([^{}]*(?:\[\[[^\]]*\]\][^{}]*)*)\}\}", lambda m: (m[1].split("|", 1)[1] if m[0].lower().lstrip("{ ").startswith("sort") else re.sub(r"\|(?![^\[]*\]\])", ", ", m[1])), cell)
    return corpus.plain(re.sub(r"'{2,}", "", cell)).strip(" ,")


def rows(text):
    """(path of headings, column names, cells) for every row of every table on the list page."""
    path, head, out = [], [], []
    text = strip_refs(text)
    for block in re.split(r"(?m)^(?==+[^=].*=+\s*$)", text):
        m = re.match(r"(=+)\s*(.*?)\s*=+\s*\n", block)
        if m:
            lvl = len(m[1]) - 2; path = path[:lvl] + [m[2]]
        for table in re.findall(r"(?ms)^\{\|.*?^\|\}", block):
            waiting, head = False, []
            for raw in re.split(r"(?m)^\|-.*$", table):
                if "Awaiting release" in raw: waiting = True; continue
                if re.search(r"(?m)^!", raw): head = [names(re.sub(r"^!\s*", "", h)) for h in re.findall(r"(?m)^!.*$", raw)]; continue
                cells = split_row(raw)
                if len(cells) < 4 or not head: continue
                if "colspan=\"2\"" in raw:       # one date cell covering premiere and finale
                    k = next(i for i, c in enumerate(cells) if 'colspan="2"' in c); v = cells[k].split("|", 1)[1].strip(); cells[k:k + 1] = [v, v]
                out.append((list(path), waiting, dict(zip(head, cells))))
    return out


def infobox(text):
    i = re.search(r"\{\{\s*infobox television\b", text, re.I)
    return corpus.template_at(text, i.start()) if i else {}


def as_list(v):
    v = strip_refs(v or ""); v = re.sub(r"<br\s*/?>", "\n", v or "")
    m = re.match(r"\s*\{\{\s*(?:plainlist|unbulleted list|ubl|flatlist|hlist)\s*\|?(.*)\}\}\s*$", v, re.S | re.I)
    if m: v = m[1]
    items = re.split(r"\n\s*\*?|\|(?![^\[]*\]\])", v)
    return [x for x in (corpus.plain(re.sub(r"^\s*\*\s*", "", i)) for i in items) if x]


def lead_of(text):
    text = strip_refs(text); body = re.split(r"(?m)^==[^=]", text, maxsplit=1)[0]
    out, i, depth = "", 0, 0                                    # drop templates that stand before the first bold words
    m = re.search(r"(?m)^(?:\{\{[^{}\n]*\}\}\s*)?(?:The |''|\"|'''|A |An )?.{0,40}'''", re.sub(r"(?s)\{\{\s*infobox.*?\n\}\}", lambda z: "\n" * z[0].count("\n"), body, flags=re.I))
    body = re.sub(r"(?s)\{\{\s*infobox.*?\n\}\}", lambda z: "\n" * z[0].count("\n"), body, flags=re.I)
    return body[m.start():] if m else body


def paragraphs(raw):
    raw = re.sub(r"(?m)^\s*(?:\[\[(?:File|Image):.*\]\]|\{\{(?:main|see also|further|expand|more citations|unreferenced|long plot|plot|very long|clear|refimprove|update|multiple image|quote box)[^\n]*\}\})\s*$", "", raw, flags=re.I)
    return [re.sub(r"\s*\(\s*\)", "", p) for p in (corpus.plain(x) for x in re.split(r"\n\s*\n", raw)) if p]


def premise_section(text):
    text = strip_refs(text)
    heads = [(m.start(), m.end(), len(m[1]), m[2]) for m in re.finditer(r"(?m)^(=+)\s*(.*?)\s*=+\s*$", text)]
    for want in PREMISE:
        for k, (s, e, lvl, h) in enumerate(heads):
            if corpus.plain(h).lower() != want: continue
            end = next((x[0] for x in heads[k + 1:]), len(text))   # up to the next heading of any level: no per-season plots
            ps = paragraphs(text[e:end])
            ps = [p for p in ps if not re.match(r"[*#:;{|]", p)]
            if sum(len(p.split()) for p in ps) >= 5: return h, "\n\n".join(ps)
    return None, None


ABOUT = r"\b(follow(?:s|ing)|cent(?:er|re)s? (?:on|around)|tells? (?:the|a) (?:\w+ )?(?:story|tale)|revolves?|focus(?:es|ing)? on|involves?|examines?|chronicl(?:es|ing)|depict(?:s|ing)|explor(?:es|ing)|set (?:in|on|at|during)|takes? place|concerns?|dramatizes?|is about|story of|portrays?|details)\b|\bas (?:[A-Z][\w’' ]+, )?(?:an?|the) [^.]*?\b(?:who|whose|which)\b|\bas [A-Z][\w’' ]+, the [a-z]"
NOT = r"\b(premiered|renewed|cancel+ed|released|filming|nominat|award|critic|reviews?|ordered|announced|directed by|executive produc|debuted|consists of|reception|soundtrack|production|showrunner|ensemble)\b"


def premise_lead(text):
    sent = [s for p in paragraphs(lead_of(text)) for s in re.split(corpus.ABBR + r'(?<=[.!?])["”\')]*\s+(?=["“(]?[A-Z0-9])', p)]
    hit = [s for s in sent if re.search(ABOUT, s, re.I) and not re.search(NOT, s, re.I)]
    rest = [s for s in hit if s != (sent[0] if sent else None)]
    return " ".join(rest or hit) or None


def slug(t):
    t = t.lower().replace("&", "and").replace("'", "").replace("’", "")
    import unicodedata
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def cancelled(text):
    for s in re.split(r"(?<=[.])\s+", " ".join(paragraphs(re.sub(r"(?m)^\|.*$|^\{\{.*$", "", strip_refs(text))))):
        if re.search(r"\bcancel+(?:ed|ing|ation)\b", s, re.I) and re.search(r"\bseasons?\b|\bseries\b|\bshow\b", s, re.I) and re.search(r"Apple|it was|series (?:was|had been)|series.{0,60}cancel|show.{0,30}cancel|cancel+ed the (?:series|show)|after (?:one|two|three|four|a single) seasons?", s, re.I): return s
    return None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--offline", action="store_true", help="use only what is already in the cache"); a = ap.parse_args()
    today = datetime.date.today().isoformat()
    page = wiki.pages([LIST], a.refresh)[LIST]
    perma = lambda p: f"https://en.wikipedia.org/w/index.php?oldid={p['revid']}"
    known = {json.load(open(f))["title"]: os.path.basename(f)[:-5] for f in glob.glob(os.path.join(ROOT, "data/shows/*.json"))}
    worlds = {s: w["id"] for w in (json.load(open(f)) for f in glob.glob(os.path.join(ROOT, "data/worlds/*.json"))) for s in w["shows"]}
    take, out = [], collections.defaultdict(list)
    for path, waiting, r in rows(page["text"]):
        cell = r.get("Title", ""); title = names(cell); link = re.search(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]", cell)
        first = date(r.get("Premiere", ""))
        where = " / ".join(path)
        if path[0] not in ("Current programming", "Ended programming") or path[-1] not in KEEP or "Kids & family" in path or "Unscripted" in path:
            out[where].append(title); continue
        if waiting or not first or first > today: out[where + " / not released yet"].append(title); continue
        take.append(dict(title=title, link=link[1].strip() if link else None, first=first, path=path, row=r))
    got = wiki.pages([t["link"] for t in take if t["link"]], a.refresh)
    # Titles the list does not link: try the usual page names, and accept a page only if it calls itself an Apple TV series.
    bare = [t for t in take if not t["link"]]
    tries = {t["title"]: [f"{t['title']} (TV series)", f"{t['title']} ({t['first'][:4]} TV series)"] for t in bare}
    more = wiki.pages([x for l in tries.values() for x in l], a.refresh) if bare and not a.offline else {}
    for t in bare:
        for x in tries[t["title"]]:
            if more.get(x) and re.search(r"Apple TV", re.split(r"(?m)^==[^=]", more[x]["text"], maxsplit=1)[0]) and infobox(more[x]["text"]): t["link"] = x; got[x] = more[x]; break
    linked = {got[t["link"]]["title"]: known.get(t["title"]) or slug(t["title"]) for t in take if t["link"]}
    related = {}
    for t in take:
        box = infobox(got[t["link"]]["text"]) if t["link"] else {}
        rel = strip_refs(box.get("related", "")); related[t["title"]] = (corpus.plain(re.sub(r"'{2,}", "", rel)), [linked[x] for x in (m.strip().split("#")[0].replace("_", " ") for m in re.findall(r"\[\[([^\]|]+)", rel)) if x in linked])
    os.makedirs(OUT, exist_ok=True)
    index, seen = [], set()
    for t in take:
        r, p = t["row"], got.get(t["link"]) if t["link"] else None
        id = known.get(t["title"]) or slug(t["title"]); assert id not in seen, id; seen.add(id)
        box = infobox(p["text"]) if p else {}
        n = names(r.get("Seasons", "")); ns = re.search(r"(\d+) seasons?", n); ne = re.search(r"(\d+) episodes?", n)
        mini = "iniseries" in names(r.get("Notes", "")) + r.get("Notes", "") + r.get("Status", "") or 'name="miniseries"' in r.get("Notes", "") or (not ns and bool(ne))
        ended = t["path"][0] == "Ended programming"; c = cancelled(p["text"]) if p and ended and not mini else None
        status = names(r.get("Status", "")) if not ended else ("Miniseries, ended " if mini else "Ended ") + str(date(r.get("Finale", "")) or date(r.get("Premiere", "")))
        kind = "limited" if mini else "running" if not ended else "cancelled" if c else "ended"
        lf = dict(tag="fact", source=perma(page), date=page["fetched"]); pf = dict(tag="fact", source=perma(p), date=p["fetched"]) if p else None
        sec, prem = premise_section(p["text"]) if p else (None, None); lead = premise_lead(p["text"]) if p else None
        source = "section" if prem else "lead" if lead else None; text = prem or lead
        genres = as_list(box.get("genre")) if box else []
        rel, inside = related[t["title"]]
        fr = re.search(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]\](?:\s+(?:media|film))? franchise", re.split(r"(?m)^==[^=]", strip_refs(p["text"]), maxsplit=1)[0]) if p else None
        first_of = min([id] + inside, key=lambda x: next(y["first"] for y in take if (known.get(y["title"]) or slug(y["title"])) == x)) if inside else None
        world = worlds.get(id) or (first_of + "-world" if first_of else slug(fr[1]) if fr else None)
        cast = [c for c in (as_list(box.get("starring")) if box else []) if re.search(r"\b" + re.escape(c) + r"\b", text or "") or re.search(r"\([^)]*\b" + re.escape(c.split()[-1]) + r"\)", text or "")]
        rec = dict(id=id, title=t["title"], platform="Apple TV", first_release=t["first"][:7], premiere=t["first"], seasons=int(ns[1]) if ns else 1, episodes=int(ne[1]) if ne else None,
                   status=status, status_kind=kind, genres=genres or [names(r["Genre"])], list_genre=names(r["Genre"]), world=world, related=rel or None,
                   wikipedia_url="https://en.wikipedia.org/wiki/" + p["title"].replace(" ", "_") if p else None,
                   list_section=" / ".join(t["path"]), animated=t["path"][-1] == "Adult animation",
                   non_english=t["path"][-1].startswith("Non-English") or ("Partner" in r and names(r.get("Language", "")) != "English"))
        if "Partner" in r: rec["partner"] = names(r["Partner"])
        if "Language" in r: rec["language"] = names(r["Language"])
        rec.update(premise_text=text, premise_from=("lead" if source == "lead" else f"section: {sec}") if text else None, premise_words=len(text.split()) if text else 0, lead_premise_text=lead,
                   cast_names=cast, leaks=sorted({m[0].lower() for m in re.finditer(PLATFORM, text or "", re.I)}),
                   licence=LICENCE, changes=CHANGES,
                   pages=[dict(title=p["title"], url=perma(p), revid=p["revid"], revised=p["timestamp"], fetched=p["fetched"])] if p else [])
        ev = {k: dict(lf) for k in ("title", "platform", "first_release", "premiere", "animated", "non_english", "seasons", "episodes", "status", "list_genre", "list_section", "status_kind")}
        if "Partner" in r: ev["partner"] = dict(lf)
        if "Language" in r: ev["language"] = dict(lf)
        if mini and not ns: ev["seasons"]["reason"] = "The list gives episodes only; a miniseries is counted as one season."
        if c: ev["status_kind"] = dict(pf, reason="The show's page says: " + c[:300])
        elif kind == "ended": ev["status_kind"]["reason"] = "Listed as ended; its page has no sentence saying that it was cancelled. The list also calls a show ended after a year without renewal news."
        for k in ("premise_from", "premise_words"): ev[k] = dict(tag="calculated", method="Recorded by scripts/roster/apple/fetch.py while copying the text.")
        ev["genres"] = dict(pf) if genres else dict(lf)
        if rec["world"]: ev["world"] = dict(pf, reason="The page names the related show on this roster." if inside or worlds.get(id) else f"The page's lead calls it part of the {fr[1]} franchise.")
        if rel: ev["related"] = dict(pf)
        if p: ev["wikipedia_url"] = dict(pf)
        if text: ev["premise_text"] = dict(pf, reason="Copied from Wikipedia at the revision given. That is where the text came from, not a check that it is right.")
        if lead: ev["lead_premise_text"] = dict(pf, reason="Sentences of the lead picked by a word rule in scripts/roster/apple/fetch.py.")
        ev["cast_names"] = dict(tag="calculated", method="Names from the page's infobox cast list that appear in premise_text.")
        ev["leaks"] = dict(tag="calculated", method="Words in premise_text that name the platform or say that this is a TV show, found by a word list.")
        rec["evidence"] = ev
        json.dump(rec, open(os.path.join(OUT, id + ".json"), "w"), indent=2, ensure_ascii=False); open(os.path.join(OUT, id + ".json"), "a").write("\n")
        index.append(rec)
    for f in glob.glob(os.path.join(OUT, "*.json")):
        if os.path.basename(f)[:-5] not in seen: print("not on the list any more:", f)
    json.dump(dict(list_page=dict(title=LIST, url=perma(page), revid=page["revid"], fetched=page["fetched"]), excluded=out), open(os.path.join(HERE, "excluded.json"), "w"), indent=2, ensure_ascii=False)
    return index


if __name__ == "__main__":
    ix = main(); C = collections.Counter
    print(len(ix), "shows", C(r["status_kind"] for r in ix), C((r["premise_from"] or "none").split(":")[0] for r in ix))
    for r in ix: print(f"{r['id'][:34]:35}{r['first_release']} s{r['seasons']} e{r['episodes']} {r['status_kind']:9} {str(r['premise_from']):20} {r['premise_words']:4} {len((r['lead_premise_text'] or '').split()):4} {','.join(r['genres'])[:60]}")
