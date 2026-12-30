"""Episode plot summaries from Wikipedia -> data/corpus/wikipedia/<show>.json

  npm run corpus                 reads Wikipedia through a cache in scripts/corpus/.cache (never commits it)
  npm run corpus -- --refresh    asks Wikipedia again

The pages are the ones data/seasons/*.json already cites, plus the season pages those pull in. Nothing is written by
hand or by a model: an episode without a summary on Wikipedia stays without one, and the coverage table says so.
To add another source (reviews, say), write data/corpus/<source>/<show>.json in the same shape; see README.md.
"""
import argparse, glob, json, os, re, time
import mwparserfromhell as mw
import wiki

ROOT = os.path.abspath(os.path.join(wiki.HERE, "..", ".."))
OUT = os.path.join(ROOT, "data", "corpus", "wikipedia")
TARGET, MIN = 75, 25          # words per passage: about one scene or one strand of the plot
KEEP = {"em dash": "—", "'": "'", "' \"": "'\"", "-": "", "ndash": "–", "mdash": "—", "nbsp": " ", "spaced ndash": " – ", "snd": " – ", "spnd": " – ", "'s": "'s", "\" '": "\"'"}
KEEP_ARG = {"lang": 2, "nowrap": 1, "em": 1, "not a typo": 1, "abbr": 1, "sic": 1, "nobr": 1, "interlanguage link": 1, "ill": 1, "strong": 1, "transliteration": 2, "translit": 2, "visible anchor": 1, "char": 1, "illm": 1, "korean": 1, "shy": 1}
unknown = {}


def plain(node):
    code = mw.parse(str(node))
    for c in code.filter_comments():
        code.remove(c)
    for t in list(code.filter_tags(matches=lambda n: str(n.tag).lower() in ("ref", "gallery", "table"))):
        try: code.remove(t)
        except ValueError: pass
    for t in list(code.filter_templates(recursive=False)):
        name = str(t.name).strip().lower()
        if name in KEEP:
            new = KEEP[name]
        elif name in KEEP_ARG and t.has(KEEP_ARG[name]):
            new = plain(t.get(KEEP_ARG[name]).value)
        else:
            unknown[name] = unknown.get(name, 0) + 1
            new = ""
        try: code.replace(t, new)
        except ValueError: pass
    for l in list(code.filter_wikilinks()):
        if re.match(r"\s*(file|image|category):", str(l.title), re.I):
            try: code.remove(l)
            except ValueError: pass
    text = code.strip_code(normalize=True, collapse=True)
    return re.sub(r"\s+([,.;:])", r"\1", re.sub(r"\s+", " ", text)).strip()


ABBR = r"(?<!\bDr)(?<!\bMr)(?<!\bMrs)(?<!\bMs)(?<!\bSt)(?<!\bSgt)(?<!\bLt)(?<!\bJr)(?<!\bSr)(?<!\bvs)(?<!\bNo)(?<!\bProf)(?<!\bCapt)(?<!\bGen)(?<!\bCol)(?<!\b[A-Z])"
def split(text):
    """Whole sentences, gathered up to about TARGET words; a short tail joins the piece before it."""
    parts, now = [], []
    for s in re.split(ABBR + r'(?<=[.!?])["”\')]*\s+(?=["“(]?[A-Z0-9])', text):
        n = sum(len(x.split()) for x in now)
        if now and n >= MIN and n + len(s.split()) > TARGET * 1.2:
            parts.append(" ".join(now)); now = []
        now.append(s)
    if now:
        tail = " ".join(now)
        if parts and len(tail.split()) < MIN: parts[-1] += " " + tail
        else: parts.append(tail)
    return parts


def template_at(text, i):
    """The arguments of the template that opens at i. A full parse of a long page loses headings and episodes."""
    args, depth, start, j = [], 0, i + 2, i
    while j < len(text):
        two = text[j:j + 2]
        if two in ("{{", "[["): depth += 1; j += 2; continue
        if two in ("}}", "]]"):
            depth -= 1
            if not depth: args.append(text[start:j]); break
            j += 2; continue
        if text[j] == "|" and depth == 1: args.append(text[start:j]); start = j + 1
        j += 1
    return {k.strip(): v.strip() for k, v in (x.split("=", 1) for x in args[1:] if "=" in x)}


