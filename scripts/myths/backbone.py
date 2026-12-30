"""The comparative backbone, put together: families, links between stories, regions, and the shows nearest to each family.

  backbone.py regions     group the stories by shared families and by text; writes the naming sheet (asked/region-names.md)
  backbone.py build       motifs.json, links.json, regions.json, map.json, motif-shows.json
No significance tests here. "stated" means a sentence of the page linked says so; "inferred" means a model or a measure of ours does.
"""
import collections, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import map as MP, layers, tags
OUT, ROOT, WORK = layers.OUT, layers.ROOT, layers.WORK; load = lambda f: json.load(open(f)); unit = MP.unit; K = int(os.environ.get('K', 12)); MIX = float(os.environ.get('MIX', .4))     # MIX: weight of shared families against closeness in words
# How the world, the sky and the crops came to be: no show card is helped by "who lives in the moon". They keep their own lists of nearest shows.
COSMIC = {"face-in-the-moon", "sun-and-moon", "world-egg", "world-tree", "parted-parents", "earth-diver", "people-into-stars", "world-from-body", "people-from-clay", "food-from-the-slain", "withdrawn-deity", "storm-god-weapon", "emergence", "origin-of-death", "tower-to-heaven"}
dump = lambda o, f, tight=True: json.dump(o, open(os.path.join(OUT, f), "w"), ensure_ascii=False, **(dict(separators=(",", ":")) if tight else dict(indent=1)))


def base():
    M = {m["id"]: m for m in layers.myths()}; L = load(os.path.join(OUT, "layers.json"))["myths"]; T = load(os.path.join(OUT, "tags.json"))["myths"]; S = load(os.path.join(WORK, "stated.json")); F = load(os.path.join(HERE, "families.json"))["families"]; ids = [i for i in sorted(M) if i in L and i in T]
    mem = {f[0]: {} for f in F}                                   # family -> story -> (strength, stated source or None)
    for i in ids:
        for f, v in T[i]["families"].items(): mem[f][i] = [v, None]
    for f, x in S["families"].items():
        for i, s in x["members"].items():
            if i in M and i in ids: mem[f][i] = [max(1, mem[f].get(i, [0])[0]), s]
    thin = [f[0] for f in F if len(mem[f[0]]) < 3]; F = [f for f in F if f[0] not in thin]; mem = {f[0]: mem[f[0]] for f in F}; print("left out, under three stories:", thin)
    X = np.zeros((len(ids), len(F))); at = {i: k for k, i in enumerate(ids)}
    for k, f in enumerate(F):
        for i, (v, s) in mem[f[0]].items(): X[at[i], k] = v
    W = X * np.log(len(ids) / np.maximum(1, (X > 0).sum(0))); E = MP.emb([MP.whole(L[i]) for i in ids]); G = MP.emb([M[i]["summary"] for i in ids]); c = lambda Z: unit(Z - Z.mean(0))
    return M, L, T, S, F, ids, at, mem, X, unit(W), c(E), c(G)


