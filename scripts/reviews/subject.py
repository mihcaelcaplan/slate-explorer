"""PLAN_subject.md: label who leads each show and its genre family, blind, then test Apple's casting gap again.

  subject.py <folder with data/pool> --sheets    writes .cache/subject/sheet-*.txt for a reader that sees no title and no network
  subject.py <folder> --test                     reads .cache/subject/label-*.tsv -> data/cast/subject.json
"""
import collections, glob, json, os, random, re, sys
import numpy as np
import find as F, networks as N

ROOT, DIR = sys.argv[1], os.path.join(F.CACHE, "subject"); js = lambda p: json.load(open(p))
BLANK = re.compile(r"\b(?:Apple(?: TV)?\+?|Netflix|Amazon(?: Prime(?: Video)?)?|Prime Video|Disney(?: ?\+| Plus|\+)?|Hulu|Peacock|Paramount ?(?:\+|Plus)?|HBO(?: Max)?|Freevee)", re.I)
TEEN = re.compile(r"\bteen(?:age|aged|ager|agers|s)?\b|high[- ]school|\b(?:1[0-8])[- ]year[- ]old|\bmiddle school|\bboarding school|\bschoolgirl|\bschoolboy|\bpupils?\b|coming[- ]of[- ]age|\bchildren\b.{0,30}\b(?:must|discover|adventure)", re.I)


def rows():
    text = {}
    for f in glob.glob(os.path.join(ROOT, "data/pool/*/*.json")) + glob.glob(os.path.join(F.ROOT, "data/roster/*/*.json")):
        d = js(f)
        if isinstance(d, dict) and d.get("wikipedia_url"): text.setdefault(d["wikipedia_url"], d)
    out = []
    for s in js(os.path.join(F.ROOT, "data/cast/networks.json"))["shows"]:
        if "2019 on" not in s["parts"] or not s["shape"] or s["network"] not in ["apple"] + N.STREAM: continue
        d = text[s["wikipedia_url"]]; t = d.get("premise_text") or d.get("opening_text") or d.get("lead_premise_text") or ""; name = re.escape(re.sub(r" \(.*?\)$", "", d["title"]))
        t = BLANK.sub("[network]", re.sub(rf"\b{name}\b", "[title]", t)); out.append(dict(s, title=d["title"], text=" ".join(t.split()[:140]), genres=", ".join(d.get("genres") or []), format=BLANK.sub("", d.get("format") or "")))
    random.Random(7).shuffle(out)
    for i, r in enumerate(out): r["n"] = i + 1
    return out


def sheets():
    os.makedirs(DIR, exist_ok=True); R = rows()
    for k in range(4):
        with open(os.path.join(DIR, f"sheet-{k + 1}.txt"), "w") as f:
            for r in R[k::4]: f.write(f"#{r['n']} | genres: {r['genres'] or '-'} | {r['text'] or '(no text)'}\n\n")
    print(len(R), collections.Counter(not r["text"] for r in R), collections.Counter(r["network"] for r in R)); return R


if __name__ == "__main__" and "--sheets" in sys.argv: sheets()


FAMILY = ["comedy", "crime and thriller", "science fiction, fantasy and horror", "period and war", "other drama"]; LEADS = ["teen", "college", "mixed", "adult", "unclear"]


def read(names):
    out = {}
    for f in names:
        for l in open(f):
            if l.strip(): n, a, b = [x.strip().lower() for x in l.rstrip("\n").split("\t")]; assert a in LEADS and b in FAMILY and int(n) not in out, l; out[int(n)] = (a, b)
    return out


def country(url, store):
    """True if the page's infobox lists the United States, False if it lists others only, None if it says nothing."""
    import urllib.parse, credits as C
    p = store.get(urllib.parse.unquote(url.split("/wiki/")[1]).replace("_", " ").split("#")[0]); m = re.search(r"\|\s*country\s*=(.*?)\n\s*\|", C.clean(p["text"]), re.S) if p else None
    return None if not m or not m[1].strip() else bool(re.search(r"United States|\bUSA?\b|America", m[1]))


def inside(rows, f, cells, rng, times=20000):
    """Apple minus the others within cells: Mantel-Haenszel difference, p by shuffling who is Apple inside each cell."""
    C = collections.defaultdict(list)
    for r in rows: C[tuple(r[c] for c in cells)].append((r["network"] == "apple", f(r)))
    C = [np.array(v, bool) for v in C.values() if 0 < sum(a for a, _ in v) < len(v)]
    def mh(X):
        d = w = 0
        for v in X: a, b = v[v[:, 0], 1], v[~v[:, 0], 1]; g = len(a) * len(b) / len(v); d += g * (a.mean() - b.mean()); w += g
        return d / w
    real = mh(C); n = sum(abs(mh([np.c_[v[:, 0], rng.permutation(v[:, 1])] for v in C])) >= abs(real) - 1e-12 for _ in range(times)); a = np.concatenate(C)
    return dict(difference=round(float(real), 3), p=float((n + 1) / (times + 1)), shows=[int(a[:, 0].sum()), int((~a[:, 0]).sum())], hits=[int(a[a[:, 0], 1].sum()), int(a[~a[:, 0], 1].sum())])


