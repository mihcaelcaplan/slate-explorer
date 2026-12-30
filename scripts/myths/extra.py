"""Second pass of stories: extra.json -> work/extracts-2.json, prompts, records.   extra.py fetch | ask BRIEF.md | keep"""
import collections, hashlib, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ask as A, fetch, layers, lookup
WORK, OUT = fetch.WORK, layers.OUT; CACHE = os.path.join(HERE, ".cache"); load = lambda f: json.load(open(f)); E2 = os.path.join(WORK, "extracts-2.json"); PER = 17


def tale(text, name, others):
    """The words between this tale's heading and the next heading in capitals. Long tales lose their middle, and the writer is told so."""
    L = text.split("\n"); at = [i for i, l in enumerate(L) if name.strip().upper() in l.strip().upper().replace("’", "’") and not re.search(r"\s{3,}\d+\s*$", l)]
    for i in at if "[eBook #38339]" not in text else at[::-1]:            # there the table of contents looks like the headings
        if L[i].strip() != L[i].strip().upper().replace("ß", "SS") and not re.match(r"^[IVXL]+\. ", L[i]): continue
        out = []
        for l in L[i + 1:]:
            s = l.strip()
            if out and s and s == s.upper() and re.search(r"[A-ZÀ-Þ]{4}", s) and sum(len(x.split()) for x in out) > 90: break
            out.append(re.sub(r"\[\w+\]|_", "", s))
        w = " ".join(x for x in out if x).split()
        if len(w) > 80: return " ".join(w) if len(w) <= 1500 else " ".join(w[:900]) + " [... the middle is left out here ...] " + " ".join(w[-500:])
    return None


def pull():
    X, had = load(os.path.join(HERE, "extra.json")), {m["page"]["title"] for m in layers.myths()}; P = lookup.pages(sorted({t for v in X["wikipedia"].values() for t in v})); out, drop, ids = [], [], {m["id"] for m in layers.myths()}
    def new(i, t):
        while i in ids: i += "-" + t
        ids.add(i); return i
    for tr, ts in X["wikipedia"].items():
        for t in ts:
            p = P.get(t); x = p and p["title"] not in had and fetch.read(p)
            if not x or x["words"] < 150: drop.append((tr, t, "no page" if not p else "already in the pool" if p["title"] in had else "too short or a list")); continue
            had.add(p["title"]); out.append(dict(id=new(fetch.slug(p["title"]), tr), tradition=tr, asked=t, take=1, **x))
    for n, b in X["books"].items():
        text = open(os.path.join(CACHE, n + ".txt"), encoding="utf-8").read()
        for t in b["tales"]:
            s = tale(text, t, b["tales"])
            if not s: drop.append((b["tradition"], t, "not found in the book")); continue
            name = re.sub(r"^(?:[IVXL]+|\d+)\. ", "", t).replace("_", "").strip("‘’“”. ").capitalize(); out.append(dict(id=new(fetch.slug(name), b["tradition"]), tradition=b["tradition"], asked=t, take=1, title=name, short=f"Tale from {b['book']} ({b['by']})", lead="", story=[dict(section="Tale", text=s)], atu=[], motifs=[], book=dict(n=n, **{k: b[k] for k in ("book", "by", "care")})))
    json.dump(out, open(E2, "w"), ensure_ascii=False); print(len(out), "new;", collections.Counter(x["tradition"] for x in out)); print("left out:", drop)


def prompts(brief):
    X = sorted(load(E2), key=lambda x: hashlib.sha1(("x" + x["id"]).encode()).hexdigest()); C = load(os.path.join(HERE, "candidates.json"))["traditions"]; n = max(1, round(len(X) / PER)); K = {}
    b = open(brief).read().split("Output: a JSON array")[0]; more = "\n\nPART TWO. For every kept story add one more field, \"layers\": the five layer texts described here.\n\n" + b + layers.NOTE + '\nSo each kept record ends with: "layers": { "hook": "", "genre": "", "engine": "", "character_question": "", "theme": "" }\n\nTHE PAGES\n'
    for i in range(n):
        p = X[i::n]; k = f"extra-{i + 1}"; K[k] = [x["id"] for x in p]; body = "\n".join(A.page(x, C) + (f"NOTE on the source: {x['book']['care']}\n" if x.get("book") else "") for x in p); open(os.path.join(WORK, "prompts", k + ".md"), "w").write(A.RULES + more + body); print(k, len(p), len(body.split()))
    json.dump(K, open(os.path.join(OUT, "asked", "extra-key.json"), "w"), indent=0)


def keep():
    X = {x["id"]: x for x in load(E2)}; C = load(os.path.join(HERE, "candidates.json"))["traditions"]; K = load(os.path.join(OUT, "asked", "extra-key.json")); D = load(os.path.join(OUT, "_dropped.json")); L = load(os.path.join(OUT, "layers.json")); n = collections.Counter(); bad = []
    D["dropped"] = [d for d in D["dropped"] if not d.get("pass")]
    for k, ids in K.items():
        for a in load(os.path.join(WORK, "answers", k + ".json")):
            x = X.get(a["id"])
            if not x: bad.append((k, a["id"])); continue
            if not a.get("keep"): D["dropped"].append({"tradition": x["tradition"], "title": x["title"], "reason": "the writer found no story told on the page: " + str(a.get("why", "")), "pass": 2}); continue
            t = {l: layers.fixed(re.sub(r"\s+", " ", (a.get("layers") or {}).get(l) or "").strip()) for l in layers.LAYERS}
            if not a.get("summary") or not all(a["masked"].get(q) for q in ("who", "where", "wants", "obstacle", "repeats", "opening")) or sum(map(bool, t.values())) < 4: bad.append((k, a["id"], "incomplete")); continue
            b = x.get("book"); y = dict(x, title=x["title"], revid=x.get("revid"), revised=x.get("revised")); r = A.record(y, a, C[x["tradition"]], f"Claude Sonnet, second pass, {k}")
            if b:
                url = f"https://www.gutenberg.org/ebooks/{b['n']}"; r["wikipedia_url"] = None; r["page"] = dict(title=f"{b['book']} ({b['by']})", url=url, tale=x["title"], fetched=A.TODAY); r["licence"] = "Source: public domain in the United States, read at Project Gutenberg. No wording is kept here."; r["care"] = " ".join(t_ for t_ in (r["care"], b["care"]) if t_)
                r["evidence"]["page"] = dict(tag="fact", source=url, date=A.TODAY, reason="The source of every field tagged fact."); r["evidence"]["wikipedia_url"] = dict(tag="fact", reason="None: the source is a book."); r["evidence"]["summary"]["reason"] = "A writer's paraphrase of the tale as printed in the book, told to add nothing from elsewhere. Tales over 1,500 words were read without their middle."
            os.makedirs(os.path.join(OUT, x["tradition"]), exist_ok=True)
            with open(os.path.join(OUT, x["tradition"], a["id"] + ".json"), "w") as o: json.dump(r, o, indent=2, ensure_ascii=False); o.write("\n")
            L["myths"][a["id"]] = t; n[x["tradition"]] += 1
    L["myths"] = dict(sorted(L["myths"].items())); json.dump(L, open(os.path.join(OUT, "layers.json"), "w"), indent=1, ensure_ascii=False); json.dump(D, open(os.path.join(OUT, "_dropped.json"), "w"), indent=1, ensure_ascii=False); print(sum(n.values()), "kept", dict(n)); print("problems", bad)


if __name__ == "__main__": dict(fetch=pull, ask=lambda: prompts(sys.argv[2]), keep=keep)[sys.argv[1]]()
