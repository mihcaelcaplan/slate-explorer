"""The myth pool against the shows. Everything a reader is shown is masked and cut to the same 35 words.

  tests.py pool            how the pool looks: counts, words left unmasked, two writers compared      -> data/myths/reliable.json
  tests.py pick            prompts: a show and 16 earlier stories, 4 each of near/random show/myth
  tests.py regions         myths and shows in one concept space: groups of stories, and which of them shows gather around -> data/myths/regions.json
  tests.py place           prompts: a blind reader names the regions and puts shows into them
  tests.py twists          prompts: word the change from a myth to a show, as the twists lane does for shows
  tests.py sort            prompts: sort those changes into the project's moves
  tests.py score           reads the answers                                                         -> data/myths/tests.json
TWISTS_ROOT points at a checkout holding the twists lane's scripts (default: this one). Answers: <work>/answers/<name>.json.
"""
import collections, glob, hashlib, json, os, re, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
TW = os.path.abspath(os.environ.get("TWISTS_ROOT", ROOT)); sys.path.insert(0, os.path.join(TW, "scripts", "twists"))
import pairs, parents, pool, roster, words, coding
WORK = os.environ.get("MYTHS_WORK", os.path.join(HERE, ".cache", "work")); OUT = os.path.join(ROOT, "data", "myths"); ASKED = os.path.join(OUT, "asked"); ANS = os.path.join(WORK, "answers")
MODELS = ("minilm", "bge-small", "mpnet"); SHEETS, EACH = 4, 4
# What Wikipedia states in so many words. A whole cycle counts as any of its stories. Far too few for a rate.
STATED = {"the-cw/beauty-and-the-beast-2012": "beauty-and-the-beast", "itv/beowulf-return-to-the-shieldlands": "beowulf", "itv/robin-of-sherwood": "robin-hood", "netflix/the-new-legends-of-monkey": "journey-to-the-west", "bbc/i-was-a-rat": "cinderella",
          "syndication/the-fantastic-voyages-of-sinbad-the-sailor": "sinbad-the-sailor", "starz/camelot": "arthurian/", "bbc/merlin-2008": "arthurian/", "netflix/cursed-2020": "arthurian/", "netflix/ragnarok": "norse/"}
h = lambda t: hashlib.sha1(t.encode()).hexdigest()
rng_for = lambda t: np.random.default_rng(int(h(t)[:12], 16))


def save(name, d):
    with open(os.path.join(OUT, name), "w") as f: json.dump(pool.tidy(d), f, indent=1, ensure_ascii=False); f.write("\n")


def ask(name, text): os.makedirs(ASKED, exist_ok=True); open(os.path.join(ASKED, name + ".md"), "w").write(text)
def key(name, d=None):
    f = os.path.join(ASKED, name + "-key.json")
    if d is None: return json.load(open(f))
    json.dump(d, open(f, "w"), indent=0)
def answer(name):
    f = os.path.join(ANS, name + ".json"); return json.load(open(f)) if os.path.exists(f) else None


def myths():
    M = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(OUT, "*", "*.json"))) if os.path.basename(os.path.dirname(f)) not in ("asked", "pilot")]
    for m in M: m["text"] = roster.opening(m["pilot"]["masked"]["opening"], pool.WORDS)
    return M


def closeness(R, M):
    """Shows by myths, three models. Each side is centred on its own mean, so the register (an encyclopaedia's words against a
    model's) is not what is compared; a story close to everything (a hub) is marked down, on both sides."""
    Z = 0; per = {}
    for m in MODELS:
        A, B = pool.embed(m, [r["text"] for r in R]), pool.embed(m, [x["text"] for x in M]); S = parents.unit(A - A.mean(0)) @ parents.unit(B - B.mean(0)).T
        a, b = np.sort(S, 1)[:, -10:].mean(1), np.sort(S, 0)[-10:].mean(0); H = 2 * S - a[:, None] - b[None]; per[m] = (H - H.mean()) / H.std(); Z = Z + per[m]
    return Z, per


PICK = """Below are {n} television shows (B), each with {k} earlier stories (1 to {k}). The texts are the opening words of a description,
cut off after a fixed length; names were replaced by "someone", "somewhere", "a group" and "something".

For each B, say which earlier story it most descends from: the one a writer or a buyer would have had in mind, so that B could be
sold as "like that one, but ...". What the story is built on counts (who the people are to each other, what keeps making
trouble, what the audience comes back for), more than sharing a place, a period or a word.

Judge only from the texts. Do not guess which stories they are. Read them yourself; do not use a script to choose.
Give "best" (a number), "second" (another number) and "fit": 0 if B owes nothing to any of them, 1 if a loose likeness, 2 if B is
plainly that story with a change, 3 if it looks like a remake or a spin-off.

Write a JSON list with exactly {n} objects, in the same order, to the file you were told to write:
[ {{ "show": "s001", "best": 4, "second": 9, "fit": 2 }} ]

{shows}
"""