def regions():
    from sklearn.cluster import KMeans
    M, L, T, S, F, ids, at, mem, X, W, E, G = base(); r20 = lambda Z: unit(Z @ np.linalg.svd(Z, full_matrices=False)[2][:20].T)
    # Families whose stories are alike count as kin, else each motif makes a region of its own and says nothing new.
    H = unit((X.T @ np.hstack([E, G])) / np.maximum(1, X.sum(0))[:, None]); H = unit(H - H.mean(0)); near = np.clip(H @ H.T, 0, None) ** 2; W = unit(unit(W @ near))
    Z = np.hstack([np.sqrt(MIX) * W, np.sqrt((1 - MIX) / 2) * r20(E), np.sqrt((1 - MIX) / 2) * r20(G)]); lab = KMeans(K, n_init=40, random_state=0).fit(Z).labels_; C = np.array([Z[lab == k].mean(0) for k in range(K)])
    order = np.argsort(-np.bincount(lab, minlength=K)); re = {k: n + 1 for n, k in enumerate(order)}; sim = unit(Z) @ unit(C).T; w = np.exp((sim - sim.max(1, keepdims=True)) / .08); w /= w.sum(1, keepdims=True); T_ = []
    J = []
    for k in order:
        I = np.flatnonzero(lab == k); mid = I[np.argsort(-sim[I, k])]; fam = sorted(((X[I, q] > 0).mean() * np.log(len(ids) / max(1, (X[:, q] > 0).sum())), F[q]) for q in range(len(F)))[::-1][:4]
        J.append(dict(region=re[k], members=[ids[i] for i in mid], families=[f[0] for _, f in fam], shares=[int(100 * (X[I, [f[0] for f in F].index(f[0])] > 0).mean()) for _, f in fam]))
        T_.append(f"GROUP {re[k]} ({len(I)} stories). Commonest motifs: {'; '.join(f[1] for _, f in fam)}\n" + "\n".join("- " + M[ids[i]]["summary"] for i in list(mid[:9]) + list(np.random.default_rng(int(k)).choice(mid[9:], 3, False) if len(mid) > 12 else [])))
    json.dump(dict(regions=J, soft={ids[i]: {str(re[k]): round(float(w[i, k]), 2) for k in range(K) if w[i, k] >= .05 or lab[i] == k} for i in range(len(ids))}), open(os.path.join(WORK, "regions-2.json"), "w"))
    open(os.path.join(OUT, "asked", "region-names.md"), "w").write(f"""Below are {K} groups of old stories from many traditions, grouped by shared motifs and by what they are about. For each group you see its commonest
motifs, nine stories from its middle and three from anywhere in it.

Name each group for someone who will see the name on a map beside television shows. "name": three to eight plain words for the situation the stories
share, concrete and true of most of them; no names of gods or peoples, no scholar's terms, no "tales of". "drives": one sentence, at most 25 words,
on what keeps making trouble in such stories. "loose": one short phrase on what in the group does not fit the name. The {K} names must be plainly
different from one another. Read every story; judge only from the texts.

Write a JSON list to the file you were told to write: [ {{ "group": 1, "name": "", "drives": "", "loose": "" }} ]

""" + "\n\n".join(T_) + "\n")
    [print(j["region"], len(j["members"]), list(zip(j["families"], j["shares"])), j["members"][:4]) for j in J]


