"""One light record per scripted series -> data/pool/<network>/<id>.json. Everything is copied from Wikipedia; see README.md.

  python3 scripts/pool/a/find.py       lists the pages under each network's category
  python3 scripts/pool/a/build.py --fetch     reads them (slow: Wikipedia lets us ask about once a minute)
  python3 scripts/pool/a/build.py             writes records from whatever is in the cache, using all processors
"""
import argparse, collections, json, multiprocessing, os, re, sys, unicodedata
import parse as P, wiki
from find import NETWORKS, deep

OUT = os.path.join(P.ROOT, "data", "pool")
TODAY = "2026-12-30"
LICENCE = "CC BY-SA 4.0, by the contributors to the Wikipedia page listed"
CHANGES = "Markup, links and footnotes removed. Wording unchanged. Whole sentences, except where opening_parts says a sentence was cut short."
MINE = {"nbc": r"^NBC$|^National Broadcasting", "abc": r"^ABC$|^American Broadcasting", "cbs": r"^CBS$", "fox": r"^Fox$|^Fox Broadcasting|^Fox Network", "the-cw": r"^The CW|^CW$", "fx": r"^FXX?$|^FX on Hulu|^FX Networks?",
        "amc": r"^AMC\b", "showtime": r"^Showtime|^Paramount\+ with Showtime", "starz": r"^Starz", "usa": r"^USA", "tnt": r"^TNT", "hbo": r"^HBO$"}