def pick():
    d = pairs.setup(); R, B, F = d["R"], d["B"], d["F"][pairs.CHOSEN]; M = myths(); S, _ = closeness(R, M); at = {r["id"]: i for i, r in enumerate(R)}; kids = set(d["kids"])
    told = [at[k] for k in STATED if k in at and at[k] in kids]
    own = sorted((c for c in kids if c in d["lin"] and c not in told), key=lambda c: h("own" + R[c]["id"]))[:70]
    rest = sorted((c for c in kids if c not in set(told) | set(own) and c not in d["lin"] and R[c]["year"] >= pairs.SINCE and "family" not in R[c]["kinds"] and not R[c]["owner"].startswith("_")), key=lambda c: h("rest" + R[c]["id"]))
    C = told + own + rest[:SHEETS * 60 - len(told) - len(own)]; C = [C[i] for i in np.random.default_rng(5).permutation(len(C))]; K = {}
    for b, part in enumerate(np.array_split(np.arange(len(C)), SHEETS)):
        name = f"pick-{b + 1}"; T = []; K[name] = []
        for j, i in enumerate(part):
            c = C[i]; g = rng_for(R[c]["id"]); o = [int(p) for p in np.argsort(-F[c]) if B[c, p]]; q = [int(x) for x in np.argsort(-S[c])]
            near = o[:EACH]; ps = sorted(d["lin"].get(c, {}), key=lambda p: -F[c, p])[:1]
            if ps and ps[0] not in near: near = near[:EACH - 1] + ps            # a stated parent is always on the list
            L = [("near show", R[p]["id"], R[p]["text"]) for p in near] + [("random show", R[p]["id"], R[p]["text"]) for p in g.choice([p for p in o[50:] if p not in near], EACH, False)]
            L += [("near myth", x["id"], x["text"]) for x in (M[y] for y in q[:EACH])] + [("random myth", x["id"], x["text"]) for x in (M[y] for y in g.choice(q[50:], EACH, False))]
            L = [L[y] for y in g.permutation(len(L))]; s = f"s{j + 1:03d}"
            T.append(f"{s}\nB: {R[c]['text']}\n" + "\n".join(f"{n + 1}. {x[2]}" for n, x in enumerate(L)) + "\n")
            K[name].append(dict(show=s, child=R[c]["id"], sort="stated myth" if c in told else "stated show" if c in own else "none stated", kinds=R[c]["kinds"], parent=[R[p]["id"] for p in ps], list=[[x[0], x[1]] for x in L]))
        ask(name, PICK.format(n=len(part), k=4 * EACH, shows="\n".join(T))); print(name, len(part))
    key("pick", K)


def space(R, M):
    """One concept space for both: three models side by side, each side centred on its own mean, then the 20 widest directions of the
    myths. A place in it is what a story is about, not who told it."""
    A = np.hstack([(lambda X: X - X.mean(0))(pool.embed(m, [r["text"] for r in R])) for m in MODELS]); B = np.hstack([(lambda X: X - X.mean(0))(pool.embed(m, [x["text"] for x in M])) for m in MODELS])
    W = np.linalg.svd(B, full_matrices=False)[2][:20].T; return parents.unit(A @ W), parents.unit(B @ W)


def groups(B, k, seed=0):
    from sklearn.cluster import KMeans
    return KMeans(k, n_init=20, random_state=seed).fit(B).labels_


def kept(B, k, n=12):
    """Take a random fifth of the stories out, group again: how alike are the two groupings (1 the same, 0 chance)?"""
    from sklearn.metrics import adjusted_rand_score as ari
    full = groups(B, k); g = np.random.default_rng(1); out = []
    for i in range(n): x = np.sort(g.permutation(len(B))[:int(len(B) * .8)]); out.append(ari(full[x], groups(B[x], k, i)))
    return float(np.mean(out))