def build():
    from scipy.optimize import linear_sum_assignment
    M, L, T, S, F, ids, at, mem, X, W, E, G = base(); P = load(os.path.join(OUT, "parents.json"))["shows"]; closed = {i for i in ids if P["myth/" + i]["myth"]["ask_first"]}; J = load(os.path.join(WORK, "regions-2.json")); N = {x["group"]: x for x in load(os.path.join(WORK, "answers", "region-names.json"))}; name = {f[0]: f[1] for f in F}
    page = lambda i: M[i]["page"]["url"]; here = {i: r["region"] for r in J["regions"] for i in r["members"]}
    # ---- families ----
    fams = []
    for f, nm, pages in F:
        m = [dict(id=i, strength=v, how="stated" if s else "inferred", **({"source": s["source"], "page": s["page"]} if s else {})) for i, (v, s) in sorted(mem[f].items(), key=lambda q: (-(q[1][1] is not None), -q[1][0], q[0]))]
        fams.append(dict(id=f, name=nm, description=S["families"][f]["description"], pages=pages, traditions=sorted({M[x["id"]]["tradition"] for x in m}), stated=sum(x["how"] == "stated" for x in m), members=m))
    dump(dict(evidence=dict(families=dict(tag="judged", reason="Which families there are and what they are called is the lane's choice from the comparative pages; the descriptions are a model's, from the openings of those pages."), stated=dict(tag="fact", reason="A sentence of the page linked says the story has this motif; found and checked by scripts/myths/motifs.py, worded by nobody here."), inferred=dict(tag="judged", by="Claude Sonnet", reason="Read from this lane's summary of the story.")), families=fams), "motifs.json", False)
    # ---- links ----
    links = [dict(a=p["a"], b=p["b"], how="stated", kind=p["how"], says=p["says"], sources=[s["source"] for s in p["sources"]]) for p in S["pairs"] if p["a"] in at and p["b"] in at]; had = {(l["a"], l["b"]) for l in links}
    Q = .5 * (W @ W.T) + .25 * (E @ E.T) + .25 * (G @ G.T); tr = np.array([M[i]["tradition"] for i in ids]); Q[tr[:, None] == tr[None]] = -9; strong = (X == 2).astype(float); core = strong @ strong.T; Q[core == 0] = -9; top = [set(np.argsort(-Q[k])[:4]) for k in range(len(ids))]
    for k in range(len(ids)):
        for j in top[k]:
            j = int(j)
            if not (k < j and k in top[j] and Q[k, j] > .55) or (ids[k], ids[j]) in had: continue
            q = min((q for q in range(len(F)) if X[k, q] == 2 and X[j, q] == 2), key=lambda q: (X[:, q] > 0).sum()); says = F[q][1][0].lower() + F[q][1][1:]       # the rarest family they share
            links.append(dict(a=ids[k], b=ids[j], how="inferred", kind="shared motif", says=says, strength=round(float(Q[k, j]), 2)))
    for l in links: l["show"] = l["a"] not in closed and l["b"] not in closed
    dump(dict(evidence=dict(stated=dict(tag="fact", reason="That the page linked compares the two is the fact; the likeness itself is often one scholar's suggestion there. `says` is a model's few words for it, `kind` the strongest thing a sentence claims."), inferred=dict(tag="calculated", method="Different traditions, built on one motif family, and each among the other's four closest by shared families (half) and words (half). Our guess, no scholar's claim."), show=dict(tag="judged", reason="False when either story is marked ask_first.")), links=links), "links.json", False)
    # ---- regions ----
    old = {i: r["region"] for r in load(os.path.join(OUT, "regions-1.json"))["list"] for i in r["members"]}; both = [i for i in ids if i in old]; a, b = sorted(set(old.values())), sorted(set(here.values())); O = np.array([[sum(old[i] == x and here[i] == y for i in both) for y in b] for x in a]); r, c = linear_sum_assignment(-O); stay = int(O[r, c].sum())
    ev = dict(tag="judged", by="Claude Sonnet", reason="Named from the summaries of twelve of its stories and its commonest motifs."); R = []
    for x in J["regions"]:
        n = N[x["region"]]; show = [i for i in x["members"] if i not in closed]
        R.append(dict(region=x["region"], name=n["name"], drives=n["drives"], loose=n["loose"], myths=len(x["members"]), traditions=len({M[i]["tradition"] for i in x["members"]}), families=x["families"], centre=show[:6], members=x["members"]))
    dump(dict(evidence=dict(tag="calculated", method=f"scripts/myths/backbone.py: k-means, {K} groups, on shared motif families ({MIX}) and closeness in words ({1 - MIX:.1f}). The number of groups is a choice. Soft: see `regions` in map.json. The first eight, from masked openings alone, are in regions-1.json."), names={str(x["region"]): dict(name=x["name"], drives=x["drives"], evidence=ev) for x in R}, moved=dict(of=len(both), stayed_in_the_matching_region=stay, moved=len(both) - stay, note="Each old region matched to the new one that keeps most of its stories."), list=R), "regions.json", False)
    # ---- the shows nearest to each family, on engine, question and theme ----
    SH = load(os.path.join(ROOT, "public/data/pool-shows.json"))["shows"]; txt = MP.shows(); hand = {d["id"]: d["layer_texts"] for d in (load(os.path.join(ROOT, "data/shows", f)) for f in sorted(os.listdir(os.path.join(ROOT, "data/shows"))) if f.endswith(".json"))}; rows = [(k, hand.get(s.get("slug")) or (txt.get(s["id"]) or (0, None))[1]) for k, s in enumerate(SH)]; rows = [(k, t) for k, t in rows if t and MP.whole(t)]
    V = MP.emb([MP.whole(t) for _, t in rows]); V = unit(V - V.mean(0)); seen = np.array([i not in closed for i in ids]); ok = [q for q in range(len(F)) if (X[seen, q] > 0).sum() >= 3]; C = unit(np.array([(X[seen, q][:, None] * E[seen]).sum(0) for q in ok])); D = V @ C.T
    # A family is where its stories are and what its description says. Some lie near every show, some shows near every family: both are taken out.
    B_ = MP.emb([f"It is about {F[q][1][0].lower() + F[q][1][1:]}. {S['families'][F[q][0]]['description']}" for q in ok]); D2 = V @ unit(B_ - B_.mean(0)).T; z = lambda D: (D - D.mean(0)) / D.std(0); Z = z(D) + z(D2); Z = z(Z - Z.mean(1, keepdims=True))
    near = {F[q][0]: [rows[k][0] for k in np.argsort(-Z[:, n])[:24]] for n, q in enumerate(ok)}; of = [0] * len(SH)
    card = np.array([F[q][0] not in COSMIC and (X[seen, q] > 0).sum() >= 5 for q in ok]); Y = np.where(card, Z, -9)
    for (k, _), z_ in zip(rows, Y): of[k] = [int(ok[n]) for n in np.argsort(-z_)[:3] if z_[n] > 1.5]        # nothing close, nothing said
    dump(dict(evidence=dict(tag="calculated", method="Engine, question and theme texts of shows and stories, all-MiniLM-L6-v2, each kind from its own middle; a family is the middle of its stories (ask_first left out) and its description, half each. `of`: up to three families per show, none where nothing is close; families about how the world came to be are kept off it. Closeness in words: no claim that a show comes from a story."), order="public/data/pool-shows.json", count=len(SH), first=[SH[0]["id"], SH[-1]["id"]], families=[dict(id=f[0], name=f[1], near=near.get(f[0], [])) for f in F], of=of), "motif-shows.json")
    # ---- map.json ----
    text = lambda i: " ".join(" ".join(M[i]["pilot"]["masked"][k].split()) for k in ("who", "where", "wants", "obstacle", "repeats")); fi = {f[0]: k for k, f in enumerate(F)}
    my = [dict(id=i, title=M[i]["title"], tradition=M[i]["tradition_name"], people=M[i]["people"], url=M[i]["wikipedia_url"] or M[i]["page"]["url"], codes=[f"{q['system']} {q['code']}" for q in M[i]["codes"]], gist=T[i]["gist"], region=here[i], regions=J["soft"][i], motifs={str(fi[f]): v[i][0] for f, v in mem.items() if i in v}, lenses={k: v for k, v in dict(monomyth=T[i]["monomyth"], raglan=T[i]["raglan"], propp=T[i]["propp"], dumezil=T[i]["dumezil"], booker=M[i]["labels"].get("booker")).items() if v}, ask_first=i in closed, care=M[i]["care"], premise=text(i), **L[i]) for i in ids]
    dump(dict(evidence=dict(tag="judged", reason="Texts, gists, region names, lens readings and most motif memberships are by language models; url and codes are facts from the page. `motifs`: index into `families`, 2 built on it, 1 has it; motifs.json says which a source states. `lenses`: numbers of the parts in lenses.json, each that scholar's disputed scheme. `regions`: soft shares. ask_first: stories held by particular peoples, partly restricted, or about real deaths; not to be shown."), families=[dict(id=f["id"], name=f["name"], description=f["description"], stories=len(f["members"]), traditions=len(f["traditions"])) for f in fams], regions=[dict(id=x["region"], name=x["name"], drives=x["drives"], myths=x["myths"], families=x["families"], examples=x["centre"][:4]) for x in R], myths=my), "map.json")
    lk = collections.Counter((l["how"], l["show"]) for l in links); sz = {f: os.path.getsize(os.path.join(OUT, f)) // 1024 for f in ("motifs.json", "links.json", "map.json", "motif-shows.json", "lenses.json")}
    print(len(ids), "stories;", len(F), "families,", sum(len(f["members"]) for f in fams), "memberships,", sum(f["stated"] for f in fams), "stated; families spanning 5+ traditions:", sum(len(f["traditions"]) >= 5 for f in fams)); print("links", dict(lk)); print("regions moved", len(both) - stay, "of", len(both)); print("shows with a family", sum(bool(o) for o in of), "of", len(SH)); print(sz)
    small = [(f["id"], len(f["members"]), len(f["traditions"])) for f in fams if len(f["members"]) < 5]; print("small families", small)
    for t in ("severance", "succession", "the-last-of-us", "ted-lasso", "slow-horses", "silo", "the-penguin", "shrinking", "house-of-the-dragon", "the-white-lotus", "industry", "pluribus"):
        k = next((k for k, s in enumerate(SH) if s.get("slug") == t), None)
        if k is not None: print(t, "->", [F[q][1] for q in of[k]])
    for f in ("descent-underworld", "trickster", "bargain-with-devil", "overthrown-gods", "ill-used-girl", "lost-time", "star-crossed"): print(f, "->", [SH[k]["title"] for k in near.get(f, [])[:6]])
    for l in [l for l in links if l["how"] == "inferred"][:12]: print(l["a"], "~", l["b"], "|", l["says"], l["strength"])


if __name__ == "__main__": dict(regions=regions, build=build)[sys.argv[1]]()
