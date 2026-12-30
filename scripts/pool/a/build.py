"""One light record per scripted series -> data/pool/<network>/<id>.json. Everything is copied from Wikipedia; see README.md.

  bash scripts/pool/a/dump.sh          reads Wikipedia's bulk dump once (about half an hour), keeps the television pages in .cache
  python3 scripts/pool/a/build.py      writes the records from .cache, using all processors (about a minute)
"""
import collections, glob, gzip, io, json, multiprocessing, os, re, subprocess, tarfile, time, unicodedata
import parse as P

OUT = os.path.join(P.ROOT, "data", "pool")
DUMPS = os.path.join(P.HERE, ".cache", "dump")
TODAY, DUMP, FETCHED = "2026-12-30", "enwiki-20261201", "2026-12-30"
WORDS = r".*\b(?:programming|series|sitcoms|dramas|comedies|soap operas|programs|shows|Kids)(?: in the United States)?$"
LICENCE = "CC BY-SA 4.0, by the contributors to the Wikipedia page listed"
CHANGES = "Markup, links and footnotes removed. Wording unchanged. Whole sentences, except where opening_parts says a sentence was cut short."
MINE = {"nbc": r"^NBC$|^National Broadcasting", "abc": r"^ABC$|^American Broadcasting", "cbs": r"^CBS$", "fox": r"^Fox$|^Fox Broadcasting|^Fox Network", "the-cw": r"^The CW|^CW$", "fx": r"^FXX?$|^FX on Hulu|^FX Networks?",
        "amc": r"^AMC\b", "showtime": r"^Showtime|^Paramount\+ with Showtime", "starz": r"^Starz", "usa": r"^USA", "tnt": r"^TNT", "hbo": r"^HBO$",
        "the-wb": r"^(?:The )?WB\b(?!Z|-)|^Kids.? WB", "upn": r"^UPN", "syfy": r"^Syfy|^(?:The )?Sci[- ]?Fi\b(?!\.com)", "comedy-central": r"^Comedy Central(?! \(?(?:UK|Brazil|Africa|Latin))", "syndication": r"syndicat",
        "adult-swim": r"^Adult Swim|^Cartoon Network$", "bbc-america": r"^BBC America", "pbs": r"^PBS", "mtv": r"^MTV2?(?: \(U| and |$)", "cbc": r"^CBC\b(?! News)", "pop": r"^Pop(?: TV)?$|^TV ?Guide", "ifc": r"^IFC", "sundance-tv": r"^Sundance",
        "freeform": r"^Freeform|^(?:ABC|Fox) Family|^The Family Channel$", "lifetime": r"^Lifetime", "a-and-e": r"^A&E", "mgm-plus": r"^MGM\+|^Epix", "nickelodeon": r"^Nickelodeon(?! \(?(?:UK|In|Au|La|So))|^Nick at Nite", "disney-channel": r"^(?:The )?Disney Channel(?! \(?(?:In|Sp|It|Ge|Fr|UK|La|Br))"}
CATS = {"nbc": r"NBC (?!News|Sports|SN|[Rr]adio|Blue|Red)", "abc": r"American Broadcasting Company ", "cbs": r"CBS (?!News|Sports|[Rr]adio|Radio)", "fox": r"Fox Broadcasting Company ", "the-cw": r"The CW ", "fx": r"FXX? (?:Networks )?",
        "amc": r"AMC \(TV c", "showtime": r"Showtime \(TV n", "starz": r"Starz ", "usa": r"USA Network ", "tnt": r"TNT \(American", "hbo": r"HBO (?!\(|Max|Films|documentary|Sports|Shows)",
        "the-wb": r"The WB ", "upn": r"UPN ", "syfy": r"(?:Syfy|Sci[- ]Fi Channel) ", "comedy-central": r"Comedy Central (?!\(|Records)", "syndication": r"First-run syndicated (?!game)",
        "adult-swim": r"Adult Swim |Cartoon Network (?!\(|programming)", "bbc-america": r"BBC America ", "pbs": r"PBS (?!Digital|Kids Sprout|News)", "mtv": r"MTV2? (?!\()", "cbc": r"CBC (?:Television|Gem|Kids|animated) ", "pop": r"Pop \(American|TV Guide Network", "ifc": r"IFC \(American",
        "sundance-tv": r"Sundance TV ", "freeform": r"Freeform \(|(?:ABC Family|Fox Family Channel) |The Family Channel \(American", "lifetime": r"Lifetime \(TV", "a-and-e": r"A&E \(TV network", "mgm-plus": r"(?:MGM\+|Epix) ", "nickelodeon": r"(?:\d{4}s )?Nickelodeon (?!\(|Kids)|Nick at Nite ", "disney-channel": r"Disney Channel (?!\(|international)"}
