"""Parents that are not shows: films, books, comics and games named on a show's page -> data/tone/outside.json (numbers only)

Reads their Wikipedia pages from pool B's lookup cache of the 1 December 2026 dump (LOOKUP_DB = its .cache/index.db after
the pages were fetched). The plot is read exactly like a show's premise: names and production facts out, first 35 words.
No text is stored: page title, revision, medium, word count and readings.
"""
import collections, glob, json, os, re, sqlite3, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np
import reader as T, publish as P, views
sys.path.insert(0, os.path.join(T.ROOT, "scripts", "corpus"))
from fetch import plain

MEDIUM = [("book", r"infobox (?:book|novel|short story|book series|poem|children)"), ("film", r"infobox film"), ("comic", r"infobox (?:comic|graphic novel|animanga|manga|webcomic)"), ("game", r"infobox (?:video game|vg)"), ("show", r"infobox (?:television|tv)"), ("play", r"infobox (?:play|musical)")]
STORY = r"plot(?: summary| overview| synopsis| introduction)?|synopsis|premise|summary|story|storyline|overview|plot and themes|plot and characters"


def medium(text): h = [(m.start(), k) for k, p in MEDIUM for m in [re.search(r"\{\{\s*" + p, text, re.I)] if m]; return min(h)[1] if h else None


def plot(text):
    """The plot section up to its first sub-heading; else the lead without its first sentence, which only says what the thing is."""
    m = re.search(r"^==+\s*(?:" + STORY + r")\s*==+\s*$(.*?)(?=^==|\Z)", text, re.M | re.S | re.I)
    if m and len(m[1].split()) > 20: return plain(m[1]), "plot"
    lead = plain(re.split(r"^==", text, maxsplit=1, flags=re.M)[0]); s = T.roster.SENTENCE.split(lead); return " ".join(x for x in s[1:] if not re.search(r"\b(publish\w+|bestsell\w+|best-sell\w+|copies|author|written|novelist|box office|gross\w+|translat\w+|film adaptation|screenplay)\b", x, re.I)), "lead"


def main():
    c = sqlite3.connect(os.environ["LOOKUP_DB"]); page = {}
    for t, b in c.execute("select title, body from page"): page[t] = json.loads(b)
    def follow(t):
        p = page.get(t[:1].upper() + t[1:]); p = page.get(p["redirect"].split("#")[0]) if p and p.get("redirect") else p; return p
    works = {}
    for t in list(page):
        p = follow(t)
        if not p or p["title"] in works: continue
        k = medium(p["text"])
        if k: x, src = plot(p["text"]); works[p["title"]] = dict(medium=k, revid=p["revid"], source=src, text=x)
    names = list(works); m = T.roster.masked([" ".join(works[n]["text"].split()[:260]) for n in names], ["page:" + n for n in names], titles=[re.sub(r" \([^)]*\)$", "", n) for n in names]); W = [x.split() for x in m]
    ok = [i for i, n in enumerate(names) if len(T.roster.opening(m[i]).split()) >= T.roster.SHORT]; k = json.load(open(P.SCALE)); Z = P.scale(P.raw([T.roster.opening(m[i]) for i in ok]), k)[1]
    two = [i for i in ok if len(W[i]) >= 70]; second = dict(zip(two, P.scale(P.raw([" ".join(W[i][35:70]) for i in two]), k)[1])); first = dict(zip(two, P.scale(P.raw([" ".join(W[i][:35]) for i in two]), k)[1]))
    F = {e: T.FEELINGS.index(e) for e in P.tests()["read_from_short_text"]["opening"]}; num = lambda v: {e: round(float(v[f]), 3) for e, f in F.items()}
    out = {names[i]: dict(medium=works[names[i]]["medium"], revid=works[names[i]]["revid"], source=works[names[i]]["source"], words=len(W[i]), tone=num(Z[j]), **({"stretches": [num(first[i]), num(second[i])]} if i in second else {})) for j, i in enumerate(ok)}
    # the same story told twice: a book's page and a film's page with the same name, where the film's page names the book
    base = lambda n: re.sub(r"[^a-z0-9]+", " ", re.sub(r" \([^)]*\)$", "", n).lower()).strip(); by = collections.defaultdict(list); [by[base(n)].append(n) for n in out]; twins = []
    for v in by.values():
        for f in (n for n in v if out[n]["medium"] == "film"):
            head = page[f]["text"][:6000]
            for b in (n for n in v if out[n]["medium"] == "book"):
                if re.search(r"\b(?:based (?:up)?on|adapt\w+)\b", head, re.I) and b in head: twins.append([b, f])
    alias = {t: p["title"] for t in page for p in [follow(t)] if p and p["title"] in out and t != p["title"]}
    json.dump(dict(evidence=dict(tag="calculated", method="As data/tone/shows.json, on the plot or lead of each work's Wikipedia page in the 1 December 2026 dump. No text is kept."), works=out, twins=twins, alias=alias), open(os.path.join(views.OUT, "outside.json"), "w"), indent=0, ensure_ascii=False)
    print(len(page), "pages,", len(works), "works,", len(out), "readable", dict(collections.Counter(w["medium"] for w in out.values())), len(two), "with two stretches,", len(twins), "book and film twins")


if __name__ == "__main__": main()