def sections(text):
    """(season number or None, template arguments) for every episode, in page order."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"<ref\b[^>]*/>|<ref\b[^>]*>.*?</ref>", "", text, flags=re.S | re.I)
    season = None
    for m in re.finditer(r"^(=+)\s*(.*?)\s*=+\s*$|\{\{\s*episode list\b", text, re.M | re.I):
        if m.group(1):
            n = re.search(r"\b(?:season|series)\s+(\d+)", m.group(2), re.I)
            season = int(n.group(1)) if n else None if len(m.group(1)) <= 2 else season
        else: yield season, template_at(text, m.start())


def field(t, name):
    return plain(t.get(name, ""))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--refresh", action="store_true"); a = ap.parse_args()
    today = time.strftime("%Y-%m-%d")
    seasons = {d["show"]: d for d in (json.load(open(f)) for f in sorted(glob.glob(os.path.join(ROOT, "data/seasons/*.json"))))}
    cited = {}
    for show, d in seasons.items():
        for s in d["seasons"]:
            for e in (s.get("evidence") or {}).values():
                if "en.wikipedia.org/wiki/" in (e.get("source") or ""):
                    t = e["source"].split("/wiki/")[1].split("#")[0].replace("_", " ")
                    if t not in cited.setdefault(show, []): cited[show].append(t)
    main_pages = wiki.pages([t for l in cited.values() for t in l], a.refresh)
    pulled = {}
    for show, l in cited.items():
        for t in l:
            for sub in re.findall(r"\{\{\s*:\s*([^}|]+?)\s*[|}]", (main_pages[t] or {}).get("text", "")):
                if re.search(r"season \d+$", sub): pulled.setdefault(show, []).append(sub)
    sub_pages = wiki.pages([t for l in pulled.values() for t in l], a.refresh)

    os.makedirs(OUT, exist_ok=True)
    total = 0
    for show, d in seasons.items():
        used, passages, cover, odd = [], [], {}, []
        out = [s for s in d["seasons"] if s.get("start") and s["start"] <= today]
        for title in cited[show] + pulled.get(show, []):
            p = main_pages.get(title) or sub_pages.get(title)
            if not p: continue
            default = re.search(r"season (\d+)$", title)
            at = None
            for season, t in sections(p["text"]):
                season = season or (int(default.group(1)) if default else None) or (1 if len(out) == 1 else None)
                num = field(t, "EpisodeNumber2") or field(t, "EpisodeNumber")
                name, text = re.sub(r'^"|"$', "", field(t, "Title") or field(t, "RTitle")), field(t, "ShortSummary")
                info = next((s for s in d["seasons"] if s["n"] == season), None)
                if not info or not info.get("start") or info["start"] > today or not num.isdigit():
                    odd.append(f"{season}/{num} {name}"); continue
                c = cover.setdefault(season, {"episodes": info["episodes"], "with_text": 0, "words": 0, "passages": 0})
                if not text: continue
                if len(text.split()) < 10: odd.append(f"{season}/{num} too short: {text}"); continue
                if at is None:
                    at = len(used)
                    used.append(dict(title=p["title"], url=f"https://en.wikipedia.org/w/index.php?oldid={p['revid']}",
                                     revid=p["revid"], revised=p["timestamp"], fetched=p["fetched"]))
                c["with_text"] += 1; c["words"] += len(text.split())
                for i, part in enumerate(split(text)):
                    c["passages"] += 1
                    passages.append(dict(id=f"{show}/{season}/{num}/{i + 1}", season=season, episode=int(num), title=name, page=at, text=part))
        for s in d["seasons"]:
            if s.get("start") and s["start"] <= today: cover.setdefault(s["n"], {"episodes": s["episodes"], "with_text": 0, "words": 0, "passages": 0})
        assert len({p["id"] for p in passages}) == len(passages), show
        rec = dict(show=show, source="wikipedia", kind="plot summary",
                   licence="CC BY-SA 4.0, by the contributors to the Wikipedia pages listed",
                   changes="Markup, links and footnotes removed; long summaries split into passages at sentence ends. Wording unchanged.",
                   pages=used, coverage={str(k): cover[k] for k in sorted(cover)}, passages=passages,
                   evidence=dict(passages=dict(tag="fact", source=used[0]["url"], reason="Copied from Wikipedia at the revision given. That is where the text came from, not a check that it is right."),
                                 coverage=dict(tag="calculated", method="Counted from the passages; episode totals from data/seasons.")) if used else {})
        with open(os.path.join(OUT, show + ".json"), "w") as f:
            json.dump(rec, f, indent=2, ensure_ascii=False); f.write("\n")
        total += len(passages)
        print(f"{show:32}", "  ".join(f"s{k}: {c['with_text']}/{c['episodes']} ep, {c['words'] // max(1, c['with_text'])} w/ep, {c['passages']}p" for k, c in sorted(cover.items())), "| left out:", len(odd), odd[:2])
    print(total, "passages. Templates dropped:", unknown)


if __name__ == "__main__":
    main()