# The first networks keep every show they already hold: the later ones only take shows none of the first ones has.
LATER = ("adult-swim", "bbc-america", "pbs", "mtv", "cbc", "pop", "ifc", "sundance-tv", "freeform", "lifetime", "a-and-e", "mgm-plus", "nickelodeon", "disney-channel")
STREAM_UK = r"Netflix|Amazon|Prime Video|Apple TV|Disney\+|Peacock|^Paramount\+$|HBO Max|^Max$|Hulu|YouTube|Crackle|^BBC(?! America)|^ITV|Channel 4|Channel 5|^Sky\b|Freevee|Tubi|Roku|Britbox|CBS All Access|Comedy Central UK"
# Read by hand: nothing in the page's genres or categories gives these away.
SKIP = {"Totally Pauly": "a host introducing music videos and interviewing celebrities", "MTV Spring Break": "annual event coverage", "The Grid (American TV series)": "a hosted weekly rundown of indie culture",
        "Ancient Mysteries": "documentary series", "My Ghost Story": "people telling their own supposed experiences", "Psychic Kids": "hosted paranormal documentary series", "Stage on Screen": "recorded stage productions and documentaries"}
SCRIPTED = r"sitcom|drama|comed|soap|animat|science[- ]fiction|sci-?fi|fantasy|horror|western|crime|procedural|legal|medical|thriller|action|adventure|superhero|anthology|spy|espionage|mystery|sketch|teen|supernatural|satire|romance|musical|detective|family|period|histor|biograph|paranormal|noir|mockumentary|war|military|political|cartoon|puppet|telenovela|dystop|apocalyp|slapstick|parody|suspense|slice of life|serial|fiction|gothic"
UNSCRIPTED = r"\breality|game show|quiz|panel show|talk|news|documentar(?!y[- ]style)|docu-?series|sports?\b|award|infotainment|variety|competition|current affairs|religio|infomercial|makeover|cooking|dating|music (?:show|program|television|video)|hidden camera|stand-?up|magazine|clip show|interstitial|educational(?! comedy)|improvis|lifestyle|court show|blooper|prank|human interest|travel|docu-?reality|unscripted|professional wrestling|telethon|factual|instruction"
KINCAT = re.compile(r"spin-?off|based on|remake|reboot|revived|revival|sequel|prequel|adapted|adaptation|crossover|franchise|universe", re.I)