def regions():
    """Influence as regions of related stories, never a list of single myths. Group the myths by place, then ask of each region
    whether shows gather around it more than around random groups of as many myths."""
    from sklearn.metrics import adjusted_rand_score as ari
    d = [r for r in pool.load() if "family" not in r["kinds"]]; M = myths(); A, B = space(d, M); g = np.random.default_rng(0)
    deal = np.column_stack([g.permutation(B[:, j]) for j in range(B.shape[1])]); deal = parents.unit(deal)
    tries = {k: dict(kept=kept(B, k), dealt=kept(deal, k)) for k in range(6, 25, 2)}; k = max(tries, key=lambda q: tries[q]["kept"] - tries[q]["dealt"]); lab = groups(B, k)
    S = A @ B.T; S = 2 * S - np.sort(S, 1)[:, -10:].mean(1)[:, None] - np.sort(S, 0)[-10:].mean(0)[None]; N = np.argsort(-S, 1)[:, :5]
    size = np.bincount(lab, minlength=k); pull = lambda l: np.bincount(l[N].ravel(), minlength=k) / N.size / (size / len(M)); gather = lambda l: float((l[N][:, :, None] == l[N][:, None, :]).mean() - .2) / .8
    real, D = pull(lab), []; G = []
    for _ in range(1000): l = g.permutation(lab); D.append(pull(l)); G.append(gather(l))
    D, G = np.array(D), np.array(G); near_c = np.array([(A @ parents.unit(B[lab == r].mean(0)[None]).T)[:, 0] for r in range(k)]).T; home = near_c.argmax(1)
    # The harder control. Any tight group of stories stands out against scattered ones, so ask again against tight groups: a random
    # story and its nearest neighbours, as many as the region has.
    BB = B @ B.T; hits = np.bincount(N.ravel(), minlength=len(M)) / N.size; tight = np.array([[hits[np.argsort(-BB[c])[:size[r]]].sum() / (size[r] / len(M)) for r in range(k)] for c in range(len(M))])
    other = {}                                   # the same question asked in each model alone
    for m in MODELS:
        a, b = (lambda X: parents.unit(X - X.mean(0)))(pool.embed(m, [r["text"] for r in d])), (lambda X: parents.unit(X - X.mean(0)))(pool.embed(m, [x["text"] for x in M])); T = a @ b.T; T = 2 * T - np.sort(T, 1)[:, -10:].mean(1)[:, None] - np.sort(T, 0)[-10:].mean(0)[None]
        n5 = np.argsort(-T, 1)[:, :5]; other[m] = np.bincount(lab[n5].ravel(), minlength=k) / n5.size / (size / len(M))
    from scipy.stats import spearmanr
    kinds = collections.Counter(q for r in d for q in r["kinds"]); old = json.load(open(os.path.join(OUT, "regions-1.json"))) if os.path.exists(os.path.join(OUT, "regions-1.json")) else {}; names = old.get("names") or {}
    out = []
    for r in np.argsort(-real):
        I = np.flatnonzero(lab == r); mid = I[np.argsort(-(B[I] @ parents.unit(B[I].mean(0)[None]).T)[:, 0])]; H = home == r; hi, lo = (1 + (D[:, r] >= real[r]).sum()) / 1001, (1 + (D[:, r] <= real[r]).sum()) / 1001
        kk = collections.Counter(q for i in np.flatnonzero(H) for q in d[i]["kinds"]); fam = lambda f: {a: round(b / len(I), 2) for a, b in collections.Counter(f(M[i]) for i in I).most_common(4)}
        out.append(dict(region=int(r), name=(names.get(str(int(r))) or {}).get("name"), myths=len(I), traditions=len({M[i]["tradition"] for i in I}), pull=float(real[r]), pull_if_random=[float(np.quantile(D[:, r], .025)), float(np.quantile(D[:, r], .975))], p=float(min(1, 2 * min(hi, lo))), pull_if_random_and_as_tight=[float(np.quantile(tight[:, r], .025)), float(np.quantile(tight[:, r], .975))], share_of_tight_groups_with_less_pull=float((tight[:, r] < real[r]).mean()), pull_by_model={m: float(v[r]) for m, v in other.items()},
            state="shows gather here" if hi < .025 / k and all(v[r] > 1 for v in other.values()) and (tight[:, r] < real[r]).mean() > .975 else "shows stay away" if lo < .025 / k and all(v[r] < 1 for v in other.values()) and (tight[:, r] < real[r]).mean() < .025 else "leans towards shows" if hi < .025 / k and all(v[r] > 1 for v in other.values()) else "leans away from shows" if lo < .025 / k and all(v[r] < 1 for v in other.values()) else "no different from a random group",
            kinds_of_show={q: float(kk[q] / max(1, H.sum()) / (kinds[q] / len(d))) for q, n in kinds.most_common() if n >= 100}, booker=fam(lambda m: m["labels"]["booker"]), tradition=fam(lambda m: m["tradition"]), centre=[M[i]["id"] for i in mid[:6]], members=[M[i]["id"] for i in sorted(I, key=lambda i: M[i]["id"])], shows=[d[i]["id"] for i in np.flatnonzero(H)[np.argsort(-near_c[H, r])][:12]]))
    P = [spearmanr(other[a], other[b])[0] for a, b in ((MODELS[0], MODELS[1]), (MODELS[0], MODELS[2]), (MODELS[1], MODELS[2]))]; lb = lambda f: float(ari(np.unique([f(m) for m in M], return_inverse=True)[1], lab))
    J = dict(evidence=dict(tag="calculated", method="scripts/myths/tests.py regions. Myths grouped by k-means in a shared space of masked opening words; the number of groups is where regrouping without a fifth of the stories holds best against dealt-out numbers. pull: a region's share of every show's five nearest myths, over its share of the myths. Random: 1,000 groupings of the same sizes. Closeness in words, not proof of descent."),
        shows=len(d), myths=len(M), regions=k, tries=tries, gather=dict(real=gather(lab), random=float(G.mean()), p=float((1 + (G >= gather(lab)).sum()) / 1001), note="Do a show's five nearest myths sit in one region? 0 is none, 1 is all."), models_agree_on_pull=[float(x) for x in P], region_matches_label=dict(tradition=lb(lambda m: m["tradition"]), booker=lb(lambda m: m["labels"]["booker"]), note="0 is chance, 1 is the same grouping"), names=names, list=out)
    save("regions-1.json", J); print(json.dumps(pool.tidy({q: v for q, v in J.items() if q not in ("list", "evidence", "names")}, 3)))
    for r in out: print(r["region"], r["name"], r["myths"], r["traditions"], round(r["pull"], 2), [round(x, 2) for x in r["pull_if_random"]], [round(x, 2) for x in r["pull_if_random_and_as_tight"]], [round(x, 2) for x in r["pull_by_model"].values()], r["state"], r["centre"][:4])


