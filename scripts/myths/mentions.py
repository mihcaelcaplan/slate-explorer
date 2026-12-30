"""Every sentence in the pages read that names a story of the pool: the ground under "a source says so".
-> work/mentions.json: [{page, revid, about (pool id or null), ids (pool ids named), text}]. Wikipedia's wording stays in the ignored work folder."""
import collections, json, os, re, sys, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fetch, layers, lookup, mwparserfromhell as mw
WORK = fetch.WORK; flat = lambda t: unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
COMMON = {"hero", "tau", "kon", "qat", "ala", "joseph", "goliath", "brian", "hayk", "aino", "malina", "bachue", "rona", "icarus", "ajax", "samson", "deborah", "yhi", "galahad", "ife", "mulan", "legba"}


def sentences(text):
    code = mw.parse(text); t = fetch.clean(code); return [s.strip() for l in t.split("\n") for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\"“'(])", l) if 6 <= len(s.split()) <= 90]


def main():
    M = layers.myths(); by = collections.defaultdict(list); names = {}
    for m in M:
        by[m["page"]["title"]].append(m["id"])
        for t in {m["page"]["title"], m["title"]}:
            n = flat(re.sub(r"\(.*?\)", "", t)).strip(); n = re.sub(r"^(the|a) ", "", n)
            if len(n) >= 4 and (len(n.split()) > 1 or n not in COMMON): names.setdefault(n, m["page"]["title"])
    pat = re.compile(r"(?<![a-z])(" + "|".join(sorted(map(re.escape, names), key=len, reverse=True)) + r")(?![a-z])")
    P = {t: p for t, p in json.load(open(os.path.join(WORK, "comparative.json"))).items() if p}; own = lookup.pages(sorted(by)); out, seen = [], set()
    for t, p in [(None, p) for p in P.values()] + [(k, p) for k, p in own.items() if p]:
        if (p["title"], p["title"] in by) in seen: continue
        seen.add((p["title"], p["title"] in by))
        for s in sentences(p["text"]):
            got = {names[x] for x in pat.findall(flat(s))} - {p["title"]}
            if got: out.append(dict(page=p["title"], revid=p["revid"], about=by.get(p["title"]), pages=sorted(got), text=s))
    json.dump(dict(rows=out, by=by), open(os.path.join(WORK, "mentions.json"), "w"), ensure_ascii=False); print(len(out), "sentences,", len({r["page"] for r in out}), "pages,", len({g for r in out for g in r["pages"]}), "pool pages named")


if __name__ == "__main__": main()