def test():
    rng = np.random.default_rng(0); R = rows(); L = read(sorted(glob.glob(os.path.join(DIR, "label-*.tsv")))); hand = read([os.path.join(DIR, "hand.tsv")]); store = js(os.path.join(F.CACHE, "pages.json")); assert set(L) == {r["n"] for r in R}
    for r in R: r["leads"], r["family"] = L[r["n"]]; r["us"] = country(r["wikipedia_url"], store); r["word"] = bool(TEEN.search(r["text"] + " " + r["genres"] + " " + r["format"])); r["all"] = 1
    young = lambda x: x in ("teen", "college", "mixed"); check = dict(hand_labelled=len(hand), leads_same=sum(L[n][0] == h[0] for n, h in hand.items()), young_or_not_same=sum(young(L[n][0]) == young(h[0]) for n, h in hand.items()), family_same=sum(L[n][1] == h[1] for n, h in hand.items()),
        differ=[dict(n=n, title=next(r["title"] for r in R if r["n"] == n), hand=h, model=L[n]) for n, h in hand.items() if L[n] != h], word_rule=dict(teen_or_mixed_and_word=sum(r["word"] and r["leads"] in ("teen", "mixed") for r in R), teen_or_mixed=sum(r["leads"] in ("teen", "mixed") for r in R), word_only=sum(r["word"] and not young(r["leads"]) for r in R)))
    A = lambda r: r["shape"] == "little-known ensemble"; B = lambda r: r["well_known_lead"]; ad = [r for r in R if not young(r["leads"])]; tests, more = [], []
    for m, f in (("A little-known ensemble", A), ("B a well-known lead", B)):
        tests += [dict(measure=m, among="adult-led", **inside(ad, f, ["all"], rng)), dict(measure=m, among="adult-led, inside genre family", **inside(ad, f, ["family"], rng))]
        for name, q, c in (("all shows", R, ["all"]), ("all shows, inside leads and family", R, ["leads", "family"]), ("adult-led, inside family and US or not", ad, ["family", "us"]), ("adult only, unclear left out", [r for r in R if r["leads"] == "adult"], ["all"]), ("all but teen", [r for r in R if r["leads"] != "teen"], ["all"]), ("led by the young", [r for r in R if young(r["leads"])], ["all"])): more.append(dict(measure=m, among=name, **inside(q, f, c, rng, 5000)))
    for t, p in zip(tests, N.holm([t["p"] for t in tests])): t["p_holm"] = p
    whole = {t["measure"]: t["difference"] for t in more if t["among"] == "all shows"}
    for t in tests + more: t["share_of_gap_left"] = round(t["difference"] / whole[t["measure"]], 2)
    side = lambda q: dict(shows=len(q), **{k: dict(shows=(n := sum(r["leads"] == k for r in q)), share=round(n / len(q), 3), little_known=sum(A(r) for r in q if r["leads"] == k), well_known_lead=sum(B(r) for r in q if r["leads"] == k)) for k in LEADS}, family={k: dict(shows=(n := sum(r["family"] == k for r in q)), share=round(n / len(q), 3), little_known=sum(A(r) for r in q if r["family"] == k)) for k in FAMILY}, us=collections.Counter(str(r["us"]) for r in q))
    makes = inside(R, lambda r: young(r["leads"]), ["all"], rng); ap, ot = [r for r in R if r["network"] == "apple"], [r for r in R if r["network"] != "apple"]
    doc = dict(evidence=dict(tag="calculated", method="scripts/reviews/PLAN_subject.md, fixed before labelling. Labels are judged by Claude Sonnet from premise and genres, without title or network."), check=check, tests=tests, also=more, young_leads_apple_against_others=makes, apple=side(ap), other_streamers=side(ot), by_network={n: dict(shows=len(q := [r for r in R if r["network"] == n]), led_by_the_young=sum(young(r["leads"]) for r in q)) for n in ["apple"] + N.STREAM},
               shows=[dict(network=r["network"], wikipedia_url=r["wikipedia_url"], leads=r["leads"], family=r["family"], us=r["us"], shape=r["shape"], well_known_lead=r["well_known_lead"]) for r in sorted(R, key=lambda r: (r["network"], r["wikipedia_url"]))])
    json.dump(doc, open(os.path.join(F.ROOT, "data/cast/subject.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(check, indent=0, ensure_ascii=False)); [print(t) for t in tests + more]; print(makes); print(json.dumps(doc["apple"])); print(json.dumps(doc["other_streamers"])); print(doc["by_network"])


if __name__ == "__main__" and "--test" in sys.argv: test()
