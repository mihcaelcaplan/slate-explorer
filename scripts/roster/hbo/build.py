"""One light record per scripted HBO / HBO Max original -> data/roster/hbo/<id>.json

  python3 scripts/roster/hbo/build.py                      shows first released in 2015 or later
  python3 scripts/roster/hbo/build.py --since 2005         also 2005-2014
  add --report to print what was found instead of writing

Everything comes from Wikipedia through the cached client in scripts/corpus/wiki.py. No text is written by hand or by a
model: premise_text is copied from the page with markup removed, or it is null.
Needs mwparserfromhell (see scripts/embed/requirements.txt).
"""
import argparse, collections, glob, json, os, re, unicodedata
import lists as L
from fetch import plain, template_at
from choices import STATUS, WORLD, SKIP, LEAD, LEAD_FIRST

ROOT = os.path.abspath(os.path.join(L.HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "data", "roster", "hbo")
LICENCE = "CC BY-SA 4.0, by the contributors to the Wikipedia page listed"
CHANGES = "Markup, links and footnotes removed. Wording unchanged."
HEAD = r"premise|plot|synopsis|overview|summary|story|storyline|plot summary|series overview|plot synopsis|premise and .*|plot and .*|setting"
ABOUT = r"\b(follow(?:s|ing|ed)?|cent(?:er|re)(?:s|ed|ing)|revolves|tells?|depict(?:s|ing)|chronicl(?:es|ing)|explor(?:es|ing)|focus(?:es|ed|ing|ses)?|set (?:in|at|on|during|within|around|against|\d+)|about|concerns|examines|portrays|takes place|dramati[sz]es|details|features|charts|traces|story of)\b"
NOT_ABOUT = r"\b(premiered|premieres?|renewed|cancel\w*|critic\w*|acclaim\w*|awards?|nominat\w*|Emmy|Golden Globe|filmed|filming|ordered|produced by|executive produc|rating|viewers|directed by|composed|released on|debut|reviews|co-production)\b"


CAST_AS = r"\bstar(?:s|ring)\b.*\bas\b.*(?:,| )(?:an?|the|who|two|three)\b"


def slug(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower().replace("'", "").replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def infobox(text):
    m = re.search(r"\{\{\s*Infobox (?:television|TV|reality|animanga)[^\n|}]*", text, re.I)
    return template_at(text, m.start()) if m else {}


def items(v):
    """A list-like infobox value as plain strings."""
    v = re.sub(r"\{\{\s*(?:plainlist|plain list|ubl|unbulleted list|hlist|flatlist|flat list|indented plainlist|idp|ublist|unbulletedlist)\s*\|", "\n", v or "", flags=re.I)
    v = re.sub(r"\{\{\s*(?:end\s*)?(?:plainlist|flatlist)\s*\}\}", "\n", v, flags=re.I)
    out = []
    for p in re.split(r"\n\s*\**|<br\s*/?>|\|(?![^\[]*\]\])|·|,", v):
        p = plain(p.replace("}}", "") if p.count("}}") > p.count("{{") else p).strip(" *|")
        if p and p.lower() not in [o.lower() for o in out] and "=" not in p: out.append(p)
    return out


def number(v):
    m = re.search(r"\d+", plain(v or ""))
    return int(m[0]) if m else None


def sentences(t):
    """Whole sentences, closing quotes included, not split at initials or titles."""
    out, start = [], 0
    for m in re.finditer(r"[.!?][\"”')]*\s+(?=[\"“('‘]?[A-Z0-9])", t):
        if m[0][0] == "." and re.search(r"(?:\b[A-Z]|\b(?:Dr|Mr|Mrs|Ms|St|Jr|Sr|vs|No|Inc|Lt|Sgt|Capt|Gen|Prof|Bros))$", t[start:m.start()]): continue
        out.append(t[start:m.end()].strip()); start = m.end()
    return out + ([t[start:].strip()] if t[start:].strip() else [])


def cut_blocks(t):
    """Drops infoboxes and other templates that stand on their own line, and tables, by matching their brackets."""
    out, i = "", 0
    while i < len(t):
        if t.startswith("{{", i) and (not out.strip() or out.endswith("\n")) or t.startswith("{|", i):
            depth, j = 0, i
            while j < len(t):
                two = t[j:j + 2]
                if two in ("{{", "{|"): depth += 1; j += 2
                elif two in ("}}", "|}") and not (two == "|}" and t[j:j + 3] == "|}}"): depth -= 1; j += 2
                else: j += 1
                if not depth: break
            i = j; continue
        out += t[i]; i += 1
    return out


def lead_of(text):
    """The text before the first heading, without the infobox and other blocks around it."""
    return plain(cut_blocks(re.split(r"^==[^=]", text, maxsplit=1, flags=re.M)[0]))


def premise(text, title):
    """(text, where it was found). A section if the page has one, else the lead sentences that say what the show is about."""
    body = {}
    parts = re.split(r"^==\s*([^=].*?)\s*==\s*$", text, flags=re.M)
    for h, b in zip(parts[1::2], parts[2::2]):
        if re.fullmatch(HEAD, plain(h).strip().lower()): body.setdefault(plain(h).strip(), b)
    if title in LEAD_FIRST: body = {}
    for want in ("premise", "synopsis", "plot", ""):
        for h, b in body.items():
            if not h.lower().startswith(want): continue
            b = re.sub(r"^\{\|.*?^\|\}", "", b, flags=re.S | re.M)
            if len(plain(b).split()) < 8:      # some sections are nothing but one block quote
                b = re.sub(r"\{\{\s*(?:block ?)?quote\s*\|(?:\s*text\s*=)?((?:[^{}|]|\[\[[^\]]*\]\])*)(?:\|[^{}]*(?:\[\[[^\]]*\]\])?[^{}]*)?\}\}", r"\1", b, flags=re.I)
            first = plain(re.split(r"^===+", b, maxsplit=1, flags=re.M)[0])
            if len(first.split()) >= 8: return first, f"section: {h}"
            if "episode list" in b.lower() or "series overview" in b.lower(): continue
            rest = plain(re.sub(r"^===+.*?===+\s*$", "", b, flags=re.M))
            if len(rest.split()) >= 12: return rest, f"section: {h}, all parts"
    s = sentences(lead_of(text))
    if title in LEAD: pick = [x for x in s if any(k in x for k in LEAD[title])]
    else: pick = [x for x in s if (re.search(ABOUT, x) or re.search(CAST_AS, x)) and not re.search(NOT_ABOUT, x, re.I)]
    return (" ".join(pick), "lead") if sum(len(x.split()) for x in pick) >= (6 if title in LEAD else 10) else (None, None)


def status(rec, text, title):
    """(status, status_kind, reason). Endings that are not plain on the page are settled in choices.py, with the sentence."""
    row, mini = rec["row"], "miniseries" in " ".join(rec["raw"]) or "Miniseries" in rec["section"]
    said = L.plain(row.get("status", ""))
    if rec["section"].startswith("Current"): return said or "current", "running", "listed under current programming"
    if title in STATUS:
        kind, key = STATUS[title]
        hit = next((x for x in sentences(plain(cut_blocks(text))) if key in x), None)
        if key and not hit: raise SystemExit(f"{title}: the status sentence is no longer on the page: {key}")
        return hit or kind, kind, "sentence on the page" if hit else "listed as a miniseries"
    if mini: return "miniseries, completed", "limited", "listed as a miniseries"
    for x in sentences(plain(cut_blocks(text))):
        if re.search(r"\b(?:HBO|Max|series|show|programme|it)\b.*\bcancel+ed\b", x) and not re.search(r"tour|before being cancel", x): return x, "cancelled", "sentence on the page"
    for x in sentences(plain(cut_blocks(text))):
        if re.search(r"(?:second|third|fourth|fifth) and final (?:season|series)|would (?:not go|conclude|end)\b|not return for|had concluded|(?:series|show) concluded on|also be the last|be the final season", x) and len(x.split()) < 60 and not re.search(r"received|scored|holds|soundtrack|rating", x): return x, "ended", "sentence on the page"
    return "ended", "ended", "listed as ended; the page does not say whether it was cancelled"


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--since", default="2015"); a.add_argument("--report", action="store_true")
    a = a.parse_args()
    keep, out = L.candidates(a.since)
    pages = L.wiki.pages([r["link"] for r in keep if r["link"] and "#" not in r["link"]])
    known = {}
    for f in glob.glob(os.path.join(ROOT, "data", "shows", "*.json")):
        d = json.load(open(f)); known[d["title"]] = d
    made, today = {}, None
    for rec in keep:
        t, page = rec["title"], pages.get(rec["link"])
        if t in SKIP: out.append({**rec, "why": SKIP[t]}); continue
        old = known.get(t) if known.get(t, {}).get("platform") in ("HBO", "HBO Max") else None
        id = old["id"] if old else slug(t)
        if id in made: id += "-" + rec["first"][:4]
        text = L.strip_refs(page["text"]) if page else ""
        box = infobox(text)
        genres = items(box.get("genre")); from_list = not genres
        if from_list: genres = [L.plain(rec["row"].get("genre", ""))] if L.plain(rec["row"].get("genre", "")) else []
        date = L.day(box.get("first_aired", "") or box.get("released", "") or "") or rec["first"]
        listed = L.day(rec["first"]) if len(rec["first"]) > 4 else None
        if date[:4] != rec["first"][:4]: date = listed or rec["first"]      # the page counts an earlier broadcaster
        count = " ".join(rec["row"].values())
        n_s, n_e = number(box.get("num_seasons") or box.get("num_series")), number(box.get("num_episodes"))
        m = re.search(r"(\d+) seasons?, (\d+) episodes?", count); e = re.search(r"(\d+) episodes?\b", count)
        st, kind, why = status(rec, text, t)
        n_s = n_s or (int(m[1]) if m else number(rec["row"].get("smallseasoncount") or rec["row"].get("seasoncount")))
        if n_s is None and kind == "limited": n_s = 1
        n_e = n_e or (int(m[2]) if m else int(e[1]) if e else None)
        words, where = premise(text, t) if page else (None, None)
        lst = "https://en.wikipedia.org/w/index.php?oldid=%d" % rec["list"]["revid"]
        url = "https://en.wikipedia.org/wiki/" + page["title"].replace(" ", "_") if page else None
        on = page["fetched"] if page else rec["list"]["fetched"]
        fl, fp = {"tag": "fact", "source": lst, "date": on}, {"tag": "fact", "source": url or lst, "date": on}
        if t in WORLD:
            by = next((x for x in sentences(plain(cut_blocks(text))) if WORLD[t][1] in x), None)
            if not by: raise SystemExit(f"{t}: the franchise sentence is no longer on the page: {WORLD[t][1]}")
        world = old["world"] if old else (WORLD.get(t) or (None,))[0]
        lang = rec["section"].split(" > ")[-1] if "Non-English" in rec["section"] else None
        ev = {"title": fl, "platform": fl, "list_section": fl, "first_release": fp if date != rec["first"] else fl,
              "seasons": fp if box.get("num_seasons") or box.get("num_series") else fl, "episodes": fp if box.get("num_episodes") else fl,
              "genres": fl if from_list else fp, "status": fp if why.startswith("sentence") else fl,
              "status_kind": {"tag": "judged", "source": url or lst, "reason": why},
              "world": {**fp, "reason": by} if t in WORLD else {"tag": "judged", "reason": "Carried over from data/shows." if old else "No franchise is recorded; shows adapted from a single book, play or film are not counted as a world."},
              "premise_text": fp if words else {**fp, "reason": "No page of its own on English Wikipedia." if not page else "The page has no usable premise."}}
        made[id] = {"id": id, "title": t, "platform": rec["platform"], "list_section": rec["section"], "animated": bool(re.search("animat", rec["section"] + " " + " ".join(genres), re.I)),
                    "non_english": bool(lang), "first_release": date[:7], "seasons": n_s, "episodes": n_e, "status": st, "status_kind": kind, "genres": genres,
                    "world": world, "wikipedia_url": url, "premise_text": words, "premise_from": where, "premise_words": len(words.split()) if words else 0,
                    "page": {"title": page["title"], "url": "https://en.wikipedia.org/w/index.php?oldid=%d" % page["revid"], "revid": page["revid"], "revised": page["timestamp"], "fetched": page["fetched"]} if page else None,
                    "licence": LICENCE if words else None, "changes": (CHANGES + (" Only the lead sentences that say what the show is about are kept, whole and in order." if where == "lead" else "")) if words else None,
                    "evidence": {**ev, "animated": fl, "non_english": fl}}
    if a.report: return made, out, pages
    os.makedirs(OUT, exist_ok=True)
    for id, r in made.items():
        with open(os.path.join(OUT, id + ".json"), "w") as f: f.write(json.dumps(r, indent=2, ensure_ascii=False) + "\n")
    for f in glob.glob(os.path.join(OUT, "*.json")):
        if os.path.basename(f)[:-5] not in made: print("not in this run, left alone:", os.path.basename(f))
    ex = [{"title": o["title"], "platform": o["platform"], "section": o["section"], "first": o["first"], "why": o["why"]} for o in out]
    with open(os.path.join(L.HERE, "excluded.json"), "w") as f: f.write(json.dumps(ex, indent=1, ensure_ascii=False) + "\n")
    print(len(made), "records,", len(ex), "list rows left out")
    return made, out, pages


if __name__ == "__main__":
    main()