PLACE = """Below are {k} groups of old stories, each shown by a few of its members, and then {n} television shows. The texts are the opening words
of a description, cut off after a fixed length; names were replaced by "someone", "somewhere", "a group" and "something".

1. Name each group: at most eight plain words for the situation its stories share, and one sentence on what drives them.
2. For each show, say which group it stands closest to: the same situation (who the people are to each other, what they want, what
   keeps making trouble), not a shared place, period or word. Then "fit": 0 if it belongs with none, 1 loosely, 2 plainly.

Judge only from the texts; do not guess which stories or shows they are. Read them yourself; do not use a script.
Write one JSON object to the file you were told to write:
{{ "groups": {{ "A": {{ "name": "", "drives": "" }} }}, "shows": [ {{ "show": "s01", "group": "A", "fit": 1 }} ] }}

{groups}

{shows}
"""


def place(n=80):
    """A blind reader names the regions and puts shows into them. Does the reader's region match the measured one?"""
    J = json.load(open(os.path.join(OUT, "regions-1.json"))); M = {m["id"]: m for m in myths()}; R = [r for r in pool.load() if "family" not in r["kinds"]]; A, B = space(R, list(M.values())); at = {i: j for j, i in enumerate(M)}
    L = sorted(J["list"], key=lambda r: h("g" + str(r["region"]))); C = np.array([parents.unit(B[[at[i] for i in r["members"]]].mean(0)[None])[0] for r in L]); pickd = sorted(range(len(R)), key=lambda i: h("place" + R[i]["id"]))[:n]; T, K = [], []
    for j, i in enumerate(pickd): T.append(f"s{j + 1:02d}. {R[i]['text']}"); K.append(dict(show=f"s{j + 1:02d}", id=R[i]["id"], order=[L[q]["region"] for q in np.argsort(-(C @ A[i]))]))
    G = [f"Group {chr(65 + q)}\n" + "\n".join("- " + M[i]["text"] for i in r["centre"]) + "\n" for q, r in enumerate(L)]
    ask("place", PLACE.format(k=len(L), n=n, groups="\n".join(G), shows="\n".join(T))); key("place", dict(groups={chr(65 + q): r["region"] for q, r in enumerate(L)}, shows=K)); print(len(L), n)


