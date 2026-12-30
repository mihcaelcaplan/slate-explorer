"""Netflix originals that pool B missed -> new records in data/pool/netflix, plus without_page.json and skipped.json

Pool B takes pages with a television infobox. Wikipedia's own lists of Netflix originals also name shows that live on the page of
their manga, novel or film (Pluto), and a few whose page the word rules let slip. This reads those lists and adds what is missing.

  lists.py   the lists -> .cache/rows.json          build.py   compares with every pool and writes records

Same parser and same format as pool B (scripts/pool/b). Reads the 1 December 2026 dump only, never the live API.
"""
import collections, glob, json, os, re, sys, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(HERE, "..", "b")]
import build as B, parse as P, lookup

OUT, BY = os.path.join(ROOT, "data", "pool"), "scripts/pool/netflix"
LIST = "https://en.wikipedia.org/w/index.php?oldid={}"
SKIP = re.compile(r"Unscripted|Specials|Upcoming|Continuations|docu", re.I)
# Settled by hand, each with its reason. Titles as the lists give them.
HAND = {**dict.fromkeys(["Monster: The Jeffrey Dahmer Story", "Monsters: The Lyle and Erik Menendez Story", "Monster: The Ed Gein Story", "Monster: The Lizzie Borden Story"], "a season of the anthology already held as netflix/monster"),
        **dict.fromkeys(["The Last Dance", "Under Suspicion: Uncovering the Wesphael Case"], "a documentary"), "Borgen – Power & Glory": "a later season of a show first made elsewhere",
        **dict.fromkeys(["StoryBots: Laugh, Learn, Sing", "StoryBots: Answer Time", "Little Baby Bum: Music Time"], "preschool, as pool B leaves out")}
NO_STORY = {"Cunk on Cinema": "a performer", "Abla Fahita: Drama Queen": "a character", "Gudetama: An Eggcellent Adventure": "a character", "Ever After High": "a doll range", "We're Lalaloopsy": "a doll range", "Lego Bionicle: The Journey to One": "a toy range",
            "Lego Friends: The Power of Friendship": "a toy range", "Lego Elves: Secrets of Elvendale": "a toy range", "All Hail King Julien: Exiled": "a list of episodes", "Money Trap: The Karun Treasure": "a film it follows", "My Melody & Kuromi": None}
norm = lambda s: re.sub(r"\W+", " ", re.sub(r" \([^)]*\)$", "", s).lower()).strip()
js = lambda f: json.load(open(f))
url = lambda t: "https://en.wikipedia.org/wiki/" + t.replace(" ", "_")


def held():
    """{page title: pool id} and {plain title: [(pool id, year)]} for all pools and the roster, without what this script wrote."""
    page, title = {}, collections.defaultdict(list)
    for f in glob.glob(os.path.join(OUT, "[!_]*", "*.json")) + glob.glob(os.path.join(ROOT, "data", "roster", "*", "*.json")):
        d = js(f)
        if d.get("added_by") == BY: continue
        ref = ("roster/" if os.sep + "roster" + os.sep in f else "") + "/".join(f.split(os.sep)[-2:])[:-5]
        page[urllib.parse.unquote((d.get("wikipedia_url") or "").split("/wiki/")[-1]).replace("_", " ").split("#")[0]] = ref; title[norm(d["title"])].append((ref, (d.get("first_release") or "")[:4]))
    return page, title