def slug(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower().replace("'", "").replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def split_title(page):
    m = re.match(r"(.*?)\s*\(((?:[^()]*\b)?(?:TV|television|series|sitcom|miniseries|show|soap opera|cartoon|program|NBC|CBS|ABC|Fox|American|HBO|Showtime)\b[^()]*)\)$", page)
    if not m: return page, None
    y = re.search(r"\b(?:19|20)\d\d\b", m[2])
    return m[1], y[0] if y else None


def read(job):
    """One page -> ('keep', record, notes) or ('out', reason)."""
    page, nets = job
    text = P.no_comments(page["text"]); box = P.infobox(text)
    if not box: return "out", page["title"], nets, "no television series infobox (film, person, list, season or episode page)", None
    cats, paras = P.categories(text), P.lead(text)
    ident = P.identity(paras); form = P.form(paras); it = ident.text if ident else (paras[0].text if paras else "")
    genres = P.plain_items(box.get("genre")); g = " | ".join(genres)
    title, dis = split_title(page["title"])
    if it.startswith(title[:1].lower() + title[1:]): title = title[:1].lower() + title[1:]        # iCarly
    later = nets[0] in LATER; catline = ""; catline = " | ".join(cats)
    first, last = P.dates(box.get("first_aired") or box.get("released") or box.get("first_run")), P.dates(box.get("last_aired"))
    first_from = "infobox"
    fr = min((d for d in first if d != "present"), default=None) if first else None
    if not fr:
        y = sorted(re.findall(r"\b((?:19|20)\d\d)\b[\w' -]* debuts", catline)); fr, first_from = (y[0] if y else None), "category"
    la, last_from = (max((d for d in last if d != "present"), default=None) if "present" not in last else None), "infobox"
    running = "present" in last
    if not la and not running:
        y = sorted(re.findall(r"\b((?:19|20)\d\d)\b[\w' -]* endings", catline)); la, last_from = (y[-1] if y else None), "category"
        if not la and "released" in box and not box.get("last_aired"): la, last_from = max((d for d in P.dates(box["released"]) if d != "present"), default=None), "infobox"
    head = f"{form or ''} | {g}"
    out = lambda why: ("out", page["title"], nets, why, fr)
    if re.search(r"\([^()]*\b(?:film|movie|play|TV special)\)$", page["title"]): return out("television film, special or programming block")
    if form and re.match(r"(?:\w+ )?(?:set|group|collection|umbrella|shared universe|block|brand|banner|line)\b[^,]* (?:of|title|for)\b", form + " of"): return out("a group of shows or a brand, not one show")
    if re.search(r"Movie of the Week", page["title"]): return out("television film, special or programming block")
    film = r"\b(?:television|TV|made-for-TV|made-for-television|cable|drama|comedy|biographical|animated|thriller|short) (?:film|movie)\b|\b(?:television|TV|Christmas|holiday|musical|variety|animated|Halloween|comedy|concert) special\b|\btelefilm\b|\bspecials?\b|\bfilms?\b|\bblock\b|\bmovies?\b"
    if form and re.search(r"(?:television|TV|Christmas|Halloween|holiday) special\b", form, re.I): return out("television film, special or programming block")
    if form and re.search(film, form, re.I) and not re.search(r"series|sitcom|serial|soap", form, re.I): return out("television film, special or programming block")
    if form and re.search(r"\bpilot\b", form) or re.search(r"unsold|unaired (?:television )?pilot|television pilots not picked up", catline + " " + (form or ""), re.I): return out("pilot that was not picked up")
    if form and re.search(r"\b(?:book|novel|comic|comics|manga|magazine|video game|franchise|character|toys?|comedy troupe|band|play|album)s?\b", form, re.I) and not re.search(r"series|sitcom|television|program|show|soap|cartoon", form, re.I): return out("the page is about the source or a franchise, not the show: " + form)
    unscripted = lambda x: re.search(UNSCRIPTED, x, re.I) and not re.search(r"drama|sitcom|fiction|soap|mockumentary|^sports comedy", re.sub(r".*court show.*|.*non-fiction.*", "", x, flags=re.I), re.I)      # "Sports drama" is a drama
    gs = [x for x in genres if re.search(SCRIPTED, x, re.I) and not unscripted(x)]; gu = [x for x in genres if unscripted(x)]
    kc = [c for c in cats if re.search(r"television series|sitcoms|television shows|miniseries|soap operas|game shows|programs", c) and not re.search(r"\bfilms?\b|specials", c)]
    cs = [c for c in kc if re.search(r"sitcom|drama|comedy|soap opera|miniseries|animated|science fiction|fantasy|horror|Western|crime|police|legal|medical|thriller|action|adventure|superhero|anthology|mystery|sketch", c) and not re.search(UNSCRIPTED, c, re.I)]
    cu = [c for c in kc if re.search(r"reality|game shows|talk shows|news|documentary|variety|sports|quiz|court shows|dating", c) and "based on" not in c and not re.search("drama|comedy television", c)]
    sketch = re.search(r"sketch|docudrama|mockumentary", head + catline, re.I)
    if form and re.search(r"talk (?:show|and)|unscripted|\bdocumentary|docuseries|\breality\b|\bnews\b|game show|video clip|competition|panel show|storytelling (?:series|show|television)|\bhosted\b|country music|comedy and music show|educational program|stand-?up|quiz|court show|\bvariety\b|how-to|music video", form, re.I) and not re.search("sketch", form + g, re.I) and not re.search(r"animated.*parody|sitcom", form, re.I): return out("not scripted: " + form)
    if genres and all(re.fullmatch(r"true crime|legal|crime", x, re.I) for x in genres) and re.search("true crime", g, re.I) and not re.search(r"drama|anthology|scripted", f"{form} {catline}", re.I): return out("not scripted: " + g)
    vague = all(re.fullmatch(r"comedy|action|adventure|paranormal|satire|crime|mystery|horror|educat\w+|black comedy|dark humou?r|entertainment|family|music|docudrama|kids", x, re.I) for x in genres)
    told = [c for c in kc if re.search(r"drama|sitcom|miniseries|anthology|animated|sketch|soap|puppet|web series|science fiction", c)]
    if vague and not told and not re.search(r"drama|sitcom|sketch|animated|puppet|miniseries|scripted|satirical|parody|fantasy|fiction|adventure|soap|children", form or "", re.I):
        said = cu + [c for c in cats if re.search(r"paranormal television|reality|stand-up|hosted|documentary|talk show|non-fiction|clip show|music television|late-night", c) and "based on" not in c] + gu
        if said: return out("not scripted: " + said[0])
    if later:
        if page["title"] in SKIP: return out("not scripted: read by hand, " + SKIP[page["title"]])
        if "(franchise)" in page["title"] or form and re.search(r"\b(?:comic book|picture book|web manga|manga|book) series\b", form): return out("the page is about the source or a franchise, not the show: " + (form or page["title"]))
        real = [c for c in cats if re.search(r"documentary television series|reality television|programming blocks", c) and "based on" not in c]
        if real and not re.search(r"drama|sitcom|sketch|mockumentary|animated|soap|comedy television series", f"{form} {g} {catline}", re.I): return out("not scripted: " + real[0])
    if gu and not sketch and (not gs or cu or (form and re.search(UNSCRIPTED, form, re.I))): return out("not scripted: " + ", ".join(gu))
    if not gs and form and re.search(UNSCRIPTED, form, re.I) and not sketch and not re.search(r"sitcom|animated.*parody", form, re.I): return out("not scripted: " + form)
    kf = any(re.search(r"\bfilms\b", c) for c in cats)
    if kf and not kc and P.number(box.get("num_seasons")) is None and (P.number(box.get("num_episodes")) or 1) == 1: return out("television film, special or programming block")
    acted = later and not cu and P.premise_section(text)[1] and len(P.items(box.get("starring") or box.get("voices") or "")) >= 3      # a cast and a story, though no genre is given
    if not gs and not cs and not acted and not (form and re.search(r"(?<!documentary )(?:miniseries|limited series)", form)) and not (form and re.search(SCRIPTED, form, re.I)): return out("nothing on the page says it is scripted: " + (form or "no form stated"))
    if cu and not gs and not cs: return out("not scripted: " + cu[0])
    if not fr: return out("no first broadcast date on the page (often never aired)")
    if fr > TODAY: return out("not released yet")
    old = (la or ("9999" if running else fr)) < "1980"
    networks = P.plain_items(box.get("network") or box.get("channel") or "")
    where = next((k for n in networks for k, pat in MINE.items() if re.search(pat, n, re.I) and k in nets), None)
    foreign = networks and re.search(STREAM_UK, networks[0], re.I) and not re.search(MINE["fx"], networks[0], re.I)
    if foreign and not where and "fx" not in nets: return out("pool B: first shown on " + networks[0])
    net = where or nets[0]
    if net == "hbo" and fr >= "2005": return out("already in data/roster/hbo (2005 on)")

    drawn = re.search(r"animated|cartoon|stop motion", form or "", re.I) or any(re.search(r"\banimated\b.*\btelevision (?:series|shows)(?: debuts| endings)?$", c) and "based on" not in c for c in cats)
    if net == "adult-swim" and not re.search(r"Adult Swim|adult animated|adult animation", catline + head + " ".join(networks), re.I): return out("Cartoon Network, but not its adult programming")
    if net in ("nickelodeon", "disney-channel") and drawn and not re.search(r"live[- ]action", form or "", re.I): return out("animated; only live-action shows are taken from this channel")

    rev = f"https://en.wikipedia.org/w/index.php?oldid={page['revid']}"
    fact = lambda **k: dict(tag="fact", source=rev, date=page["fetched"], **k)
    me = dict(page=page["title"], title=title, names={P.norm(title), P.norm(P.text_of(box.get("show_name") or box.get("name") or title))} | ({P.norm(title.split(": ")[-1])} if ": " in title and len(title.split(": ")[-1].split()) > 1 else set()))
    log = []
    boxed, related = P.from_box(box, me)
    lin = boxed + P.from_lead(paras, me, log) + P.franchises(paras, me, log)
    linked = {}                                                    # a title in italics here may carry its link elsewhere in the lead or infobox
    for x in [y for p in paras for y in P.title_spans(p) if y[4]]:
        if x[3] and not P.is_self(x[2], x[3], me): linked.setdefault(P.norm(x[2]), x[3])
    for x in lin + related:
        if x["link"] and x["title"]: linked.setdefault(P.norm(x["title"]), x["link"])
    for x in lin:
        if x["title"] and not x["link"]: x["link"] = linked.get(P.norm(x["title"]))
    unsourced = [dict(title=t, link=l, sentence=x["sentence"]) for x in log if x["why"].startswith("inspired by") for t, l in x.get("titles", [])]
    for x in log: x.pop("titles", None)
    sec = P.premise_section(text)
    lp = P.lead_premise(paras)
    premise, pfrom = ("\n\n".join(p.text for p in sec[1]), f"section: {sec[0]}") if sec[1] else (lp, "lead" if lp else None)
    parts, op = P.opening(paras, sec, title)
    sd = re.search(r"\{\{\s*short description\s*\|\s*(?:1=)?([^|{}]+)", text, re.I)
    lang = P.plain_items(box.get("language") or "")
    ns, ne = P.number(box.get("num_seasons") or box.get("num_series")), P.number(box.get("num_episodes"))
    rec = dict(id=slug(title) + (f"-{dis}" if dis else ""), title=title, network=net, networks=networks, first_release=fr, last_release=la, running=running, seasons=ns, episodes=ne,
               genres=genres, format=form, childrens=bool(re.search(r"children's|preschool|kids", catline, re.I)) or net in ("nickelodeon", "disney-channel") and "Nick at Nite" not in catline, animated=bool(re.search(r"animated", catline + head, re.I)),
               non_english=bool(lang) and not any("english" in x.lower() for x in lang),
               wikipedia_url="https://en.wikipedia.org/wiki/" + page["title"].replace(" ", "_"),
               premise_text=premise, premise_from=pfrom, premise_words=len(premise.split()) if premise else 0,
               opening_text=op, opening_parts=[dict(source=p["source"], words=len(p["text"].split()), cut=p["cut"]) for p in parts], opening_words=len(op.split()) if op else 0,
               opening_about=any(not i == 0 or not p["cut"] and re.search(P.ABOUT, p["text"], re.I) or p["source"] != "lead" for i, p in enumerate(parts)),
               opening_leaks=P.leaks(op), lineage=lin, inspired_by_unsourced=unsourced, related=related, lineage_categories=[c for c in cats if KINCAT.search(c)],
               page=dict(title=page["title"], url=rev, revid=page["revid"], revised=page["timestamp"], fetched=page["fetched"], dump=DUMP), licence=LICENCE, changes=CHANGES)
    if foreign or any(re.search(STREAM_UK, n, re.I) for n in networks): rec["pool_overlap"] = [n for n in networks if re.search(STREAM_UK, n, re.I)]
    calc = lambda m: dict(tag="calculated", method=m)
    ev = {k: fact() for k in ("title", "wikipedia_url", "networks", "network", "seasons", "episodes", "genres", "running")}
    if not where: ev["network"] = fact(reason="Filed by Wikipedia category; the infobox does not name this network in a form we recognise.")
    ev["first_release"] = fact(**({} if first_from == "infobox" else {"reason": "Year only, from the page's 'debuts' category."}))
    ev["last_release"] = fact(**({} if last_from == "infobox" else {"reason": "Year only, from the page's 'endings' category."}))
    if ns is None: ev["seasons"]["reason"] = "Not stated in the infobox."
    if ne is None: ev["episodes"]["reason"] = "Not stated in the infobox."
    ev["format"] = fact(reason="The words after 'is a' or 'was a' in the first sentence of the lead.")
    for k in ("childrens", "animated"): ev[k] = calc("A word in the page's own Wikipedia categories, genres or format.")
    if net in ("nickelodeon", "disney-channel"): ev["childrens"] = calc("True because this is a children's channel; false for Nick at Nite.")
    ev["non_english"] = calc("True when the infobox names languages and English is not one of them.")
    ev["premise_text"] = fact(**({} if premise else {"reason": "The page has no premise section and no lead sentence that says what the show is about."}))
    ev["opening_text"] = fact(reason="Copied from the page; which sentences, and where the first is cut, is decided by the word rules in scripts/pool/a/parse.py.")
    for k in ("premise_from", "premise_words", "opening_parts", "opening_words", "opening_about", "opening_leaks"): ev[k] = calc("Recorded by scripts/pool/a while copying the text.")
    ev["lineage"] = fact(reason="Only links the infobox or lead states; each entry carries the words that state it.")
    ev["lineage"]["also"] = "target_is_show and pool_id are calculated: the target page has a television series infobox; it is in pool A, pool B or the roster."
    ev["related"] = fact(reason="Infobox 'related' and 'followed by': Wikipedia gives no direction, so these are not parents.")
    ev["inspired_by_unsourced"] = fact(reason="The lead says 'inspired by' without a footnote, so it is kept out of lineage.")
    ev["lineage_categories"] = fact(reason="The page's own categories about where the show came from.")
    if rec.get("pool_overlap"): ev["pool_overlap"] = calc("Networks in the infobox that pool B covers.")
    if networks and not any(re.search(p, networks[0], re.I) for p in MINE.values()):
        rec["first_network_elsewhere"] = networks[0]; ev["first_network_elsewhere"] = calc("The first network in the infobox is not one of pool A's; ours came later or shared it.")
    if old: rec["ended_before_1980"] = True; ev["ended_before_1980"] = calc("Kept only because another record names it, in lineage, in 'related' or as unsourced inspiration.")
    rec["evidence"] = ev
    return "keep", rec, nets, log, page["title"]


def tidy_links(rec, true, ids, shows):
    """Merge what infobox and lead both say, give every target its real page, drop links to the show itself."""
    def target(x):
        t = (x["link"] or "").split("#")[0].strip(); t = t[:1].upper() + t[1:]
        return true.get(t, t) if t else None
    done = {}
    for x in rec["lineage"]:
        page = target(x)
        if page and page == rec["page"]["title"]: continue
        name = x["title"]
        key = (x["kind"], page or P.norm(name or x["stated"]))
        same = next((k for k in done if k[0] == x["kind"] and (k == key or (name and P.norm(name) == P.norm(done[k]["title"] or "") and (not page or not done[k]["wikipedia_url"])))), None)
        if same:
            d = done[same]; d["where"] = sorted(set(d["where"]) | {x["where"]}); d["sourced"] = d["sourced"] or bool(x.get("sourced"))
            for a, b in (("sentence", x.get("sentence")), ("by", x.get("by")), ("target_type", x.get("target_type"))): d[a] = d[a] or b
            if page and not d["wikipedia_url"]: d["wikipedia_url"] = "https://en.wikipedia.org/wiki/" + page.replace(" ", "_"); d["pool_id"] = ids.get(page); d["target_is_show"] = page in shows
            continue
        done[key] = dict(kind=x["kind"], title=name, wikipedia_url="https://en.wikipedia.org/wiki/" + page.replace(" ", "_") if page else None, by=x.get("by"), target_type=x.get("target_type"),
                         stated=x["stated"], sentence=x.get("sentence"), where=[x["where"]], sourced=bool(x.get("sourced")), target_is_show=page in shows if page else None, pool_id=ids.get(page) if page else None)
    named = [d for d in done.values() if d["title"] and d["kind"] in ("based_on", "inspired_by")]
    rec["lineage"] = [d for d in done.values() if d["title"] or not named]      # "a novel by X" adds nothing once the novel is named
    rel = []
    for x in rec["related"]:
        page = target(x)
        if page and page == rec["page"]["title"]: continue
        rel.append(dict(title=x["title"], wikipedia_url="https://en.wikipedia.org/wiki/" + page.replace(" ", "_") if page else None, note=x["note"], field=x["field"], stated=x["stated"], pool_id=ids.get(page) if page else None))
    rec["related"] = rel
    for x in rec["inspired_by_unsourced"]:
        page = target(x); x.pop("link", None); x["wikipedia_url"] = "https://en.wikipedia.org/wiki/" + page.replace(" ", "_") if page else None; x["pool_id"] = ids.get(page) if page else None
    names = {P.norm(x["title"]) for x in rec["lineage"] if x["title"] and len(P.norm(x["title"])) > 2} - {P.norm(rec["title"])}
    says = lambda t: any(re.search(rf"\b{re.escape(n)}\b", P.norm(t or "")) for n in names)
    rec["parent_named_in"] = [k for k in ("opening_text", "premise_text") if says(rec[k])]
    rec["evidence"]["parent_named_in"] = dict(tag="calculated", method="A title from lineage appears in that text. Mask it before testing a parent finder.")


def networks_of(text):
    """Which of our networks a page belongs to: its own categories, or an American show whose infobox names the network first."""
    cats = P.categories(text)
    nets = [n for n, p in CATS.items() if any(re.match(p, c) and re.match(WORDS, c) and not re.search(r"\bradio\b", c) for c in cats)]
    nets = [n for n in nets if n not in LATER] or nets
    if not nets or nets[0] in LATER:                               # an American show of a first network that lacks the category
        named = P.plain_items(P.infobox(text).get("network")) if any(re.match(r"(?:\d{4}s? )?American (?!.*based on)", c) for c in cats) else None
        if named: nets = [n for n, p in MINE.items() if n not in LATER and re.search(p, named[0], re.I)] or nets
    if not nets and any(re.match(r"(?:\d{4}s? )?American (?!.*based on)", c) for c in cats):
        named = P.plain_items(P.infobox(text).get("network"))
        if named: nets = [n for n, p in MINE.items() if re.search(p, named[0], re.I)]
    return nets


def one_file(path):
    out = []
    for line in gzip.open(path, "rt"):
        d = json.loads(line)
        if re.search(r"^(?:Lists? of )|season \d+\b|\((?:film|character)\)$", d["title"]): continue
        if not re.search(r"\bNBC\b|National Broadcasting|\bABC\b|American Broadcasting|\bCBS\b|\bFox\b|\bCW\b|\bFXX?\b|\bAMC\b|Showtime|Starz|\bWB\b|\bUPN\b|Syfy|Sci[- ]?Fi Channel|Comedy Central|[Ss]yndicat|Adult Swim|Cartoon Network|BBC America|\bPBS\b|\bMTV|\bCBC\b|\bPop\b|TV Guide Network|\bIFC\b|Sundance|Freeform|Family Channel|ABC Family|Lifetime|A&E|Epix|MGM\+|Nickelodeon|Nick at Nite|Disney Channel|\bUSA\b|\bTNT\b|\bHBO\b", d["text"]): continue
        nets = networks_of(P.no_comments(d["text"]))
        if nets: out.append(read((dict(d, fetched=FETCHED), nets)))
    return out


def show_titles(path):
    """Every page with a television series infobox, whatever its network: tells whether a linked target is itself a show."""
    out = []
    for line in gzip.open(path, "rt"):
        t = json.loads(line[:line.index(', "revid"')] + "}")["title"]
        if not re.search(r"\((?:film|\d{4} film|franchise|comics?)\)$|season \d+", t): out.append(t)
    return out


def others():
    """{page title: id} for shows in data/roster and, when its branch is fetched, in pool B."""
    out = {}
    for f in glob.glob(os.path.join(P.ROOT, "data", "roster", "*", "*.json")):
        r = json.load(open(f)); u = r.get("wikipedia_url")
        if u: out[u.split("/wiki/")[-1].replace("_", " ")] = "roster/" + "/".join(f[:-5].split(os.sep)[-2:])
    git = lambda *a: subprocess.run(["git", "-C", P.ROOT, *a], capture_output=True)
    tar = git("archive", "origin/lane/pool-b", "data/pool").stdout
    if tar:
        for m in (t := tarfile.open(fileobj=io.BytesIO(tar))).getmembers():
            if not m.name.endswith(".json") or m.name.split("/")[2] in CATS or m.name.split("/")[2] == "_premiere": continue
            r = json.load(t.extractfile(m))
            if isinstance(r, dict) and r.get("wikipedia_url"): out[r["wikipedia_url"].split("/wiki/")[-1].replace("_", " ")] = m.name[10:-5] if "_targets" not in m.name else out.get(r["wikipedia_url"].split("/wiki/")[-1].replace("_", " "), m.name[10:-5])
    return out


def targets_of(rows):
    return {t[:1].upper() + t[1:] for r in rows for x in r["lineage"] + r["related"] + r["inspired_by_unsourced"] if x["link"] for t in [x["link"].split("#")[0].strip()] if t}


def one_redirect(job):
    """Where the linked titles really lead: {title: page or itself}; titles that do not exist stay out."""
    path, want = job; out = {}
    for line in gzip.open(path, "rt"):
        t, to = line.rstrip("\n").split("\t")
        if t in want: out[t] = to or t
    return out


def main():
    files = sorted(glob.glob(os.path.join(DUMPS, "*.tv.jsonl.gz"))); start = time.time()
    with multiprocessing.Pool() as pool:
        got = [g for l in pool.imap_unordered(one_file, sorted(files, key=os.path.getsize, reverse=True), chunksize=1) for g in l]
        recs, outs, logs = [], [], []
        for g in got:
            if g[0] == "out": outs.append(dict(title=g[1], networks=g[2], why=g[3], first=g[4]))
            else: recs.append(g[1]); logs += [dict(show=g[4], **x) for x in g[3]]
        shows = {t for l in pool.imap_unordered(show_titles, files) for t in l}
        linked = targets_of(recs); true = {}
        for d in pool.imap_unordered(one_redirect, [(f.replace(".tv.jsonl", ".redir.tsv"), linked) for f in files]): true.update(d)
    named = {true.get(t, t) for r in recs if not r.get("ended_before_1980") for x in r["lineage"] if x["link"] for t in [x["link"].split("#")[0].strip()] for t in [t[:1].upper() + t[1:]]}
    named |= {true.get(t, t) for r in recs if not r.get("ended_before_1980") for x in r["related"] + r["inspired_by_unsourced"] if x["link"] for t in [x["link"].split("#")[0].strip()] for t in [t[:1].upper() + t[1:]]}
    for r in [r for r in recs if r.get("ended_before_1980") and r["page"]["title"] not in named]: outs.append(dict(title=r["page"]["title"], networks=[r["network"]], why="ended before 1980 and no record names it", first=r["first_release"]))
    gone = {o["title"] for o in outs}; recs = [r for r in recs if r["page"]["title"] not in gone]; logs = [l for l in logs if l["show"] not in gone]
    elsewhere = others()
    for r in [r for r in recs if r["network"] in LATER and not elsewhere.get(r["page"]["title"], "_").startswith("_")]: outs.append(dict(title=r["page"]["title"], networks=[r["network"]], why="already in " + elsewhere[r["page"]["title"]], first=r["first_release"]))
    gone = {o["title"] for o in outs}; recs = [r for r in recs if r["page"]["title"] not in gone]; logs = [l for l in logs if l["show"] not in gone]
    held = {}                                                      # ids already published stay as they are: other lanes key files on them
    for n in CATS:
        for f in glob.glob(os.path.join(OUT, n, "*.json")): held[json.load(open(f))["page"]["title"]] = (n, os.path.basename(f)[:-5])
    recs.sort(key=lambda r: (r["network"], r["first_release"], r["page"]["title"])); used = {held[r["page"]["title"]] for r in recs if r["page"]["title"] in held}
    for r in recs:
        if r["page"]["title"] in held: r["network"], r["id"] = held[r["page"]["title"]]; continue
        if (r["network"], r["id"]) in used and not r["id"].endswith(r["first_release"][:4]): r["id"] += "-" + r["first_release"][:4]
        while (r["network"], r["id"]) in used: r["id"] += "-b"
        used.add((r["network"], r["id"]))
    began = {r["page"]["title"]: r["first_release"][:4] for r in recs}
    for r in recs:                                                 # "a sequel to X" where X began later: the page is telling its afterlife
        for x in list(r["lineage"]):
            t = (x["link"] or "").split("#")[0].strip(); t = t[:1].upper() + t[1:]; t = true.get(t, t)
            if x["kind"] not in ("same_universe_as", "part_of_franchise") and began.get(t, "0") > r["first_release"][:4] and t != r["page"]["title"]:
                r["lineage"].remove(x); logs.append(dict(show=r["page"]["title"], kind=x["kind"], why="the named show began later", sentence=x.get("sentence") or x["stated"]))
    ids = {**elsewhere, **{r["page"]["title"]: f"{r['network']}/{r['id']}" for r in recs}}; keep = set()
    for r in recs:
        tidy_links(r, true, ids, shows)
        d = os.path.join(OUT, r["network"]); os.makedirs(d, exist_ok=True); f = os.path.join(d, r["id"] + ".json"); keep.add(f)
        with open(f, "w") as h: h.write(json.dumps(r, indent=2, ensure_ascii=False) + "\n")
    for n in CATS:                                                 # records this script wrote earlier under another name
        d = os.path.join(OUT, n)
        for f in os.listdir(d) if os.path.isdir(d) else []:
            if os.path.join(d, f) not in keep: os.remove(os.path.join(d, f)); print("dropped", n, f)
    json.dump(sorted(outs, key=lambda x: (x["networks"][0], x["title"])), open(os.path.join(P.HERE, "excluded.json"), "w"), indent=1, ensure_ascii=False)
    json.dump(sorted(logs, key=lambda x: (x["show"], x["kind"])), open(os.path.join(P.HERE, "lineage_rejected.json"), "w"), indent=1, ensure_ascii=False)
    links = [x for r in recs for x in r["lineage"]]; show = [x for x in links if x["target_is_show"]]
    print(f"{len(links)} lineage links, {len(show)} to a show, {sum(bool(x['pool_id']) for x in show)} of those in a pool or the roster")
    print(f"{len(files)} of 71 dump files, {len(recs)} records, {len(outs)} excluded, {len(linked) - len(true)} linked titles without a page, {time.time() - start:.0f}s")


if __name__ == "__main__": main()