def twists(per=80):
    """Myth to show, two sorts: the myth a reader or closeness picked for the show, and a random myth for the same show."""
    R = {r["id"]: r for r in pool.load()}; M = {m["id"]: m for m in myths()}; ids = sorted(M); K, rows = [], []; W = [r for r in R.values() if "family" not in r["kinds"]]; ML = list(M.values()); S, _ = closeness(W, ML)
    P = sorted(((float(S[i, j]), W[i]["id"], ML[j]["id"]) for j in range(len(ML)) for i in np.argsort(-S[:, j])[:3]), reverse=True); seen, used = set(), collections.Counter()
    for v, s, m in P:
        if s in seen or used[m] >= 2: continue
        seen.add(s); used[m] += 1; rows.append((s, m, "near"))
        if len(rows) == per * 2: break
    rows += [(s, ids[int(rng_for("r" + s).integers(len(ids)))], "random") for s, _, _ in rows[:per]]; rows = [rows[i] for i in np.random.default_rng(4).permutation(len(rows))]; K = {}
    for b, part in enumerate(np.array_split(np.arange(len(rows)), 3)):
        name = f"twists-{b + 1}"; L = []; K[name] = []
        for j, i in enumerate(part):
            s, m, sort = rows[i]; p = f"p{j + 1:03d}"; L.append(f"{p}\nA: {M[m]['text']}\nB: {R[s]['text']}\n"); K[name].append(dict(pair=p, show=s, myth=m, sort=sort))
        ask(name, words.PROMPT.replace("pairs of television shows. In each pair, A came first and B came later", "pairs of stories. In each pair, A came first and B, a television show, came later").format(n=len(part), pairs="\n".join(L)))
    key("twists", K); print(len(rows))


def vocabulary(): return [t for t in json.load(open(os.path.join(TW, "data", "twists", "vocabulary.json")))["twists"] if t["id"] != "unlisted"]


def statements():
    out = []
    for n, rows in key("twists").items():
        got = {x["pair"]: x for x in answer(n) or []}
        out += [dict(r, twist=got[r["pair"]]["twist"], move=got[r["pair"]]["move"], keeps=got[r["pair"]].get("keeps")) for r in rows if r["pair"] in got]
    return out


def sort():
    X = statements(); book = "\n".join(f"- {t['id']}: {t['name']}. {t['description']}" for t in vocabulary())
    ask("sort-33", coding.SORT.format(book=book, n=len(X), rows="\n".join(f"{i + 1}. {x['move']}" for i, x in enumerate(X)))); print(len(X))


def nmi_test(a, b, n=2000):
    """How far one label tells the other (Cramer's V), against the same labels dealt out at random."""
    a, b = np.unique(a, return_inverse=True)[1], np.unique(b, return_inverse=True)[1]
    def v(a, b):
        T = np.zeros((a.max() + 1, b.max() + 1)); np.add.at(T, (a, b), 1); E = T.sum(1, keepdims=True) * T.sum(0) / T.sum(); return float(np.sqrt(((T - E) ** 2 / E).sum() / T.sum() / max(1, min(T.shape) - 1)))
    g = np.random.default_rng(0); r = v(a, b); d = np.array([v(a, g.permutation(b)) for _ in range(n)]); return dict(n=len(a), v=r, dealt=float(d.mean()), p=float((1 + (d >= r).sum()) / (n + 1)))


ATU = [("animal tales", 1, 299), ("tales of magic", 300, 749), ("religious tales", 750, 849), ("realistic tales", 850, 999), ("stupid ogre", 1000, 1199), ("anecdotes and jokes", 1200, 1999), ("formula tales", 2000, 2399)]


def family(m):
    c = [int(re.match(r"\d+", q["code"])[0]) for q in m["codes"] if q["system"] == "ATU"]; return next((n for n, a, b in ATU if c and a <= c[0] <= b), None)


def same_label(V, lab, n=2000):
    """Do a story's five nearest stories share its label more often than when labels are dealt out?"""
    S = V @ V.T; np.fill_diagonal(S, -9); N = np.argsort(-S, 1)[:, :5]; lab = np.unique(lab, return_inverse=True)[1]; f = lambda l: float((l[N] == l[:, None]).mean()); g = np.random.default_rng(0); d = np.array([f(g.permutation(lab)) for _ in range(n)]); r = f(lab)
    return dict(n=len(lab), shared=r, dealt=float(d.mean()), p=float((1 + (d >= r).sum()) / (n + 1)))