def main():
    rows = js(os.path.join(HERE, ".cache", "rows.json")); have, titles = held(); lists = {r["list"]: r["list_revid"] for r in rows}
    rows = [r for r in rows if not SKIP.search(r["section"]) and re.search(r"\b(?:19|20)\d\d\b", r["premiere"])]
    for r in rows: r["date"] = min((d for d in P.dates(r["premiere"]) if d != "present"), default="9999"); r["title"] = re.sub(r"\s*\((?:seasons?|parts?) [\d–-]+\)$", "", r["title"])
    G = lookup.pages(sorted({r["link"].split("#")[0].strip() for r in rows if r["link"]})); why = {x["title"]: x["why"] for x in js(os.path.join(HERE, "..", "b", "excluded.json"))}
    recs, nopage, skipped, seen = [], [], [], {}; count = collections.Counter()
    brief = lambda r, **k: dict(title=r["title"], first_release=r["date"], genre=r["genre"] or None, seasons=r["run"] or None, language=r["tongue"], section=r["section"], **k)
    for r in sorted(rows, key=lambda r: r["date"]):
        kind = r["section"].split(" > ")[-1]; r["tongue"] = kind if r["section"].startswith("Non-English") and " > " in r["section"] and kind != "Other" else re.sub(r"^(?:All other|Selected).*", "", r["language"]) or None
        p = G.get(r["link"].split("#")[0].strip()) if r["link"] else None
        if p and p["title"] in have or any(y and abs(int(y) - int(r["date"][:4])) <= 1 for _, y in titles[norm(r["title"])]): count["held already"] += 1; continue
        if r["date"] > B.DUMPED: skipped.append(brief(r, why="first shown after the dump of 1 December 2026")); continue
        if r["title"] in HAND: skipped.append(brief(r, why=HAND[r["title"]])); continue
        if not p: nopage.append(brief(r, page=None)); continue
        x = why.get(p["title"], "")
        filed = re.match(r"Drama|Comedy|Animation|Non-English", r["section"]) and not re.search("Word Party", r["title"])       # the list files it as scripted, which counts for more than word rules
        if re.match(r"preschool|HBO|not released", x) or re.match("not scripted", x) and not filed: skipped.append(brief(r, why="pool B: " + x)); continue
        if NO_STORY.get(r["title"]): nopage.append(brief(r, page=p["title"], page_is_about=NO_STORY[r["title"]])); continue
        if p["title"] in seen: seen[p["title"]].setdefault("also_on_netflix", []).append(dict(title=r["title"], first_release=r["date"])); count["later version on the same page"] += 1; continue
        text = P.no_comments(p["text"]); tv = re.search(r"\{\{\s*Infobox (?:television|TV|TV series|television show)\s*(?=[\n|}])", text, re.I); form = P.form(P.lead(text)) or ""
        source = re.search(r"\b(?:manga|manhwa|webtoon|comics?|novels?|film|literary)\b(?!.*(?:adapt|based))", form, re.I)
        own = not source and (bool(tv) or bool(re.search(r"anime|animated|animation|television|\bTV\b|streaming|web series|\bseries\b(?! of)|miniseries", form, re.I)))
        if not own: tv = None
        s, e = re.search(r"(\d+) seasons?", r["run"]), re.search(r"(\d+) episodes", r["run"]); cats = "\n[[Category:Netflix original programming]]\n[[Category:2020s drama television series]]"
        box = lambda genre: "{{Infobox television\n| network = Netflix\n| first_aired = %s\n| genre = %s\n| num_seasons = %s\n| num_episodes = %s\n| language = %s\n}}\n" % (r["premiere"], genre, s[1] if s else "", e[1] if e else "", r["tongue"] or "")
        body = text if own else text[(re.search(r"(?m)^==[^=]", text) or re.search(r"\Z", text)).start():]          # a source page's lead is about the book, so it is not read
        got = B.read(dict(p, text=(text if tv else box(r["genre"]) + body) + cats))
        if (not got or got[0] != "keep") and (filed or "Co-prod" in r["section"] or "Non-English" in r["section"]):       # again with the list's row, marked as drama so that "sports" or "martial arts" is not taken for a contest
            again = B.read(dict(p, text=box("Drama") + re.sub(r"Category:[^\]]*(?:pre-?school|toddler)[^\]]*", "", body, flags=re.I) + cats))
            if again and again[0] == "keep": got, tv = again, None; got[1]["genres"] = [r["genre"]] if r["genre"] else []
        if not got or got[0] != "keep": skipped.append(brief(r, why="pool B's rules: " + (got[1]["why"] if got else "not a series page"))); continue
        rec = got[1]; ev = rec["evidence"]; src = LIST.format(lists[r["list"]]); L = lambda why: dict(tag="fact", source=src, date=B.TODAY, reason=why)
        rec["added_by"] = BY; rec["network"] = "netflix"; ev["added_by"] = dict(tag="calculated", method="Written by this script, not by scripts/pool/b.")
        ev["network"] = L(f"{r['list']}, section {r['section']}."); rec["lineage_categories"] = [c for c in rec["lineage_categories"] if c != "Netflix original programming"]
        co = "Co-productions" in r["section"]; rec["elsewhere_first"] = bool(co or rec["networks"] and not re.search("Netflix", rec["networks"][0])); ev["elsewhere_first"] = dict(tag="calculated", method="True when Wikipedia's list files it under co-productions, or the infobox names another network first.")
        if not tv:
            for k in ("networks", "first_release", "seasons", "episodes", "genres", "language", "running"): ev[k] = L("From the row for this show in Wikipedia's list; the page has no television infobox.")
            rec["running"] = r["list"] == "List of Netflix original programming"; ev["non_english"] = dict(tag="fact", reason="The list names no language.") if not r["tongue"] else ev["non_english"]; ev["running"]["reason"] = "Whether it stands in the list of current or of ended programming."
            if kind == "Anime" or r["section"].startswith("Animation"): rec["animated"] = True; ev["animated"] = L("The section of the list.")
            ev["last_release"] = dict(tag="fact", reason="Not stated in the list.")
        if r["section"].startswith("Non-English"): rec["non_english"] = True; ev["non_english"] = L("The section of the list.")
        if not own:
            rec["title"] = r["title"]; rec["id"] = B.slug(r["title"]); anchor = r["link"].split("#")[1].strip().replace(" ", "_") if "#" in r["link"] else urllib.parse.quote(r["title"].replace(" ", "_"))
            rec["wikipedia_url"] = url(p["title"]) + "#" + anchor; rec["short_description"] = None; rec["shares_page_with"] = p["title"]
            ev["title"] = L("The title in Wikipedia's list."); ev["shares_page_with"] = L("The show has no page of its own; the list links to this one."); ev["short_description"] = ev["format"] = dict(tag="fact", reason="The page's are about the source, so they are left out.")
            ev["wikipedia_url"] = dict(tag="fact", reason="The part after # keeps this record apart from others on the same page. It is a section of the page where the list links to one.")
            if rec["premise_text"]: ev["premise_text"]["reason"] = "Copied from the page of the source it is based on, so it tells the source's story, which the show may change."
            m = P.form(P.lead(P.no_comments(p["text"]))) or ""; mt = re.search(r"manga|manhwa|webtoon|novel|film|video game|comic|literary series|anthology|light novel|short stor", m, re.I)
            rec["_source"] = dict(kind="based_on", title=re.sub(r"\s*\([^)]*\)$", "", p["title"]), wikipedia_url=url(p["title"]), by=None, target_type=mt[0].lower() if mt else None, target_description=(re.search(r"\{\{\s*short description\s*\|\s*(?:1=)?([^|{}]+)", p["text"], re.I) or [None, None])[1], title_from=None,
                                  stated=r["link"], sentence=None, where=["list"], sourced=False, pool_id=None, target_is_show=False)
        seen[p["title"]] = rec; recs.append(rec); r["own"] = own; count["new, own page" if own else "new, on the page of its source"] += 1; rec["_form"] = form
    ids = {**{t: i for t, i in have.items()}, **{r["page"]["title"]: "netflix/" + r["id"] for r in recs if "shares_page_with" not in r}}; taken = {os.path.basename(i) for i in have.values()}
    for r in recs:
        while r["id"] in taken: r["id"] += "-" + r["first_release"][:4] if not r["id"].endswith(r["first_release"][:4]) else "-b"
        taken.add(r["id"])
    links = {B.up(x["link"]) for r in recs for x in r["lineage"] + r["related"] + r["inspired_by_unsourced"] if x["link"]}; D = lookup.pages(sorted(links))
    true = {t: (p["title"], (re.search(r"\{\{\s*short description\s*\|\s*(?:1=)?([^|{}]+)", p["text"], re.I) or [None, ""])[1].strip()) if p else None for t, p in D.items()}
    for r in recs:
        B.tidy_links(r, true, ids, [])
        for x in r["lineage"]: x["target_is_show"] = bool(x["pool_id"])
        if "_source" in r:
            x = r.pop("_source"); r["lineage"] = [x] + [y for y in r["lineage"] if y["wikipedia_url"] != x["wikipedia_url"]]; r["evidence"]["lineage"] = dict(tag="fact", source=r["evidence"]["title"]["source"], reason="The list links this show to the page of its source.")
            r["parent_named_in"] = [k for k in ("opening_text", "premise_text") if re.search(rf"\b{re.escape(P.norm(x['title']))}\b", P.norm(r[k] or ""))]
    for f in glob.glob(os.path.join(OUT, "netflix", "*.json")):
        if js(f).get("added_by") == BY: os.remove(f)
    for r in recs:
        form = r.pop("_form"); print(f"{r['id']:45}{r['first_release']:12}{'own ' if 'shares_page_with' not in r else 'src '}{r['premise_words']:4} {form[:50]!r} {[x['title'] for x in r['lineage']]}")
        open(os.path.join(OUT, "netflix", r["id"] + ".json"), "w").write(json.dumps(r, indent=2, ensure_ascii=False) + "\n")
    line = lambda xs, f: open(os.path.join(HERE, f), "w").write("[\n" + ",\n".join(json.dumps(x, ensure_ascii=False) for x in xs) + "\n]\n")
    line(nopage, "without_page.json"); line(skipped, "skipped.json"); print(count, len(recs), "records,", len(nopage), "without a page,", len(skipped), "skipped", collections.Counter(re.sub(":.*", "", x["why"]) for x in skipped))


if __name__ == "__main__": main()
