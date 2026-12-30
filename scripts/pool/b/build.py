"""One light record per scripted original of the streamers and UK broadcasters -> data/pool/<network>/<id>.json
Everything is copied from Wikipedia; nothing is written by hand or by a model. See README.md.

  scripts/pool/b/dump.sh               reads Wikipedia's bulk dump into .cache/dump (about 35 minutes, no API)
  python3 scripts/pool/b/build.py      writes records from what is there, using all processors. Works on part of the dump too
"""
import collections, glob, json, multiprocessing, os, re, subprocess, sys, tempfile, unicodedata
import parse as P

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "data", "pool"); DUMP = os.path.join(HERE, ".cache", "dump")
TODAY, DUMPED = "2026-12-30", "2026-12-01"
LICENCE = "CC BY-SA 4.0, by the contributors to the Wikipedia page listed"
CHANGES = "Markup, links and footnotes removed. Wording unchanged. Whole sentences, except where opening_parts says a sentence was cut short."
OURS = ["netflix", "amazon", "hulu", "disney-plus", "peacock", "paramount-plus", "bbc", "itv", "channel-4", "sky"]
NAME = [("roster", r"^HBO\b|^Max$|Apple TV"), ("hulu", r"\bHulu\b(?! Japan)"), ("disney-plus", r"Disney ?\+|Disney Plus|Hotstar"), ("netflix", r"\bNetflix"), ("amazon", r"\bAmazon|Prime Video|Freevee|IMDb TV"), ("peacock", r"\bPeacock\b"),
        ("paramount-plus", r"Paramount ?\+(?! with Showtime)|Paramount Plus|CBS All Access"), ("bbc", r"\bBBC(?!\s?America|\s?Canada|\s?Kids|\s?World)|\bCBBC\b|\bCBeebies\b"),
        ("itv", r"^(?!.*Bulgaria)(?:.*\bC?ITV\d?\b|.*Children's ITV|Thames Television|Granada Television|Yorkshire Television|Central (?:Independent )?Television|London Weekend Television|LWT$|Anglia Television)"),
        ("channel-4", r"^Channel (?:4|Four)\b|^E4\b|^More4|^Film4|^All 4$|^4seven"), ("sky", r"^Sky ?(?:One|1|Two|2|Three|3|Atlantic|Arts|Living|Comedy|Max|Crime|Witness|Mix|UK|Movies|Cinema|Channel|Kids|Showcase|Drama|Box Office)?$|^Sky (?:One|1|Atlantic|Arts|Living|Comedy|Max|Crime|Witness)\b")]
CAT = [("netflix", r"^Netflix (?:original|children|sitcoms|television|anime)|Television series by Netflix"), ("amazon", r"^Amazon (?:Prime Video|Freevee) (?:original|children)|Amazon Prime Video original programming"), ("hulu", r"^(?:FX on )?Hulu (?:original|children)"),
       ("disney-plus", r"^(?:Star \()?Disney\+\)? (?:Hotstar )?original"), ("peacock", r"^Peacock \(streaming service\) original"), ("paramount-plus", r"^(?:Paramount\+|CBS All Access) original"), ("bbc", r"^(?:BBC (?!America|Kids|Canada)|CBBC|CBeebies)"),
       ("itv", r"^ITV |^CITV"), ("channel-4", r"^Channel 4 |^E4 "), ("sky", r"^Sky (?:UK|Atlantic|One|1|television|sitcoms|original)")]
US = r"^(?:ABC$|American Broadcasting|NBC\b|CBS$|Fox\b|FXX?\b|The CW|The WB|UPN|AMC\b|USA|TNT\b|TBS\b|Showtime|Starz|Syfy|Sci[- ]?Fi|Lifetime|Cinemax|Comedy Central|MTV|VH1|Nick|Disney (?:Channel|XD|Junior)|The Disney Channel|Playhouse Disney|Toon Disney|Freeform|ABC Family|Bravo|A&E|History|Adult Swim|Cartoon Network|PBS|IFC|Sundance|BET|Pop\b|TV Land|TeenNick|Audience|Epix|MGM\+|YouTube|Facebook|Crackle|Hallmark|WGN|Spike|Paramount Network|BBC America|Tubi|The Roku|Roku|Quibi|Oxygen|Logo|OWN|First-run|.*[Ss]yndicat|National Geographic|Nat Geo|E!|truTV|CMT|Kids'? WB|Discovery|The Hub|Hub Network|Verizon|AT&T|Spectrum|Paramount\+ with Showtime|Universal Kids|go90|Fuse|Telemundo|Univision|HBO|Max$)"
SCRIPTED = r"sitcom|drama|dramed|comed|soap|animat|anime|science[- ]fiction|sci-?fi|fantasy|horror|western|crime|procedural|legal|medical|thriller|action|adventure|superhero|anthology|spy|espionage|mystery|sketch|teen|supernatural|satire|satiric|romance|romantic|musical|detective|family|period|histor|biograph|paranormal|noir|mockumentary|war|military|political|cartoon|puppet|telenovela|dystop|apocalyp|slapstick|farce|parody|spoof|suspense|slice of life|serial|fiction|gothic|psychological|erotic|surreal|martial arts|dark humou?r|black humou?r|whodunit"
UNSCRIPTED = r"\breality|game ?show|quiz|panel (?:show|game)|\btalk|chat ?show|news|documentar(?:y|ies)(?![- ]style)|docu-?series|docu-?reality|sports?\b(?! (?:comedy|drama))|award|infotainment|variety|competition|current affairs|religio|infomercial|makeover|cook(?:ing|ery)|dating|music (?:show|program|programme|television|video)|hidden camera|stand-?up|magazine|clip show|interstitial|educational(?! comedy)|improvis|lifestyle|court show|blooper|prank|human interest|(?<!time )(?<!time-)travel|unscripted|professional wrestling|telethon|factual|instruction|light entertainment|entertainment show|talent|property|gardening|antiques|nature|wildlife|consumer|\barts\b|discussion|popular science|food\b|automotive|motoring|true crime$|history (?:documentary|programme)|special$|live (?:event|show)|podcast"
WORK = r"\b(?:novels?|books?|novellas?|franchise|comics?|comic book|manga|manhwa|characters?|webtoon|web novel|video games?|light novels?|podcasts?|radio (?:\w+ )?(?:series|programme|program|show|sitcom|play|comedy|drama)|short story|stage (?:play|musical)|play|musical|visual novel|film series|duo|double act|toy line|memoir|trilogy|legend)\b"
KINCAT = re.compile(r"spin-?off|based on|remake|reboot|revived|revival|sequel|prequel|adapted|adaptation|crossover|franchise|universe", re.I)


