"""Batches for shows whose pool record says too little: the writer is shown longer sections of the same Wikipedia page.
  python scripts/layers/longer.py OUT_DIR PER_BATCH netflix[,other pool folders]
Story sections first, then episode summaries, then who the characters are, then the lead; no production, release or reception.
Titles, credits and performers are taken out as in source.py. From the bulk dump (scripts/pool/b/lookup.py), never the live API. Then collect.py as usual."""
import collections, glob, json, os, random, re, sys
import source
sys.path.insert(0, os.path.join(source.ROOT, "scripts/pool/b"))
import lookup, parse as P

AWAY = re.compile(r"recept|critic|award|accolad|nominat|referenc|external|see also|notes|citation|further|rating|viewership|soundtrack|music|media|broadcast|market|promot|merchand|distribut|legacy|controvers|filming|develop|casting|production|release|gallery|lawsuit|future|cancel|sequel|spin|adaptation|volume|chapter list", re.I)
STORY = re.compile(r"premise|plot|synopsis|overview|story|summary|setting|concept|format|theme", re.I)
WHO = re.compile(r"^(?:[A-ZÀ-Ý][^,;:()]{1,40}?)\s+(?:as|voices?|plays|portrays)\s+")
BARE = re.compile(r"\s*\((?:seasons?|series|main|recurring|guest|voiced|portrayed|played|episodes?|English|Japanese|dub)[^)]*\)|\b(?:voiced|portrayed|played) by [^.;,)]*", re.I)


def sections(text):
    t = P.no_comments(P.strip_refs(text)); h = list(re.finditer(r"^(={2,})\s*(.*?)\s*=+\s*$", t, re.M)); away = 0; got = collections.defaultdict(list)
    cut = [(0, "", t[:h[0].start()] if h else t)] + [(len(x[1]), P.text_of(x[2]), t[x.end():(h[i + 1].start() if i + 1 < len(h) else len(t))]) for i, x in enumerate(h)]
    for lvl, name, b in cut:
        if away and lvl > away: continue
        away = lvl if name and AWAY.search(name) else 0
        if away: continue
        ps = [x.text for x in P.paragraphs(b)]; rows = [re.sub(r"^\W+", "", P.text_of(x)) for x in re.findall(r"^\s*[*:;]+\s*(.+)$", b, re.M)]
        if not name: got["lead"] += ps
        elif STORY.search(name): got["story"] += ps
        else: got["people"] += [BARE.sub("", WHO.sub("", x)) for x in rows + ps if len(x.split()) >= 7]
    got["episodes"] = [x for x in (P.text_of(m).strip() for m in re.findall(r"\|\s*ShortSummary\s*=(.*?)(?=\n\s*\|\s*\w+\s*=|\n\s*\}\})", t, re.S)) if len(x.split()) >= 8][:6]
    return got


def longer(d, text, most=300):
    g = sections(text); bare = re.sub(r"\s*\(.*?\)$", "", d.get("title") or ""); out, n, seen = [], 0, set()
    for k, limit in (("story", 260), ("lead", 120), ("episodes", 200), ("people", 170)):
        m = 0
        for s in (s for p in g[k] for s in re.split(r"(?<=[.!?])[\"”']?\s+", p)):
            s = source.WHO.sub("", s).strip(); key = re.sub(r"\W+", "", s.lower())[:60]
            if len(s.split()) < 4 or key in seen or k != "people" and source.MAKING.search(s) or k == "lead" and re.search(r"\b(?:is|was) an? [^.]*\b(?:series|sitcom|show|animation|miniseries)\b|\bNetflix\b|\b(?:based on|Actress|Actor|episodes?)\b|^It was\b", s): continue
            if n + len(s.split()) > most or m + len(s.split()) > limit: break
            seen.add(key); s = re.sub(r"(?<!\w)" + re.escape(bare) + r"(?!\w)", "The show", s) if len(bare) > 3 else s; out.append(s); n += len(s.split()); m += len(s.split())
    return " ".join(out)


def main():
    out, per, nets = sys.argv[1], int(sys.argv[2]), set(sys.argv[3].split(",")); R = source.records()
    done = {u for f in glob.glob(os.path.join(source.ROOT, "data/layers/*.json")) for d in [json.load(open(f))] if "shows" in d and "evidence" in d and isinstance(d["shows"], dict) for u in d["shows"]}
    left = [u for u, d in R.items() if d["_net"] in nets and u not in done]; page = lambda u: u.split("/wiki/")[1].split("#")[0].replace("_", " "); G = lookup.pages([page(u) for u in left])
    T = {u: longer(R[u], G[page(u)]["text"]) for u in left if G[page(u)]}; take = [u for u in left if len(T.get(u, "").split()) >= 22]; random.Random(0).shuffle(take)
    rows = [dict(n=i, u=u, genres=R[u].get("genres") or [], year=str(R[u].get("first_release") or "")[:4], text=T[u]) for i, u in enumerate(take)]; json.dump(rows, open(os.path.join(out, "rows.json"), "w"))
    for a in range(0, len(rows), per): json.dump([{x: r[x] for x in ("n", "year", "genres", "text")} for r in rows[a:a + per]], open(os.path.join(out, f"in{a // per:02d}.json"), "w"), indent=1, ensure_ascii=False)
    print(len(left), "without texts,", len(take), "have 22 words or more on the page"); print("still too little:", "; ".join(sorted(R[u]["title"] for u in left if u not in take)))


if __name__ == "__main__": main()
