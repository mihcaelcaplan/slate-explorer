"""Pages for the myth pool, from the Wikipedia dump of 1 December 2026. Nothing fetched is written into the repository.

  python fetch.py                 reads candidates.json, looks every title up in the dump, writes extracts to the work folder
The work folder (MYTHS_WORK, default scripts/myths/.cache/work) is ignored by git: Wikipedia's wording stays there. What goes
into data/myths is a writer's own summary plus the facts read off the page here: revision, tale-type codes and where they stood.
"""
import collections, json, os, re, sys, unicodedata
import mwparserfromhell as mw

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
WORK = os.environ.get("MYTHS_WORK", os.path.join(HERE, ".cache", "work"))
PER, PER_FOLK, TRY = 16, 34, 30          # stories wanted per tradition, and how many titles are looked up to find them
STORY = re.compile(r"plot|synops|story|stories|summary|narrative|legend|myth|tale|content|account|version|overview|birth|death|adventur|journey|creation|origin|descent|episode|exploits|life", re.I)
NOT_STORY = re.compile(r"reference|see also|external|notes|bibliograph|further|source|adaptation|popular culture|in culture|legacy|film|televis|music|etymolog|name|worship|cult\b|iconograph|scholar|interpret|analysis|reception|manuscript|edition|translation|citation|footnote|gallery|modern|media|literature|art\b|depiction|festival|temple", re.I)
ATU = re.compile(r"\b(?:ATU|AaTh|AT|Aarne[–-]Thompson(?:[–-]Uther)?(?: Index)?(?: tale)?(?: type)?|tale type|type)\s*(?:ATU|AaTh|AT)?\s*(?:number |no\. )?(\d{1,4}[A-Z]?\*{0,2})\b")
MOTIF = re.compile(r"\b[Mm]otif(?:s| number| no\.)?\s+([A-Z]\d{1,4}(?:\.\d+)*)\b")