def pool_():
    M = myths(); at = {m["id"]: m for m in M}; odd = {}
    for m in M:
        t = " ".join(m["pilot"]["masked"].values()); w = [x for s in re.split(r"(?<=[.!?:;\"])\s+", t) for x in re.findall(r"\b[A-ZÀ-Þ][\w'’-]+", " ".join(s.split()[1:])) if x != "I"]
        if w: odd[m["id"]] = sorted(set(w))
    sec = {a["id"]: a for f in sorted(glob.glob(os.path.join(ANS, "second-*.json"))) for a in json.load(open(f))}; first = {a["id"]: a for f in sorted(glob.glob(os.path.join(ANS, "writer-*.json"))) for a in json.load(open(f))}
    both = [i for i in sec if i in first]; kept = [i for i in both if sec[i]["keep"] and first[i]["keep"]]; ka = np.mean([bool(sec[i]["keep"]) == bool(first[i]["keep"]) for i in both]); V, W = {}, {}
    for m in MODELS:
        V[m] = parents.unit((lambda A: A - A.mean(0))(pool.embed(m, [x["text"] for x in M]))); W[m] = pool.embed(m, [roster.opening(sec[i]["masked"]["opening"], pool.WORDS) for i in kept]); W[m] = parents.unit(W[m] - pool.embed(m, [x["text"] for x in M]).mean(0))
    S = sum(W[m] @ V[m].T for m in MODELS); ids = [x["id"] for x in M]; place = np.array([1 + int((S[j] > S[j, ids.index(i)]).sum()) for j, i in enumerate(kept)])
    lab = lambda k: dict(agree=float(np.mean([sec[i]["labels"][k] == first[i]["labels"][k] for i in kept])), chance=float(np.mean([[sec[i]["labels"][k] == first[j]["labels"][k] for j in kept] for i in kept])))
    th = lambda i, j: bool(set(sec[i]["labels"]["thompson"]) & set(first[j]["labels"]["thompson"]))
    out = dict(evidence=dict(tag="calculated", method="scripts/myths/tests.py pool. A second writer wrote the sample from the same pages and instructions without seeing the first; both are language models of one family."),
        records=len(M), by_tradition=dict(collections.Counter(m["tradition"] for m in M).most_common()), with_codes=sum(bool(m["codes"]) for m in M), capitalised_words_left_in_masked={"records": len(odd), "list": odd},
        two_writers=dict(sample=len(both), agree_whether_there_is_a_story=float(ka), both_wrote=len(kept), second_finds_first=dict(first_place=float((place == 1).mean()), first_three=float((place <= 3).mean()), median_place=float(np.median(place)), among=len(M), chance_first=1 / len(M)),
            booker=lab("booker"), journey=lab("journey"), thompson_share_a_chapter=dict(agree=float(np.mean([th(i, i) for i in kept])), chance=float(np.mean([[th(i, j) for j in kept] for i in kept])))))
    save("reliable.json", out); print(json.dumps(pool.tidy(out, 2), indent=0, ensure_ascii=False)[:5000])


def kappa(a, b): a, b = np.array(a), np.array(b); return dict(agree=float((a == b).mean()), chance=float(np.mean(a[:, None] == b[None])))