STREAM_UK = r"Netflix|Amazon|Prime Video|Apple TV|Disney\+|Peacock|^Paramount\+$|HBO Max|^Max$|Hulu|YouTube|Crackle|^BBC|^ITV|Channel 4|Channel 5|^Sky\b|Freevee|Tubi|Roku|Britbox|CBS All Access"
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
    title, dis = split_title(page["title"]); catline = " | ".join(cats)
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
    film = r"\b(?:television|TV|made-for-TV|made-for-television|cable|drama|comedy|biographical|animated|thriller|short) (?:film|movie)\b|\b(?:television|TV|Christmas|holiday|musical|variety|animated|Halloween|comedy|concert) special\b|\btelefilm\b|\bspecial\b|\bfilm\b|\bblock\b|\bmovie\b"
    if form and re.search(film, form, re.I) and not re.search(r"series|sitcom|serial|soap", form, re.I): return out("television film, special or programming block")
    if form and re.search(r"\bpilot\b", form) or re.search(r"unsold|unaired (?:television )?pilot|television pilots not picked up", catline + " " + (form or ""), re.I): return out("pilot that was not picked up")
    gs = [x for x in genres if re.search(SCRIPTED, x, re.I) and not re.search(UNSCRIPTED, x, re.I)]; gu = [x for x in genres if re.search(UNSCRIPTED, x, re.I)]
    kc = [c for c in cats if re.search(r"television series|sitcoms|television shows|miniseries|soap operas|game shows|programs", c)]
    cs = [c for c in kc if re.search(r"sitcom|drama|comedy|soap opera|miniseries|animated|science fiction|fantasy|horror|Western|crime|police|legal|medical|thriller|action|adventure|superhero|anthology|mystery|sketch", c) and not re.search(UNSCRIPTED, c, re.I)]
    cu = [c for c in kc if re.search(r"reality|game shows|talk shows|news|documentary|variety|sports|quiz|court shows|dating", c)]
    sketch = re.search(r"sketch|docudrama|mockumentary", head + catline, re.I)
    if gu and not sketch and (not gs or cu or (form and re.search(UNSCRIPTED, form, re.I))): return out("not scripted: " + ", ".join(gu))
    if not gs and form and re.search(UNSCRIPTED, form, re.I) and not sketch: return out("not scripted: " + form)
    if not gs and not cs and not (form and re.search(SCRIPTED, form, re.I)): return out("nothing on the page says it is scripted: " + (form or "no form stated"))
    if cu and not gs and not cs: return out("not scripted: " + cu[0])
    if not fr: return out("no first broadcast date on the page (often never aired)")
    if fr > TODAY: return out("not released yet")
    if (la or ("9999" if running else fr)) < "1980": return out("ended before 1980")
    networks = P.plain_items(box.get("network") or box.get("channel") or "")
    where = next((k for n in networks for k, pat in MINE.items() if re.search(pat, n, re.I) and k in nets), None)
    foreign = networks and re.search(STREAM_UK, networks[0], re.I) and not re.search(MINE["fx"], networks[0], re.I)
    if foreign and not where and "fx" not in nets: return out("pool B: first shown on " + networks[0])
    net = where or nets[0]
    if net == "hbo" and fr >= "2005": return out("already in data/roster/hbo (2005 on)")

    rev = f"https://en.wikipedia.org/w/index.php?oldid={page['revid']}"
    fact = lambda **k: dict(tag="fact", source=rev, date=page["fetched"], **k)
    me = dict(page=page["title"], names={P.norm(title), P.norm(P.text_of(box.get("show_name") or box.get("name") or title))})
    log = []
    boxed, related = P.from_box(box, me)
    lin = boxed + P.from_lead(paras, me, log) + P.franchises(paras, me, log)
    sec = P.premise_section(text)
    lp = P.lead_premise(paras)
    premise, pfrom = ("\n\n".join(p.text for p in sec[1]), f"section: {sec[0]}") if sec[1] else (lp, "lead" if lp else None)
    parts, op = P.opening(paras, sec, title)
    sd = re.search(r"\{\{\s*short description\s*\|\s*(?:1=)?([^|{}]+)", text, re.I)
    lang = P.plain_items(box.get("language") or "")
    ns, ne = P.number(box.get("num_seasons") or box.get("num_series")), P.number(box.get("num_episodes"))
    rec = dict(id=slug(title) + (f"-{dis}" if dis else ""), title=title, network=net, networks=networks, first_release=fr, last_release=la, running=running, seasons=ns, episodes=ne,
               genres=genres, format=form, childrens=bool(re.search(r"children's|preschool|kids", catline, re.I)), animated=bool(re.search(r"animated", catline + head, re.I)),
               non_english=bool(lang) and not any("english" in x.lower() for x in lang),
               wikipedia_url="https://en.wikipedia.org/wiki/" + page["title"].replace(" ", "_"),
               premise_text=premise, premise_from=pfrom, premise_words=len(premise.split()) if premise else 0,
               opening_text=op, opening_parts=[dict(source=p["source"], words=len(p["text"].split()), cut=p["cut"]) for p in parts], opening_words=len(op.split()) if op else 0,
               opening_about=any(not i == 0 or not p["cut"] and re.search(P.ABOUT, p["text"], re.I) or p["source"] != "lead" for i, p in enumerate(parts)),
               lineage=lin, related=related, lineage_categories=[c for c in cats if KINCAT.search(c)],
               page=dict(title=page["title"], url=rev, revid=page["revid"], revised=page["timestamp"], fetched=page["fetched"]), licence=LICENCE, changes=CHANGES)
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
    ev["non_english"] = calc("True when the infobox names languages and English is not one of them.")
    ev["premise_text"] = fact(**({} if premise else {"reason": "The page has no premise section and no lead sentence that says what the show is about."}))
    ev["opening_text"] = fact(reason="Copied from the page; which sentences, and where the first is cut, is decided by the word rules in scripts/pool/a/parse.py.")
    for k in ("premise_from", "premise_words", "opening_parts", "opening_words", "opening_about"): ev[k] = calc("Recorded by scripts/pool/a while copying the text.")
    ev["lineage"] = fact(reason="Only links the infobox or lead states; each entry carries the words that state it.")
    ev["related"] = fact(reason="Infobox 'related' and 'followed by': Wikipedia gives no direction, so these are not parents.")
    ev["lineage_categories"] = fact(reason="The page's own categories about where the show came from.")
    if rec.get("pool_overlap"): ev["pool_overlap"] = calc("Networks in the infobox that pool B covers.")
    rec["evidence"] = ev
    return "keep", rec, nets, log, page["title"]