def slug(t):
    t = unicodedata.normalize("NFKD", t.replace("ʻ", "").replace("ʼ", "").replace("ǀ", "").replace("ǁ", "").replace("ǃ", "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"\([^)]*\)", "", t)).strip("-")


def clean(code):
    for t in code.filter_templates(recursive=True):
        n = str(t.name).strip().lower()
        try:
            if n in ("lang", "transliteration", "transl") and len(t.params) >= 2: code.replace(t, str(t.params[1].value))
            elif n in ("langx", "lang-en") or n.startswith("lang-"): code.replace(t, str(t.params[-1].value) if t.params else "")
            elif n in ("nihongo",) and t.params: code.replace(t, str(t.params[0].value))
            elif n in ("convert",) and len(t.params) >= 2: code.replace(t, f"{t.params[0].value} {t.params[1].value}")
        except ValueError: pass
    for t in code.filter_tags(recursive=True):
        try:
            if str(t.tag).lower() in ("ref", "gallery", "table", "imagemap", "timeline"): code.remove(t)
        except ValueError: pass
    x = code.strip_code(normalize=True, collapse=True)
    x = re.sub(r"\[\[(?:File|Image|Category):[^\]]*\]\]", "", x); x = re.sub(r"^(?:thumb|right|left|upright)[^\n]*\|", "", x, flags=re.M)
    return re.sub(r"\n{2,}", "\n", re.sub(r"[ \t]+", " ", x)).strip()


def cut(t, n):
    w = t.split(" ")
    if len(w) <= n: return t
    t = " ".join(w[:n]); k = max(t.rfind(". "), t.rfind(".\n"))
    return t[:k + 1] if k > len(t) * .6 else t + " ..."


def read(p, multi=0):
    text = p["text"]
    if re.search(r"\{\{\s*(?:disambig|hndis|given name|surname|set index)", text, re.I) or "may refer to:" in text[:600]: return None
    code = mw.parse(text); short = None; atu = []; cats = re.findall(r"\[\[Category:([^\]|]+)", text)
    for t in code.filter_templates():
        n = str(t.name).strip().lower()
        if n == "short description" and t.params: short = str(t.params[0].value).strip()
        if n.startswith("infobox"):
            for q in t.params:
                if re.search(r"aarne|atu", str(q.name), re.I):
                    v = clean(mw.parse(str(q.value)))
                    if v: atu.append(dict(system="ATU", stated=v[:200], where="infobox", codes=re.findall(r"\b(\d{1,4}[A-Z]?\*{0,2})\b", v)))
    secs = code.get_sections(levels=[2], include_lead=True, include_headings=True); lead = clean(mw.parse(str(secs[0]))) if secs else ""; parts = []
    for s in secs[1:]:
        h = s.filter_headings()
        if not h: continue
        name = h[0].title.strip_code().strip()
        if NOT_STORY.search(name) and not re.search(r"plot|synops|summary|story", name, re.I): continue
        if not STORY.search(name) and not multi: continue
        body = clean(mw.parse(str(s).split("\n", 1)[1] if "\n" in str(s) else ""))
        if len(body.split()) >= 40: parts.append((name, body))
    plain = clean(code); found = []
    for m in ATU.finditer(plain):
        if not re.search(r"ATU|AaTh|\bAT\b|Aarne|tale type", m[0]): continue
        s = plain[max(0, plain.rfind(". ", 0, m.start()) + 2):(plain.find(". ", m.end()) + 1 or len(plain))]
        found.append(dict(system="ATU", codes=[m[1]], stated=" ".join(s.split())[:240], where="text"))
    motifs = [dict(system="Thompson motif", codes=[m[1]], stated=" ".join(plain[max(0, m.start() - 100):m.end() + 60].split()), where="text") for m in MOTIF.finditer(plain)]
    room = 1500 if multi else 700; story = []
    for name, body in parts:
        if room < 60: break
        b = cut(body, room); story.append(dict(section=name, text=b)); room -= len(b.split())
    return dict(title=p["title"], revid=p["revid"], revised=p["timestamp"], short=short, lead=cut(lead, 260 if story else 520), story=story, atu=atu + found, motifs=motifs,
                categories=cats[:25], words=len(lead.split()) + sum(len(b.split()) for _, b in parts), has_story=bool(parts))


def main():
    sys.path.insert(0, HERE); import lookup
    C = json.load(open(os.path.join(HERE, "candidates.json")))["traditions"]; os.makedirs(WORK, exist_ok=True)
    want = {k: v["titles"][:PER_FOLK * 2 if k == "folk-tale-types" else TRY] for k, v in C.items()}
    P = lookup.pages(sorted({t for v in want.values() for t in v})); chosen, dropped, seen = [], [], set()
    for k, v in C.items():
        n = 0; cap = PER_FOLK if k == "folk-tale-types" else PER; multi = v.get("multi", {})
        for t in want[k]:
            p = P.get(t)
            if not p: dropped.append(dict(tradition=k, title=t, reason="no page of that title in the dump")); continue
            if p["title"] in seen: dropped.append(dict(tradition=k, title=t, reason=f"same page as another candidate ({p['title']})")); continue
            x = read(p, multi.get(t, 0))
            if not x: dropped.append(dict(tradition=k, title=t, reason="a list of meanings, not an article")); continue
            if x["words"] < 150: dropped.append(dict(tradition=k, title=t, page=p["title"], reason="page too short to hold a story")); continue
            if n >= cap: dropped.append(dict(tradition=k, title=t, page=p["title"], reason="not needed: the tradition already has its share")); continue
            seen.add(p["title"]); take = multi.get(t, 1); n += take
            chosen.append(dict(id=slug(p["title"]), tradition=k, asked=t, take=take, **x))
    json.dump(chosen, open(os.path.join(WORK, "extracts.json"), "w"), ensure_ascii=False, indent=0); json.dump(dropped, open(os.path.join(WORK, "dropped-at-fetch.json"), "w"), ensure_ascii=False, indent=1)
    c = collections.Counter(x["tradition"] for x in chosen)
    print(len(chosen), "pages,", sum(x["take"] for x in chosen), "stories wanted;", len(dropped), "dropped"); print(dict(c)); print("with a stated ATU code:", sum(bool(x["atu"]) for x in chosen))


if __name__ == "__main__": main()