def score():
    from scipy.stats import binomtest
    out = dict(evidence=dict(tag="calculated", method="scripts/myths/tests.py score, from data/myths/asked and the readers' answers in data/myths/answers.json. Readers are language models of one family; agreement between them is not agreement with people."))
    K = key("pick"); rows, lone = [], []
    for n, rs in K.items():
        A = [{x["show"]: x for x in answer(f"{n}-{w}") or []} for w in "ab"]
        for r in rs:
            g = [a.get(r["show"]) for a in A]
            if sum(map(bool, g)) == 1: lone += [(r["list"][x["best"] - 1][0]) for x in g if x]
            if all(g): rows.append(dict(r, best=[r["list"][x["best"] - 1] for x in g], second=[r["list"][x["second"] - 1] for x in g], fit=[x["fit"] for x in g]))
    if rows:
        sorts = ("near show", "random show", "near myth", "random myth"); rate = lambda W: {s: float(np.mean([b[0] == s for r in W for b in r["best"]])) for s in sorts} | {"shows": len(W), "a myth": float(np.mean([b[0].endswith("myth") for r in W for b in r["best"]]))}
        a, b = [r["best"][0][1] for r in rows], [r["best"][1][1] for r in rows]; my = lambda q: [r["best"][q][0].endswith("myth") for r in rows]; kinds = collections.Counter(k for r in rows for k in r["kinds"])
        both = [r for r in rows if r["best"][0][1] == r["best"][1][1]]; nm = sum(b[0] == "near myth" for r in rows for b in r["best"]); rm = sum(b[0] == "random myth" for r in rows for b in r["best"])
        fits = [(b[0].endswith("myth"), f) for r in rows for b, f in zip(r["best"], r["fit"])]
        told = [dict(show=r["child"], stated=STATED[r["child"]], picked=[x[1] for x in r["best"]], listed=any(hit(STATED[r["child"]], x[1]) for x in r["list"]), right=[hit(STATED[r["child"]], x[1]) for x in r["best"]]) for r in rows if r["sort"] == "stated myth"]
        own = [r for r in rows if r["sort"] == "stated show"]
        out["a_pick"] = dict(shows=len(rows), sheets="Shows were dealt to four sheets at random. Only sheets both readers finished are counted; the rest were not read twice.", read_once=dict(shows=len(lone)) | {q: lone.count(q) / max(1, len(lone)) for q in sorts}, chance="each sort fills 4 of 16 places, so 0.25 each and 0.5 for a myth", overall=rate(rows), by_sort={s: rate([r for r in rows if r["sort"] == s]) for s in ("none stated", "stated show", "stated myth")},
            near_against_random_myth=dict(near=nm, random=rm, p=float(binomtest(nm, nm + rm).pvalue) if nm + rm else None), two_readers_same_story=dict(agree=float(np.mean([x == y for x, y in zip(a, b)])), chance=1 / 16), two_readers_same_answer_to_myth_or_show=kappa(my(0), my(1)),
            both_readers_same_story=dict(shows=len(both), a_myth=float(np.mean([r["best"][0][0].endswith("myth") for r in both]))), fit={("myth" if q else "show"): {str(f): sum(1 for z, w in fits if z == q and w == f) for f in range(4)} for q in (False, True)},
            by_kind={k: rate([r for r in rows if k in r["kinds"]]) for k, n in kinds.most_common() if n >= 12}, stated_show_found=dict(shows=len(own), picked=float(np.mean([b[1] in r["parent"] for r in own for b in r["best"]]))), stated_myth=told,
            myths_picked_with_fit_2_or_more=[dict(show=r["child"], myth=b[1], fit=f, by=w) for r in rows for w, (b, f) in enumerate(zip(r["best"], r["fit"])) if b[0].endswith("myth") and f >= 2])
    q = [answer("place-a"), answer("place-b")]
    if all(q):
        K, J = key("place"), json.load(open(os.path.join(OUT, "regions-1.json"))); G = [{x["show"]: x for x in z["shows"]} for z in q]; W = [r for r in K["shows"] if all(r["show"] in z for z in G)]; c = [[K["groups"].get(z[r["show"]]["group"], -1) for r in W] for z in G]; home = [r["order"][0] for r in W]; f = [[z[r["show"]]["fit"] for r in W] for z in G]
        both = [i for i in range(len(W)) if c[0][i] == c[1][i] and min(f[0][i], f[1][i]) >= 1]
        out["b_place"] = dict(shows=len(W), regions=len(K["groups"]), readers=kappa(*c), reader_against_measure=[kappa(x, home) for x in c], where_readers_agree=kappa([c[0][i] for i in both], [home[i] for i in both]) | {"shows": len(both)}, fit=[dict(collections.Counter(map(str, x))) for x in f])
        J["names"] = {str(v): dict(name=q[0]["groups"][k]["name"], drives=q[0]["groups"][k]["drives"], second_reader=q[1]["groups"][k]["name"], evidence=dict(tag="judged", by="a language model, blind", reason="Named from the six masked stories nearest the middle.")) for k, v in K["groups"].items()}
        for r in J["list"]: r["name"] = J["names"][str(r["region"])]["name"]
        save("regions-1.json", J)
    X, s = statements(), [answer("sort-33-a"), answer("sort-33-b")]
    M = {m["id"]: m for m in myths()}
    if all(s):
        for i, x in enumerate(X): x["codes"] = [z.get(str(i + 1), "none") for z in s]; x["id"] = x["codes"][0]
        same = [x for x in X if x["codes"][0] == x["codes"][1] and x["codes"][0] != "none"]; mix = lambda W: {k: v / max(1, len(W)) for k, v in collections.Counter(x["id"] for x in W).most_common()}; T = lambda W: {
            "booker": nmi_test([M[x["myth"]]["labels"]["booker"] for x in W], [x["id"] for x in W]), "thompson_first": nmi_test([(M[x["myth"]]["labels"]["thompson"] or ["?"])[0] for x in W], [x["id"] for x in W]), "journey": nmi_test([M[x["myth"]]["labels"]["journey"] for x in W], [x["id"] for x in W])}
        c = [x["codes"] for x in X]; near = [x for x in same if x["sort"] == "near"]
        real = json.load(open(os.path.join(TW, "data", "twists", "shows.json")))["shows"]; rl = collections.Counter(z["twist"]["id"] for z in real if z.get("twist"))
        out["c_labels"] = dict(pairs=len(X), sorters=kappa([x[0] for x in c], [x[1] for x in c]), no_move_fits=dict(each_sorter=[float(np.mean([x["codes"][q] == "none" for x in X])) for q in (0, 1)], note="near and random are the first sorter's", near=float(np.mean([x["id"] == "none" for x in X if x["sort"] == "near"])), random=float(np.mean([x["id"] == "none" for x in X if x["sort"] == "random"]))), agreed=len(same),
            does_the_myths_label_tell_the_move={"near": T(near), "all": T(same)}, move_mix=dict(near_myth=mix(near), random_myth=mix([x for x in same if x["sort"] == "random"]), show_to_show={k: v / sum(rl.values()) for k, v in rl.most_common()}), statements=[{k: x[k] for k in ("show", "myth", "sort", "keeps", "twist", "move", "codes")} for x in X])
    L = list(M.values()); V = {m: parents.unit((lambda A: A - A.mean(0))(pool.embed(m, [x["text"] for x in L]))) for m in MODELS}; at = {x["id"]: i for i, x in enumerate(L)}; fam = [x["id"] for x in L if family(x)]
    near_lab = lambda ids, f: {m: same_label(V[m][[at[i] for i in ids]], [f(M[i]) for i in ids]) for m in MODELS}; allm = list(at)
    out["c_do_stories_with_one_label_sit_together"] = dict(booker=near_lab(allm, lambda m: m["labels"]["booker"]), thompson_first=near_lab(allm, lambda m: (m["labels"]["thompson"] or ["?"])[0]), tale_type_family=near_lab(fam, family) if len(fam) > 20 else None, tradition=near_lab(allm, lambda m: m["tradition"]), families=dict(collections.Counter(family(M[i]) for i in fam)))
    keepall = {f[:-5]: json.load(open(os.path.join(ANS, f))) for f in sorted(os.listdir(ANS)) if not f.startswith(("writer-", "second-"))}; json.dump(dict(evidence=dict(tag="judged", by="language models, each fresh, told only what data/myths/asked holds", reason="Raw answers, kept so the scores can be recomputed."), answers=keepall), open(os.path.join(OUT, "answers.json"), "w"), ensure_ascii=False)
    save("tests.json", out); short = json.loads(json.dumps(pool.tidy(out, 2))); short.get("c_labels", {}).pop("statements", None); print(json.dumps(short, indent=0, ensure_ascii=False)[:9000])