def slug(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower().replace("'", "").replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def split_title(page):
    m = re.match(r"(.*?)\s*\(((?:[^()]*\b)?(?:TV|television|series|serial|sitcom|miniseries|show|soap opera|cartoon|program|programme|drama|anime|web series|British|American|BBC|ITV|Netflix|Channel 4|franchise|UK|comedy)\b[^()]*)\)$", page)
    if not m: return page, None
    y = re.search(r"\b(?:19|20)\d\d\b", m[2])
    return m[1], y[0] if y else None


def which(name, table): return next((k for k, p in table if re.search(p, name, re.I if table is NAME else 0)), None)


def read(page):
    """One page -> None (nothing to do with our networks), ('out', ...) or ('keep', record, notes)."""
    text = P.no_comments(page["text"]); cats = P.categories(text)
    bycat = list(dict.fromkeys(k for c in cats for k in [which(c, CAT)] if k))
    box = P.infobox(text); networks = P.plain_items(box.get("network") or box.get("channel") or "")
    byname = [which(n, NAME) for n in networks]
    if not bycat and not any(k and k != "roster" for k in byname): return None
    if re.search(r"(?:season|series) \d+\)?$|^List of|^Lists of", page["title"]) : return None
    paras = P.lead(text); ident = P.identity(paras); form = P.form(paras)
    genres = P.plain_items(box.get("genre")); g = " | ".join(genres); title, dis = split_title(page["title"]); catline = " | ".join(cats)
    sd = re.search(r"\{\{\s*short description\s*\|\s*(?:1=)?([^|{}]+)", text, re.I); sd = sd[1].strip() if sd else None
    if sd and sd.lower() == "none": sd = None
    first, last = P.dates(box.get("first_aired") or box.get("released") or box.get("first_run")), P.dates(box.get("last_aired"))
    fr, first_from = (min((d for d in first if d != "present"), default=None) if first else None), "infobox"
    if not fr:
        y = sorted(re.findall(r"\b((?:19|20)\d\d)\b[\w' -]* debuts", catline)); fr, first_from = (y[0] if y else None), "category"
    running = "present" in last; la, last_from = (max((d for d in last if d != "present"), default=None) if not running else None), "infobox"
    if not la and not running:
        y = sorted(re.findall(r"\b((?:19|20)\d\d)\b[\w' -]* endings", catline)); la, last_from = (y[-1] if y else None), "category"
        if not la and "released" in box and not box.get("last_aired"): la, last_from = max((d for d in P.dates(box["released"]) if d != "present"), default=None), "infobox"
    out = lambda why: ("out", dict(title=page["title"], networks=networks, first=fr, genres=genres, format=form, why=why))
    # whose is it
    how = None
    if byname and byname[0] == "roster": return out("HBO or Apple TV first: covered by data/roster")
    if byname and byname[0]: net = byname[0]
    elif networks and re.search(US, networks[0]) and [k for k in bycat if k not in ("bbc", "itv", "channel-4", "sky") or k in byname]:
        net = next((k for k in byname if k in bycat), bycat[0]); how = f"The infobox names {networks[0]} first; the page's categories file it as an original of this network. Kept because pool A does not hold it."
    elif networks and re.search(US, networks[0]): return out("pool A: first network in the infobox is a US channel")
    elif networks:
        listed = [k for k in byname if k and k != "roster"]
        both = [k for k in listed if k in bycat] or (bycat[:1] if bycat else [])
        if not both: return out("first shown on a network outside this list, and not filed as an original of ours")
        net = both[0]; how = f"The infobox names {networks[0]} first; the page's categories file it under this network too."
    else: net = bycat[0]; how = "Filed by Wikipedia category; the infobox does not name a network."
    # is it a scripted series
    head = f"{form or ''} | {g} | {sd or ''}"; series = r"\b(?:series|sitcom|serials?|soap|miniseries|programmes?|programs?|shows?|dramas|parts?|-part)\b|-part\b"
    film = r"\bfilms?\b|\bmovies?\b|\btelefilm\b|\b(?:television|TV) plays?\b|\bspecials?\b|\bblock\b|\bshort\b|\bstrand\b"
    if form and re.search(film, form, re.I) and not re.search(series, form, re.I): return out("a film, single play, special or programming block")
    if not form and sd and re.search(film, sd, re.I) and not re.search(series, sd, re.I): return out("a film, single play, special or programming block")
    if form and re.search(WORK, form, re.I) and not re.search(r"\b(?:television|TV|sitcom|serial|miniseries|streaming|soap|anime|animated|web series|programmes?|shows?|(?:drama|comedy|children's|crime|thriller|fantasy|sketch) (?:series|serial))\b", re.sub(r"radio (?:series|show|programme|play|sitcom|comedy|drama)|comic books?", "", form, flags=re.I), re.I): return out("the page is about a book, comic, game, person or franchise, with the show inside it")
    if form and re.search(r"\bpilot\b", form) or re.search(r"unsold|unaired (?:television )?pilot|pilots not picked up", catline + " " + (form or ""), re.I): return out("pilot that was not picked up")
    gs = [x for x in genres if re.search(SCRIPTED, x, re.I) and not re.search(UNSCRIPTED, x, re.I)]; gu = [x for x in genres if re.search(UNSCRIPTED, x, re.I)]
    kc = [c for c in cats if re.search(r"television (?:series|dramas?|comed(?:y|ies)|shows|programmes)|sitcoms|miniseries|soap operas|game shows|programs|anime", c)]
    cs = [c for c in kc if re.search(r"sitcom|drama|comed|soap opera|miniseries|animated|anime|science fiction|fantasy|horror|Western|crime|police|legal|medical|thriller|action|adventure|superhero|anthology|mystery|sketch|detective", c) and not re.search(UNSCRIPTED, c, re.I)]
    cu = [c for c in kc if re.search(r"reality|game shows|talk shows|news|documentary|variety|sports|quiz|court shows|dating|panel|cooking|competition|stand-up", c)]
    made_up = re.search(r"sketch|docudrama|mockumentary|sitcom|dramati[sz]|fictional|drama series|spoof|parody|satirical|comedy[- ]drama|scripted", head, re.I) and not re.search(r"panel|game show|quiz|talk show|chat show|stand-up|reality", head, re.I)
    sf = f"{form or ''} | {sd or ''}"
    gf = g + " | " + (form or "")
    gf = re.sub(r"true[- ]crime (?=drama|television series\b(?!.*document))", "crime ", gf, flags=re.I)
    taught = re.search(r"educational|instruction", gf + (sd or ""), re.I) and re.search(r"\b(?:mystery|fantasy|science fiction)\b", g, re.I) and not re.search("documentar", gf, re.I)       # stories made for schools
    plainly = taught or re.search(r"sitcom|\bdramas?\b(?![- ]documentary)|soap opera|\bthriller|mockumentary|news satire|sketch show|mock reality|pseudo-documentary", gf, re.I) and not re.search(r"(?<!pseudo-)(?<!mock )documentar|docu-?series|talk|chat|stand-?up|panel|game show|variety|(?<!mock )reality|quiz|hidden camera|true crime|music show|podcast|talent", gf, re.I)
    if not plainly:
        if gu and not made_up and (not gs or cu or re.search(UNSCRIPTED, sf, re.I)): return out("not scripted")
        if re.search(UNSCRIPTED, sf, re.I) and not made_up and not re.search(r"drama|sitcom|soap|serial|thriller|fiction|animat|anime", sf, re.I): return out("not scripted")
        if not gs and re.search(r"entertainment|popular science|science (?:show|programme)|documentary series|\bpresented by|\bhosted by", sf + " " + (ident.text if ident else ""), re.I) and not re.search(r"sitcom|drama|sketch|animat|puppet", sf, re.I): return out("not scripted")
        if re.search(r"nature documentary|\breality\b|current affairs|talk show|talent show|quiz|game show|panel (?:show|game)|cookery|cooking", g + " " + (form or ""), re.I) and not re.search(r"sitcom|\bdramas?\b|mockumentary|parody|spoof|fiction|sketch|soap|animat|anime", g + " " + (form or ""), re.I): return out("not scripted")
        if cu and not gs and not made_up: return out("not scripted")
    if not gs and not cs and not re.search(SCRIPTED, sf, re.I): return out("nothing on the page says that it is scripted")
    if re.search(r"\bpre-?school|\bnursery\b|\btoddlers?\b", head + catline, re.I): return out("preschool")
    if not fr: return out("no first broadcast date on the page")
    if fr > DUMPED and form and re.search(r"\bupcoming\b|\bforthcoming\b", form + " " + ident.text) or form and re.match(r"upcoming|forthcoming", form): return out("not released yet when the dump was made")
    if fr > TODAY[:len(fr)]: return out("not released yet")
    old = (la or ("9999" if running else fr)) < "1980"

    rev = f"https://en.wikipedia.org/w/index.php?oldid={page['revid']}"
    fact = lambda **k: dict(tag="fact", **k)            # the source of every fact is evidence["page"]
    me = dict(page=page["title"], title=title, names={P.norm(title), P.norm(P.text_of(box.get("show_name") or box.get("name") or title))}); log = []
    boxed, related = P.from_box(box, me)
    lin = boxed + P.from_lead(paras, me, log) + P.franchises(paras, me, log) + P.body_inspired(text, title, me, log)
    for y in [y for y in log if y["why"] == "only says 'of the same name'"]:
        log.remove(y); lin.append(dict(kind=y["kind"], title=None, link=None, target_type=(re.search(P.MEDIA, y["sentence"], re.I) or [None, ""])[1].lower() or None, stated="of the same name", sentence=y["sentence"], where="lead", sourced=False))
    linked = {}                                                    # a title in italics here may carry its link elsewhere in the lead or infobox
    for y in [y for q in paras for y in P.title_spans(q) if y[4]]:
        if y[3] and not P.is_self(y[2], y[3], me): linked.setdefault(P.norm(y[2]), y[3])
    for y in lin + related:
        if y["link"] and y["title"]: linked.setdefault(P.norm(y["title"]), y["link"])
    for y in lin:
        if y["title"] and not y["link"]: y["link"] = linked.get(P.norm(y["title"]))
    unsourced = [dict(title=t, link=l, sentence=y["sentence"]) for y in log if y["why"].startswith("inspired by") for t, l in y.get("titles", [])]
    for y in log: y.pop("titles", None)
    sec = P.premise_section(text); lp = P.lead_premise(paras)
    premise, pfrom = ("\n\n".join(p.text for p in sec[1]), f"section: {sec[0]}") if sec[1] else (lp, "lead" if lp else None)
    parts, op = P.opening(paras, sec, title); lang = P.plain_items(box.get("language") or ""); country = P.plain_items(box.get("country") or "")
    ns, ne = P.number(box.get("num_seasons") or box.get("num_series")), P.number(box.get("num_episodes"))
    rec = dict(id=slug(title) + (f"-{dis}" if dis else ""), title=title, network=net, networks=networks, elsewhere_first=bool(how and networks), first_release=fr, last_release=la, running=running, seasons=ns, episodes=ne, genres=genres, format=form, short_description=sd,
               country=country, language=lang, childrens=bool(re.search(r"children's|kids|CBBC|CITV", catline + head + " ".join(networks), re.I)), animated=bool(re.search(r"\banimated|\banime\b|stop[- ]motion", catline + head, re.I)),
               non_english=bool(lang) and not any("english" in x.lower() for x in lang), wikipedia_url="https://en.wikipedia.org/wiki/" + page["title"].replace(" ", "_"),
               premise_text=premise, premise_from=pfrom, premise_words=len(premise.split()) if premise else 0,
               opening_text=op, opening_parts=[dict(source=p["source"], words=len(p["text"].split()), cut=p["cut"]) for p in parts], opening_words=len(op.split()) if op else 0,
               opening_about=any(not i == 0 or not p["cut"] and re.search(P.ABOUT, p["text"], re.I) or p["source"] != "lead" for i, p in enumerate(parts)),
               opening_leaks=P.leaks(op), lineage=lin, inspired_by_unsourced=unsourced, related=related, lineage_categories=[c for c in cats if KINCAT.search(c)],
               page=dict(title=page["title"], url=rev, revid=page["revid"], revised=page["timestamp"], fetched=TODAY, dump=DUMPED), licence=LICENCE, changes=CHANGES)
    other = [n for n in networks if re.search(US, n)]
    if old: rec["ended_before_1980"] = True
    if other: rec["pool_overlap"] = other
    calc = lambda m: dict(tag="calculated", method=m)
    ev = {k: fact() for k in ("title", "wikipedia_url", "networks", "network", "seasons", "episodes", "genres", "running", "country", "language", "short_description")}
    if how: ev["network"] = fact(reason=how)
    ev["first_release"] = fact(**({} if first_from == "infobox" else {"reason": "Year only, from the page's 'debuts' category."}))
    ev["last_release"] = fact(**({} if last_from == "infobox" else {"reason": "Year only, from the page's 'endings' category."}))
    for k, v in (("seasons", ns), ("episodes", ne)):
        if v is None: ev[k]["reason"] = "Not stated in the infobox."
    ev["format"] = fact(reason="The words after 'is a' or 'was a' in the first sentence of the lead.")
    for k in ("childrens", "animated"): ev[k] = calc("A word in the page's own Wikipedia categories, genres, format or channel.")
    ev["elsewhere_first"] = calc("True when the infobox lists a network outside this pool before ours: a co-production, or a show that moved here.")
    ev["non_english"] = calc("True when the infobox names languages and English is not one of them.")
    ev["premise_text"] = fact(**({} if premise else {"reason": "The page has no premise section and no lead sentence that says what the show is about."}))
    ev["opening_text"] = fact(reason="Copied from the page; which sentences, and where the first is cut, is decided by the word rules in scripts/pool/b/parse.py.")
    for k in ("premise_from", "premise_words", "opening_parts", "opening_words", "opening_about", "opening_leaks"): ev[k] = calc("Recorded by scripts/pool/b while copying the text.")
    ev["lineage"] = fact(reason="Only links the infobox or lead states, or a footnoted 'inspired by' further down; each entry carries the words that state it.")
    ev["inspired_by_unsourced"] = fact(reason="The lead says 'inspired by' without a footnote, so it is kept out of lineage.")
    ev["related"] = fact(reason="Infobox 'related' and 'followed by': Wikipedia gives no direction, so these are not parents.")
    ev["lineage_categories"] = fact(reason="The page's own categories about where the show came from.")
    if old: ev["ended_before_1980"] = calc("Last (or only) broadcast date is before 1980. Kept as a possible parent.")
    if other: ev["pool_overlap"] = calc("US networks in the infobox, which pool A covers.")
    rec["evidence"] = {"page": dict(tag="fact", source=rev, date=TODAY, reason="The source of every field tagged fact, unless it names another."), **ev}
    return "keep", rec, [dict(show=page["title"], **x) for x in log]


def up(t): t = (t or "").split("#")[0].replace("_", " ").strip(); return t[:1].upper() + t[1:]


def resolve(wanted):
    """{linked title: (real page title, short description)} from the dump's own table of titles, following redirects."""
    f = os.path.join(HERE, ".cache", "names.json"); have = json.load(open(f)) if os.path.exists(f) else {}
    files = sorted(glob.glob(os.path.join(DUMP, "*.names.tsv")))
    if have.get("_files") != len(files): have = {"_files": len(files)}
    todo = {t for t in wanted if t and t not in have}
    if todo:
        got = {}
        look = todo
        for hop in range(3):
            hit = {}
            with multiprocessing.Pool(4, _want, (look,)) as pool:
                for r in pool.imap_unordered(_scan, files): hit.update(r)
            got.update(hit); look = {v[0] for v in hit.values() if v[0]} - set(got)
            if not look: break
        for t in todo:
            e, n = t, 0
            while e in got and got[e][0] and n < 4: e, n = got[e][0], n + 1
            have[t] = [e, got[e][1]] if e in got else None
        json.dump(have, open(f, "w"))
    return have


def _want(w): global WANT; WANT = w
def _scan(f):
    out = {}
    for l in open(f):
        a = l.rstrip("\n").split("\t")
        if a[0] in WANT: out[a[0]] = (up(a[1]) if len(a) > 1 else "", a[2] if len(a) > 2 else "")
    return out


WORKS = r"\b(novels?|novellas?|series|films?|movies?|sitcoms?|plays?|books?|comics?|comic strip|characters?|video games?|games?|franchise|programmes?|programs?|soap|shows?|podcasts?|operas?|musicals?|stor(?:y|ies)|manga|manhwa|webtoon|legends?|folklore|myth\w*|superhero\w*|supervillain|serials?|telenovela|memoirs?|poems?|poetry|trilogy|tetralogy|anthology|anime|sketch|universe|detective|miniseries|mini-series|dramas?|tragedy|comedy|guidebook|literature|column|biography|autobiography|diary|epic|fairy tale|fable|toys?|dolls?|cartoons?|written by|by [A-Z]\w*)\b"
PERSON = r"\b(?:empress|emperor|king|queen|president|prime minister|serial killer|criminal|murderer|spy|footballer|singer|activist)\b(?! by)|\((?:born|b\.|c\.|died|\d{3,4}\s*[–-])|\b(?:novelist|author|writer|playwright|journalist|comedian|actor|actress|cartoonist|poet|politician|screenwriter|writers)\b"
NOT_WORK = r"\b(?:city|town|country|county|village|borough|region|state|suburb|island|district|profession|occupation|genre|subgenre|channel|network|broadcaster|broadcasting|company|publisher|language|concept|type of|form of|branch of|street|building|newspaper|magazine|website|platform|organi[sz]ation|festival|award|agency|police force)\b"
BARE = r"(?:the |an? |his |her |their )?(?:\d{4} )?(?:[a-z][\w'-]* ?)+$|\d{4} [A-Z]?\w+(?: \w+)?$|.*\b(?:same|similar) (?:name|title)|.*\beponymous"


CREDIT = r"\b(?:original |an? )?(?:idea|concept|characters?|story|format|scripts?|creation)s? (?:\w+ )?(?:by|from|of)\b|\b(?:created|devised|conceived|originated) by\b"


def settle(x, page, desc, rec):
    """What a link in running text points at. Wikipedia's own short description of the target decides; nothing is guessed.
    Returns False when the target is not a work, a character or a life the show could come from."""
    desc = desc[:1].lower() + desc[1:] if desc else desc                    # "Novel by Ruth Rendell"
    s = x.get("sentence") or x["stated"]; t = x["title"]; same = re.search(r"\b(?:of|with|by) the same (?:\w+ )?(?:name|title)|\beponymous|\bsame-titled|\bsame[- ]named", s, re.I)
    if re.search(r"\b(?:appear\w*|seem\w*|thought|believed|rumou?red|said) to (?:be|have been) (?:\w+ )?(?:based|inspired)", s) and not re.match(r"\W*(?:The|This) (?:series|show|programme|drama|sitcom)", s): return False
    if x["where"] == "lead" and x["kind"] in ("based_on", "remake_of") and re.search(r"\b(?:with|unlike|like|against|than|as|to|rivalry) an? (?:\w+ )?adaptation of|\b(?:feature film|film|movie|stage|radio|American|US|U\.S\.) (?:adaptation|version|remake) of", s) and not re.search(r"^[^.]{0,60}\b(?:is|was) an?\b", s): return False
    if x["kind"] == "based_on" and (t is None or re.search(r"^(?:an? |the )?(?:original )?(?:idea|concept|characters?|format|story|stories|series|creation)s?(?: created)?(?: and (?:characters|stories))?$", t, re.I)) and re.search(CREDIT, x["stated"], re.I): return False
    at = s.find(x["stated"][:40]); before = s[:at] if at > 0 else ""
    if x["where"] == "lead" and re.search(r"\bwho (?:had |has |have |also |previously )[^,]*$|\bfirst adaptation\b", before + (s if "first adaptation" in s else "")): return False
    if desc and re.search(r"\b(?:platform|magazine|publisher|publishing|company|newspaper|website|channel|network|broadcaster|studio)s?\b(?! (?:series|by))", desc, re.I) and not re.search(r"\b(?:novel|film|series|miniseries|sitcom|play|book|character|comic|podcast|programme|show|webcomic)s?\b", desc):
        if x["kind"] != "based_on" or x["where"] != "lead": return False
        x["title"], x["link"] = rec["title"] if same else None, None; return True
    if x.get("target_type") == "short": x["target_type"] = None
    if t is None:
        if same: x["title"], x["title_from"] = rec["title"], "the page says 'of the same name'"
        return True
    if not x["link"]:                                       # words without a link
        if re.fullmatch(r"[^A-Z]+", t): x["title"] = None if x["kind"] == "based_on" else t; return x["kind"] == "based_on"
        return True
    if desc and re.search(PERSON, desc) and not re.search(r"\b(?:novels?|novella|films?|series|sitcom|serial|programme|program|play|books?|show|drama|soap|comics?|character|video game|miniseries|podcast|musical|opera|manga|telenovela|memoir|story|anime)\b(?! (?:writer|artist|creator|author|producer|director|actor|actress))", desc):
        life = re.search(r"\b(?:life|lives|true|real|biograph\w+|experiences?|crimes?|murders?|career|events|case|diaries|exploits|story|memoirs?)\b", x["stated"], re.I)
        if x["kind"] not in ("based_on", "inspired_by"): return False
        if page and up(x["link"]) != page and P.norm(t) != P.norm(page) and not P.norm(t) in P.norm(page): x["link"] = None; return True     # the work's title leads to its author's page
        poss = re.search(re.escape(t) + r"['’]", s)
        if same: x.update(title=rec["title"], title_from="the page says 'of the same name'", by=x.get("by") or [t]); x["link"] = None
        elif poss or not life and re.search(re.escape(t) + r" (?:\w+ ){0,3}(?:novels?|books?|stor|series|play)", s): x.update(title=None, by=x.get("by") or [t]); x["link"] = None
        elif life or not re.search(r"writer|author|novelist|playwright|journalist|poet|cartoonist|columnist|director|screenwriter", desc): x["target_type"] = "life of a person"
        elif x["where"] != "infobox": x.update(title=None, by=x.get("by") or [t]); x["link"] = None
        return True
    if re.match(BARE, t) and page:                          # "[[Beau Geste|1924 novel]]": the name is the linked page's
        if desc and re.search(WORKS, desc) or re.search(r"\((?:\w+ )*(?:novel|book|film|play|series|comics?|manga|musical|miniseries|video game|short story|TV series)\)", x["link"]):
            x["title"] = re.sub(r"\s*\([^)]*\)$", "", page); return True
        return False
    if re.match(BARE, t): x["title"], x["link"] = rec["title"] if same else None, None; return x["kind"] == "based_on"
    if x["kind"] in ("based_on", "inspired_by") and desc and re.search(r"^(?:\d{4}s? )?(?:\w+ )?(?:murder|killing|scandal|kidnapping|disappearance|manslaughter|terrorist|robbery|heist|hijacking|disaster|trial|historical event|battle|miscarriage)", desc): x["target_type"] = "real events"; return True
    if x["where"] != "infobox" and desc and re.search(NOT_WORK, desc, re.I) and not re.search(WORKS, desc): return False
    if x["kind"] == "parody_of" and re.match(r"parodies of|various|parodies television", x["stated"], re.I): return False
    if x["kind"] == "parody_of" and not (desc and re.search(WORKS, desc)): return False
    if x["where"] != "infobox" and desc and not re.search(WORKS, desc) and x["kind"] != "part_of_franchise" and not x.get("italic") and not re.search(r"\b(?:event|case|true|real|life|murder|scandal|history)\w*\b", x["stated"], re.I): return False
    return True


TV = r"\b(?:television|TV|sitcom|soap opera|telenovela|miniseries|web series|anime (?:television )?series|streaming)\b"


def other_pools():
    """{Wikipedia page url: record path} for data/roster and for pool A as it now stands on its branch."""
    got = {}
    for f in glob.glob(os.path.join(ROOT, "data", "roster", "*", "*.json")):
        u = json.load(open(f)).get("wikipedia_url")
        if u: got[u] = "roster/" + "/".join(f.split(os.sep)[-2:])[:-5]
    with tempfile.TemporaryDirectory() as d:
        a = subprocess.run(["git", "-C", ROOT, "archive", "origin/lane/pool-a", "data/pool"], capture_output=True)
        if a.returncode: print("pool A has no records yet"); return got
        subprocess.run(["tar", "-x", "-C", d], input=a.stdout, check=True)
        for f in glob.glob(os.path.join(d, "data", "pool", "*", "*.json")):
            r = json.load(open(f)); net = f.split(os.sep)[-2]
            if net not in OURS and net != "_targets" and r.get("wikipedia_url"): got.setdefault(r["wikipedia_url"], net + "/" + os.path.basename(f)[:-5])
    return got


def _pages(f):
    out = []
    for l in open(f):
        t = json.loads(l[:l.index(', "pageid"')] + "}")["title"]
        if t in WANT: out.append(json.loads(l))
    return out


def stub(page):
    """A thin record for a show that one of ours names as its parent and that no pool holds."""
    text = P.no_comments(page["text"]); box = P.infobox(text); paras = P.lead(text); form = P.form(paras); title, dis = split_title(page["title"])
    if not box: return None
    if form and re.search(WORK, form, re.I) and not re.search(TV + r"|\b(?:show|programme|program|serial|animated|cartoon)\b", form, re.I): return None
    if form and re.search(r"\b(?:film|movie)\b", form, re.I) and not re.search(r"\bseries\b|\bpart", form, re.I): return None
    d = P.dates(box.get("first_aired") or box.get("released") or box.get("first_run")); y = sorted(re.findall(r"\b((?:19|20)\d\d)\b[\w' -]* debuts", " | ".join(P.categories(text))))
    parts, op = P.opening(paras, P.premise_section(text), title); nets = P.plain_items(box.get("network") or box.get("channel") or "")
    rev = f"https://en.wikipedia.org/w/index.php?oldid={page['revid']}"; f = dict(tag="fact")
    return dict(id=slug(title) + (f"-{dis}" if dis else ""), title=title, network="_targets", networks=nets, first_release=min((x for x in d if x != "present"), default=y[0] if y else None), genres=P.plain_items(box.get("genre")), format=form,
                wikipedia_url="https://en.wikipedia.org/wiki/" + page["title"].replace(" ", "_"), opening_text=op, opening_parts=[dict(source=p["source"], words=len(p["text"].split()), cut=p["cut"]) for p in parts], opening_leaks=P.leaks(op), named_by=[],
                page=dict(title=page["title"], url=rev, revid=page["revid"], revised=page["timestamp"], fetched=TODAY, dump=DUMPED), licence=LICENCE, changes=CHANGES,
                evidence={"page": dict(tag="fact", source=rev, date=TODAY, reason="The source of every field tagged fact."), **{k: f for k in ("title", "networks", "first_release", "genres", "format", "wikipedia_url", "opening_text")},
                          "opening_parts": dict(tag="calculated", method="Recorded by scripts/pool/b while copying the text."), "opening_leaks": dict(tag="calculated", method="Word list in scripts/pool/b/parse.py."), "named_by": dict(tag="calculated", method="Records in this pool whose lineage names this show.")})


def tidy_links(rec, true, ids, dropped):
    """As in pool A: merge what infobox and lead both say, give every target its real page, drop links to the show itself."""
    url = lambda p: "https://en.wikipedia.org/wiki/" + p.replace(" ", "_") if p else None
    def target(x):
        t = up(x["link"])
        if not t: return None, None, False
        e = true.get(t); return (e[0], e[1] or None, True) if e else (None, None, False)
    done = {}
    for x in rec["lineage"]:
        page, desc, real = target(x)
        if page and page == rec["page"]["title"]: continue
        if not settle(x, page, desc, rec): dropped.append(dict(show=rec["page"]["title"], kind=x["kind"], why=f"creator credit, or the target is not a work: {x['title']} ({desc})", sentence=x.get("sentence") or x["stated"])); continue
        if not x["link"]: page = desc = None
        name = x["title"]; key = (x["kind"], page or P.norm(name or x["stated"]))
        same = next((k for k in done if k[0] == x["kind"] and (k == key or (name and P.norm(name) == P.norm(done[k]["title"] or "") and (not page or not done[k]["wikipedia_url"])))), None)
        if same:
            d = done[same]; d["where"] = sorted(set(d["where"]) | {x["where"]}); d["sourced"] = d["sourced"] or bool(x.get("sourced"))
            for a, b in (("sentence", x.get("sentence")), ("by", x.get("by")), ("target_type", x.get("target_type"))): d[a] = d[a] or b
            if page and not d["wikipedia_url"]: d.update(wikipedia_url=url(page), pool_id=ids.get(page), target_description=desc)
            continue
        done[key] = dict(kind=x["kind"], title=name, wikipedia_url=url(page), by=x.get("by"), target_type=x.get("target_type"), target_description=desc, title_from=x.get("title_from"), stated=x["stated"], sentence=x.get("sentence"), where=[x["where"]], sourced=bool(x.get("sourced")), pool_id=ids.get(page) if page else None)
    named = [d for d in done.values() if d["title"] and d["kind"] in ("based_on", "inspired_by")]
    rec["lineage"] = [d for d in done.values() if d["title"] or not named]      # "a novel by X" adds nothing once the novel is named
    for d in rec["lineage"]:
        if d["title"] == rec["title"] and not d["wikipedia_url"] and d["where"] == ["lead"]: d["title_from"] = d["title_from"] or "the page says 'of the same name'"
    for x in rec["inspired_by_unsourced"]:
        page, desc, real = target(x); x.pop("link", None); x["wikipedia_url"] = url(page); x["pool_id"] = ids.get(page) if page else None
    rel = []
    for x in rec["related"]:
        page, desc, real = target(x)
        if page and page == rec["page"]["title"]: continue
        rel.append(dict(title=x["title"], wikipedia_url=url(page), target_description=desc, note=x["note"], field=x["field"], stated=x["stated"], pool_id=ids.get(page) if page else None))
    rec["related"] = rel
    names = {P.norm(x["title"]) for x in rec["lineage"] if x["title"] and len(P.norm(x["title"])) > 2} - {P.norm(rec["title"])}
    says = lambda t: any(re.search(rf"\b{re.escape(n)}\b", P.norm(t or "")) for n in names)
    rec["parent_named_in"] = [k for k in ("opening_text", "premise_text") if says(rec[k])]
    rec["evidence"]["parent_named_in"] = dict(tag="calculated", method="A title from lineage appears in that text. Mask it before testing a parent finder.")


def work(f):
    got = []
    for l in open(f):
        try: got.append(read(json.loads(l)))
        except json.JSONDecodeError: pass
    return [x for x in got if x]


def main():
    files = sorted(glob.glob(os.path.join(DUMP, "*.tv.jsonl")), key=os.path.getsize, reverse=True)
    with multiprocessing.Pool(4) as pool: got = [x for l in pool.imap_unordered(work, files, chunksize=1) for x in l]
    roster = {json.load(open(f)).get("wikipedia_url"): f for f in glob.glob(os.path.join(ROOT, "data", "roster", "*", "*.json"))}
    recs, outs, logs = [], [x[1] for x in got if x[0] == "out"], []
    elsewhere = other_pools()
    for x in got:
        if x[0] != "keep": continue
        if x[1]["wikipedia_url"] in roster: outs.append(dict(title=x[1]["page"]["title"], networks=x[1]["networks"], first=x[1]["first_release"], why="already in data/roster")); continue
        if x[1]["elsewhere_first"] and re.search(US, x[1]["networks"][0]) and x[1]["wikipedia_url"] in elsewhere: outs.append(dict(title=x[1]["page"]["title"], networks=x[1]["networks"], first=x[1]["first_release"], why="US channel first, and pool A holds it")); continue
        recs.append(x[1]); logs += x[2]
    recs.sort(key=lambda r: (r["first_release"], r["page"]["title"])); used = set()
    for r in recs:                          # ids are unique across all our networks, not only within one folder
        if r["id"] in used and not r["id"].endswith(r["first_release"][:4]): r["id"] += "-" + r["first_release"][:4]
        while r["id"] in used: r["id"] += "-b"
        used.add(r["id"])
    true = resolve({up(x["link"]) for r in recs for x in r["lineage"] + r["related"] + r["inspired_by_unsourced"] if x["link"]})
    ids = {u.split("/wiki/")[1].replace("_", " "): v for u, v in elsewhere.items()}
    ids.update({r["page"]["title"]: f"{r['network']}/{r['id']}" for r in recs})
    for r in recs: tidy_links(r, true, ids, logs)
    # shows named as a parent that no pool holds get a stub, so a declared parent can always be found
    page_of = lambda x: x["wikipedia_url"].split("/wiki/")[1].replace("_", " ") if x["wikipedia_url"] else None
    missing = {page_of(x) for r in recs for x in r["lineage"] if x["wikipedia_url"] and not x["pool_id"]}
    with multiprocessing.Pool(4, _want, (missing,)) as pool: stubs = [z for l in pool.imap_unordered(_pages, files) for z in map(stub, l) if z]
    stubs.sort(key=lambda z: (z["first_release"] or "9", z["page"]["title"])); taken = set(); byurl = {}
    for z in stubs:
        while z["id"] in taken: z["id"] += "-" + (z["first_release"] or "b")[:4]
        taken.add(z["id"]); byurl[z["wikipedia_url"]] = z
    for r in recs:
        for x in r["lineage"]:
            z = byurl.get(x["wikipedia_url"])
            if z and not x["pool_id"]: x["pool_id"] = "_targets/" + z["id"]; z["named_by"].append(f"{r['network']}/{r['id']}")
            x["target_is_show"] = bool(x["pool_id"])
    # a source cannot have begun after the show; a prequel or a shared world can
    began = {f"{r['network']}/{r['id']}": r["first_release"] for r in recs}; began.update({"_targets/" + z["id"]: z["first_release"] or "" for z in stubs})
    for r in recs:
        for x in [x for x in r["lineage"] if x["pool_id"] and x["kind"] not in ("prequel_to", "same_universe_as", "part_of_franchise") and began.get(x["pool_id"], "")[:4] > r["first_release"][:4]]:
            r["lineage"].remove(x); logs.append(dict(show=r["page"]["title"], kind=x["kind"], why=f"the target began later: {x['title']} ({began[x['pool_id']][:4]})", sentence=x["sentence"] or x["stated"]))
            for z in stubs:
                if "_targets/" + z["id"] == x["pool_id"]: z["named_by"].remove(f"{r['network']}/{r['id']}")
    stubs = [z for z in stubs if z["named_by"]]
    keep = set()
    for r in recs:
        d = os.path.join(OUT, r["network"]); os.makedirs(d, exist_ok=True); f = os.path.join(d, r["id"] + ".json"); keep.add(f)
        with open(f, "w") as h: h.write(json.dumps(r, indent=2, ensure_ascii=False) + "\n")
    for z in stubs:
        d = os.path.join(OUT, "_targets"); os.makedirs(d, exist_ok=True); f = os.path.join(d, z["id"] + ".json"); keep.add(f)
        with open(f, "w") as h: h.write(json.dumps(z, indent=2, ensure_ascii=False) + "\n")
    for n in OURS + ["_targets"]:                                   # records this script wrote earlier under another name
        d = os.path.join(OUT, n)
        for f in os.listdir(d) if os.path.isdir(d) else []:
            if os.path.join(d, f) not in keep and not json.load(open(os.path.join(d, f))).get("added_by"): os.remove(os.path.join(d, f))     # records with added_by belong to another script (scripts/pool/netflix)
    line = lambda xs, f: open(os.path.join(HERE, f), "w").write("[\n" + ",\n".join(json.dumps(x, ensure_ascii=False) for x in xs) + "\n]\n")
    line(sorted(outs, key=lambda x: (x["why"], x["title"])), "excluded.json"); line(logs, "lineage_rejected.json")
    C = collections.Counter; n = len(recs) or 1; pc = lambda k: f"{100 * sum(bool(k(r)) for r in recs) / n:.0f}%"
    print(len(files), "dump files,", len(recs), "records", dict(C(r["network"] for r in recs)))
    print("decades", sorted(C(r["first_release"][:3] + "0s" for r in recs).items()))
    print("premise", pc(lambda r: r["premise_text"]), "opening", pc(lambda r: r["opening_text"]), "opening says what it is about", pc(lambda r: r["opening_about"]), "lineage", pc(lambda r: r["lineage"]), "related", pc(lambda r: r["related"]))
    show = [(r, x) for r in recs for x in r["lineage"] if x["target_is_show"]]
    print("links", sum(len(r["lineage"]) for r in recs), "| to a show", len(show), "from", len({r["id"] for r, _ in show}), "records", dict(C(x["kind"] for _, x in show)), "| target held by", dict(C("ours" if x["pool_id"].split("/")[0] in OURS else "roster" if x["pool_id"].startswith("roster") else "stub" if x["pool_id"].startswith("_") else "pool A" for _, x in show)), "| stubs", len(stubs), "| without a page", sum(not x["wikipedia_url"] for r in recs for x in r["lineage"]))
    print("lineage kinds", C(x["kind"] for r in recs for x in r["lineage"]).most_common()); print("left out", C(x["why"] for x in outs).most_common())


if __name__ == "__main__": main()