def tidy_links(rec, true, ids):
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
            if page and not d["wikipedia_url"]: d["wikipedia_url"] = "https://en.wikipedia.org/wiki/" + page.replace(" ", "_"); d["pool_id"] = ids.get(page)
            continue
        done[key] = dict(kind=x["kind"], title=name, wikipedia_url="https://en.wikipedia.org/wiki/" + page.replace(" ", "_") if page else None, by=x.get("by"), target_type=x.get("target_type"),
                         stated=x["stated"], sentence=x.get("sentence"), where=[x["where"]], sourced=bool(x.get("sourced")), pool_id=ids.get(page) if page else None)
    rec["lineage"] = list(done.values())
    rel = []
    for x in rec["related"]:
        page = target(x)
        if page and page == rec["page"]["title"]: continue
        rel.append(dict(title=x["title"], wikipedia_url="https://en.wikipedia.org/wiki/" + page.replace(" ", "_") if page else None, note=x["note"], field=x["field"], stated=x["stated"], pool_id=ids.get(page) if page else None))
    rec["related"] = rel
    names = {P.norm(x["title"]) for x in rec["lineage"] if x["title"] and len(P.norm(x["title"])) > 2} - {P.norm(rec["title"])}
    says = lambda t: any(re.search(rf"\b{re.escape(n)}\b", P.norm(t or "")) for n in names)
    rec["parent_named_in"] = [k for k in ("opening_text", "premise_text") if says(rec[k])]
    rec["evidence"]["parent_named_in"] = dict(tag="calculated", method="A title from lineage appears in that text. Mask it before testing a parent finder.")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--fetch", action="store_true"); ap.add_argument("--resolve", action="store_true", help="ask Wikipedia where linked titles redirect"); a = ap.parse_args()
    c = wiki.db(); nets = collections.defaultdict(list)
    for n, cats in NETWORKS.items():
        for k in cats:
            if not a.fetch and not c.execute("select 1 from cat where name=?", ("deep:" + k,)).fetchone(): continue
            for t in deep(k, c):
                if n not in nets[t]: nets[t].append(n)
    want = [t for t in nets if not re.match(r"(List of|Lists of|Category:|\w+ season \d)|.*\bseason \d+$|.*\((?:film|character|soundtrack|album|season \d+|.*episode)\)$", t)]
    if a.fetch: wiki.fetch(want, c)
    jobs, seen = [], {}
    for t in want:
        p = wiki.page(t, c)
        if not p: continue
        if p["title"] in seen: seen[p["title"]][1].extend(n for n in nets[t] if n not in seen[p["title"]][1]); continue
        seen[p["title"]] = (p, list(nets[t])); jobs.append(seen[p["title"]])
    with multiprocessing.Pool() as pool: got = pool.map(read, jobs, chunksize=20)
    recs, outs, logs = [], [], []
    for g in got:
        if g[0] == "out": outs.append(dict(title=g[1], networks=g[2], why=g[3], first=g[4]))
        else: recs.append(g[1]); logs += [dict(show=g[4], **x) for x in g[3]]
    recs.sort(key=lambda r: (r["network"], r["first_release"], r["page"]["title"])); used = set()
    for r in recs:
        if (r["network"], r["id"]) in used and not r["id"].endswith(r["first_release"][:4]): r["id"] += "-" + r["first_release"][:4]
        while (r["network"], r["id"]) in used: r["id"] += "-b"
        used.add((r["network"], r["id"]))
    c.execute("create table if not exists redirect(asked text primary key, title text)")
    linked = {t[:1].upper() + t[1:] for r in recs for x in r["lineage"] + r["related"] if x["link"] for t in [x["link"].split("#")[0].strip()] if t}
    if a.resolve: resolve(sorted(linked), c)
    true = {k: v for k, v in c.execute("select asked,title from redirect") if v}
    ids = {r["page"]["title"]: f"{r['network']}/{r['id']}" for r in recs}
    for r in recs: tidy_links(r, true, ids)
    keep = set()
    for r in recs:
        d = os.path.join(OUT, r["network"]); os.makedirs(d, exist_ok=True); f = os.path.join(d, r["id"] + ".json"); keep.add(f)
        with open(f, "w") as h: h.write(json.dumps(r, indent=2, ensure_ascii=False) + "\n")
    for n in NETWORKS:                                             # records this script wrote earlier under another name
        d = os.path.join(OUT, n)
        for f in os.listdir(d) if os.path.isdir(d) else []:
            if os.path.join(d, f) not in keep: os.remove(os.path.join(d, f)); print("dropped", n, f)
    json.dump(sorted(outs, key=lambda x: (x["networks"][0], x["title"])), open(os.path.join(wiki.HERE, "excluded.json"), "w"), indent=1, ensure_ascii=False)
    json.dump(logs, open(os.path.join(wiki.HERE, "lineage_rejected.json"), "w"), indent=1, ensure_ascii=False)
    print(len(want), "titles,", len(jobs), "read,", len(recs), "records,", len(outs), "excluded;", len(linked) - len([1 for t in linked if t in true]), "link targets unresolved")


def resolve(titles, c):
    have = {r[0] for r in c.execute("select asked from redirect")}; todo = [t for t in titles if t not in have]
    for i in range(0, len(todo), 50):
        b = todo[i:i + 50]; d = wiki.call({"action": "query", "titles": "|".join(b), "redirects": 1})["query"]
        to = {m["from"]: m["to"] for m in d.get("normalized", []) + d.get("redirects", [])}; real = {p["title"] for p in d["pages"] if not p.get("missing")}
        for t in b:
            e, k = t, 0
            while e in to and k < 5: e, k = to[e], k + 1
            c.execute("insert or replace into redirect values(?,?)", (t, e if e in real else None))
        c.commit(); print(f"  resolved {i + len(b)}/{len(todo)}", flush=True)


if __name__ == "__main__": main()