def voice():
    """Is the gap in voice between the pilot's two arms more than chance? Same texts, model and formula as scripts/propose/voice.py."""
    m = np.load(os.path.join(ROOT, "scripts", "axes", "model.npz")); meta = json.loads(str(m["meta"])); low = collections.Counter(meta["low"]); raw = {x["id"]: x for x in roster.read(None)}; ids = [i for i in meta["ids"] if i in raw]
    P = json.load(open(os.path.join(OUT, "pilot", "pitches.json")))["pitches"]; old = [p["text"] for p in json.load(open(os.path.join(ROOT, "data/generated/round-0.json")))["pitches"] if p["batch"] == "r0-nothing"]
    real = roster.masked([raw[i]["raw"] for i in ids], [raw[i]["world"] for i in ids], low, [raw[i]["title"] for i in ids]); new = roster.masked([p["text"] for p in P] + old, [p["id"] for p in P] + ["old"] * len(old), low)
    E = pool.embed("mpnet", [(t or "something")[:1500] for t in real + new]); n = len(real); G = E[n:n + len(P)]; v = (G @ E[n + len(P):].T).mean(1) - (G @ E[:n].T).mean(1); a = np.array([p["arm"] == "myth" for p in P]); g = np.random.default_rng(0)
    gap = float(v[a].mean() - v[~a].mean()); d = np.array([(lambda q: v[q].mean() - v[~q].mean())(g.permutation(a)) for _ in range(10000)])
    out = dict(evidence=dict(tag="calculated", method=voice.__doc__), myth_parents=float(v[a].mean()), show_parents=float(v[~a].mean()), gap=gap, p=float((1 + (abs(d) >= abs(gap)).sum()) / 10001), each=int(a.sum()))
    save("pilot/voice-gap.json", out); print(out)


def hit(want, got): return any(w == got for w in [want]) if not want.endswith("/") else os.path.exists(os.path.join(OUT, want, got + ".json"))


if __name__ == "__main__": dict(pool=pool_, pick=pick, regions=regions, place=place, twists=twists, sort=sort, score=score, voice=voice)[sys.argv[1]]()
