"""The wide map: every show with layer texts, on the Meaning axes.
-> public/data/map-myths.json (regions of myth among the shows nearest to them), pool-shows.json, pool-vectors.bin (read by src/core/pool.js) and map.json (families, lineage), all in one order;
map-<whole or layer>.json (positions, clusters), map-<whole or layer>-links.bin (pairs as two uint16 each, then a byte of strength per pair) and map-<layer>.bin (vectors for the lists by one layer), loaded when picked.

Three pictures of all-MiniLM-L6-v2 vectors, for the five layer texts joined and for each layer alone:
  fixed   PCA, the axes Meaning already had, fitted on the 24 detailed shows. The 24 stay exactly where they were.
  refit   PCA axes fitted on every show here; across is the axis of widest spread, up the next, depth the third.
  umap    keeps near neighbours together; fixed seed. Distances between groups mean nothing.
Texts of the 24 come from data/shows/, judged in an earlier round; the rest were written by a model from Wikipedia (data/layers/). Closeness never uses the map.
"""
import collections, concurrent.futures, glob, json, os, re, sys, time, warnings
os.environ.setdefault("OMP_NUM_THREADS", "4"); warnings.filterwarnings("ignore")
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..")); OUT = os.path.join(ROOT, "public", "data")
sys.path[:0] = [os.path.join(ROOT, "scripts", p) for p in ("layers", "axes", "embed")]
import source, embed as M
from roster import vectors, MODEL_DIR
# Wikipedia lists hundreds of genre names; these are the families offered as filters. A show can be in several.
KINDS = [("comedy", r"comed|sitcom|satir|parod"), ("crime", r"crime|police|detective|gangster|noir|heist"), ("thriller", r"thriller|suspense|spy|espionage|conspiracy"), ("mystery", r"myster|whodunit"), ("science fiction", r"sci|dystop|apocalyp|space|alternate history|cyberpunk"), ("fantasy", r"fantasy|supernatural|superhero|fairy|paranormal"), ("horror", r"horror|zombie|vampire|slasher"),
         ("romance", r"roman"), ("period", r"histor|period|costume|biograph|\bwar\b|western"), ("family", r"family|children|teen|coming"), ("action", r"action|adventure|martial"), ("medical", r"medical|hospital"), ("legal", r"legal|court|politic"), ("soap", r"soap|melodrama"), ("animation", r"anim"), ("drama", r"drama")]
load = lambda f: json.load(open(os.path.join(ROOT, f)))
year = lambda v: int(str(v)[:4]) if re.match(r"\d{4}", str(v or "")) else None
whole = lambda t: " ".join(t[l].strip() for l in M.LAYERS if t[l].strip())
MEET = ["engine", "character_question", "theme"]     # setting keeps myths and shows apart; on these layers they meet (data/myths/map-check.json)
story = lambda t: " ".join(t[l].strip() for l in MEET if t[l].strip())


OFF = {"https://en.wikipedia.org/wiki/Formula_1:_Drive_to_Survive"}      # a documentary among the pool records
ENDS = load("data/layers/last-year.json")["dates"] if os.path.exists(os.path.join(ROOT, "data/layers/last-year.json")) else {}      # scripts/map/last.py


def record(u, d, slug=None):
    """the fields src/core reads; a field with no value is left out"""
    found = ENDS.get(u, {}); text = d.get("opening_text") or d.get("premise_text") or ""; first = re.split(r"(?<=[.!?])\s+|\n+", text)
    story = next((s for s in first if not source.MAKING.search(s) and len(s.split()) > 6), first[0]).split()
    x = dict(id=u, slug=slug, title=d["title"], year=year(d.get("first_release")), last=year(d.get("last_release")) or found.get("last"), running=d.get("running") or d.get("status_kind") == "running" or found.get("running") or None, network={"apple": "apple", "hbo": "hbo"}.get(d["_net"], (d.get("network") or d["_net"]).lstrip("_")),
             genres=d.get("genres") or None, seasons=d["seasons"] if isinstance(d.get("seasons"), int) else None, episodes=d["episodes"] if isinstance(d.get("episodes"), int) else None, opening=" ".join(story[:35]) + (" …" if len(story) > 35 else ""))
    return {k: v for k, v in x.items() if v not in (None, "", [])}


UMAP = dict(n_neighbors=15, min_dist=0.15, metric="cosine", random_state=7)


def umap_of(job):
    import umap
    V, d = job; return (lambda Z: Z - Z.mean(0))(umap.UMAP(n_components=d, **UMAP).fit_transform(V))


def main():
    t0 = time.time(); say = lambda m: print(f"{time.time() - t0:4.0f}s {m}", flush=True); R = source.records(); by_slug = {d["id"]: u for u, d in R.items() if os.path.exists(os.path.join(ROOT, "data/roster", d["_net"], d["id"] + ".json"))}
    L = load("public/data/layouts.json"); ids = L["shows"]; hand = {i: load(f"data/shows/{i}.json") for i in ids}
    texts, by = {}, set()
    for f in sorted(glob.glob(os.path.join(ROOT, "data/layers/*.json"))):
        d = json.load(open(f))
        if "shows" in d and "evidence" in d: texts |= {u: t for u, t in d["shows"].items() if u not in texts or sum(map(bool, t.values())) > sum(map(bool, texts[u].values()))}; by.add(d["evidence"]["by"])
    missing = [i for i in ids if i not in by_slug]; assert not missing, f"no roster record with a Wikipedia page for {missing}"
    slug = {u: i for i, u in by_slug.items()}; own = [by_slug[i] for i in ids]
    rest = sorted(u for u in texts if u in R and u not in own and u not in OFF and sum(bool(texts[u][l].strip()) for l in M.LAYERS) >= 3)      # two layers say too little
    order = own + rest; tier = [0] * len(own) + [1 if u in slug else 2 for u in rest]; shows = [record(u, R[u], slug.get(u)) for u in order]
    for x, i in zip(shows, ids): x["title"] = hand[i]["title"]
    say(f"{len(order)} shows by tier {collections.Counter(tier)}, {len(texts)} with layer texts, left out for fewer than three layers {len([u for u in texts if u not in own]) - len(rest)}")

    said = [hand[i]["layer_texts"] for i in ids] + [texts[u] for u in rest]; n24 = len(ids); emb = lambda t: vectors.embed("minilm", t, MODEL_DIR, 4).astype(float); unit = lambda X: X / np.linalg.norm(X, axis=1, keepdims=True)
    spaces = {"whole": [whole(t) for t in said]} | {l: [t[l].strip() for t in said] for l in M.LAYERS} | {"story": [story(t) for t in said]}; X = None; jobs = {}
    for name, t in spaces.items():
        has = np.array([bool(x) for x in t]); V = unit(emb([x for x in t if x])); jobs[name] = (has, V)
        if name == "whole": X = V
    say("embedded"); dump = lambda o, f: json.dump(M.tidy(o), open(os.path.join(OUT, f), "w"), ensure_ascii=False, separators=(",", ":")); r3 = lambda P: np.round(np.asarray(P) * 1000).astype(int)
    for f in glob.glob(os.path.join(OUT, "map-*")):
        if not f.endswith("map-layers.json"): os.remove(f)
    for l in M.LAYERS: dump([t[l].strip() for t in said], f"map-{l}-texts.json")      # what placed each show, for the cards
    share, off = {}, 0
    with concurrent.futures.ProcessPoolExecutor(4) as pool: flat = {k: v for k, v in zip([(n, d) for n in jobs for d in (3, 2)], pool.map(umap_of, [(jobs[n][1], d) for n in jobs for d in (3, 2)]))}
    say("UMAP done")
    for name, (has, V) in jobs.items():
        at24 = np.flatnonzero(has[:n24]); assert len(at24) == n24, name; W = V[:n24]; mu = W.mean(0); _, _, U = np.linalg.svd(W - mu, full_matrices=False); mid = V.mean(0); _, s, U2 = np.linalg.svd(V - mid, full_matrices=False); total = float(((V - mid) ** 2).sum()); pos, sh = {}, {}; rows = np.flatnonzero(has)
        for d in (3, 2):
            base = (W - mu) @ U[:d].T; P = np.array([L["spaces"][name][f"pca{d}"][i] for i in ids]) if name in L["spaces"] else base / np.linalg.norm(base, axis=1).max()     # story has no committed picture to match
            A = np.linalg.lstsq(base, P, rcond=None)[0]; off = max(off, float(np.abs(base @ A - P).max()))
            pos[f"fixed{d}"] = (V - mu) @ U[:d].T @ A; pos[f"fixed{d}"][:n24] = P; sh[f"fixed{d}"] = float((((V - mid) @ U[:d].T) ** 2).sum()) / total
            pos[f"refit{d}"] = (V - mid) @ U2[:d].T * facing(name, V, U2[:3], rows, order)[:d]; sh[f"refit{d}"] = float((s[:d] ** 2).sum()) / total
            Z = flat[name, d]; pos[f"umap{d}"] = M.turn_to(Z / np.quantile(np.linalg.norm(Z, axis=1), .98), pos[f"refit{d}"])
        def full(p): q = np.zeros((len(has), p.shape[1])); q[has] = p; return r3(q).ravel().tolist()
        share[name] = sh; dump(dict(radius={k: float(np.quantile(np.linalg.norm(p, axis=1), .98)) for k, p in pos.items()}, share=sh, axes=axes(name, pos, has, order), without=np.flatnonzero(~has).tolist(), **{k: full(p) for k, p in pos.items()}, clusters=clusters(V, has, [spaces[name][i] for i in range(len(has))], [R[u].get("genres") or [] for u in order])), f"map-{name}.json")
        if name != "whole":     # for the lists by one layer: 128 numbers a show are enough
            Y = unit(V @ U2[:128].T + 0) if len(V) > 128 else V; Q = np.zeros((len(has), Y.shape[1]), np.int8); Q[has] = np.round(Y * 127 / np.abs(Y).max(1, keepdims=True)); Q.tofile(os.path.join(OUT, f"map-{name}.bin"))
    for name, (has, V) in jobs.items():      # links: pairs of near neighbours, a byte of strength each
        near, sim = neighbours(V); rows = np.flatnonzero(has); best = {}
        for i in range(len(V)):
            for j in near[i]: best[(min(i, j), max(i, j))] = float(sim[i, j]) + (0.04 if i in near[j] else 0)      # chosen by both: a little stronger
        pairs = sorted(best, key=lambda q: -best[q]); x = np.array([best[q] for q in pairs]); order_ = np.arange(len(x))[::-1] / max(1, len(x) - 1)      # strength is the rank among all links, so every layer uses the whole scale
        with open(os.path.join(OUT, f"map-{name}-links.bin"), "wb") as f: f.write(rows[np.array(pairs)].astype("<u2").tobytes()); f.write(np.round(order_ * 255).astype(np.uint8).tobytes())
    assert off < 0.01, f"the rebuilt axes miss the committed picture by {off}"
    B = np.round(X * 127 / np.abs(X).max(1, keepdims=True)).astype(np.int8)
    g = [" ".join(map(str, R[u].get("genres") or [])).lower() + " " + str(R[u].get("format") or "").lower() + (" anim" if R[u].get("animated") else "") for u in order]
    ev = dict(tag="calculated", method=f"Five layer texts per show joined and embedded with {vectors.MODELS['minilm']['id']}. The texts are judged: in an earlier round for the 24 (data/shows), by {' and '.join(sorted(by))} from the Wikipedia opening and premise for the rest.")
    res = dict(evidence=ev, families=[n for n, _ in KINDS], family=[sum(1 << k for k, (_, p) in enumerate(KINDS) if re.search(p, t)) for t in g], tier=tier, umap=UMAP, layers=[*M.LAYERS, "story"], rank=ranks(R, order), edges=lineage(order), **tone(R, order))
    dump(dict(evidence=ev, dims=X.shape[1], shows=shows), "pool-shows.json"); B.tofile(os.path.join(OUT, "pool-vectors.bin")); dump(res, "map.json"); my = myths(jobs, order); of = my.pop("of"); dump(my, "map-myths.json"); dump(cards(R, order) | dict(regions=[dict(name=r["name"], evidence=r["evidence"]) for r in my["regions"]], region=of, motifs=[x["name"] for x in my["families"]], motif=my["motif_of"], motif_evidence=my["motif_evidence"]), "map-cards.json")
    say(f"{len(res['edges'])} lineage edges; " + ", ".join(f"{f} {os.path.getsize(os.path.join(OUT, f)) // 1024} KB" for f in sorted(x for x in os.listdir(OUT) if x.startswith(("pool-", "map")))))


NAMES = "data/layers/axis-names.json"      # written by scripts/map/axes.py


def facing(name, V, U, rows, order):
    """which way each PCA axis points: so that the shows that named its low end lie low, else (no name yet) so that its largest number is positive"""
    said = load(NAMES)["axes"] if os.path.exists(os.path.join(ROOT, NAMES)) else {}; at = {order[r]: k for k, r in enumerate(rows)}; Z = V @ U.T; out = []
    for k in range(3):
        a = said.get(f"{name}/refit3/{k}"); side = np.mean([Z[at[u], k] for u in a["high"]["shows"] if u in at]) - np.mean([Z[at[u], k] for u in a["low"]["shows"] if u in at]) if a else U[k][np.abs(U[k]).argmax()]
        out.append(1.0 if side > 0 else -1.0)
    return np.array(out)


def axes(name, pos, has, order):
    """The words at the two ends of each axis, and the shows that gave them, from the names file. PCA pictures only: the directions of UMAP mean nothing.
    An axis whose ends have moved since (its shows no longer lie apart) loses its name."""
    if not os.path.exists(os.path.join(ROOT, NAMES)): return {}
    said = load(NAMES)["axes"]; at = {order[r]: k for k, r in enumerate(np.flatnonzero(has))}; row = {u: i for i, u in enumerate(order)}; out = {}
    for pic in ("refit3", "refit2", "fixed3", "fixed2"):
        out[pic] = []
        for k in range(int(pic[-1])):
            a = said.get(f"{name}/{'refit3' if pic == 'refit2' else pic}/{k}"); lo, hi = ([pos[pic][at[u], k] for u in a[e]["shows"] if u in at] if a else [] for e in ("low", "high"))
            ok = bool(a and a["clear"] and lo and hi and np.mean(hi) - np.mean(lo) > 2 * pos[pic][:, k].std())
            out[pic].append(dict(clear=ok, right=a and a["right"], of=a and a["of"], **{e: dict(word=a[e]["word"] if ok else None, shows=[row[u] for u in a[e]["shows"] if u in at]) for e in ("low", "high") if a}))
    return out


def neighbours(V, k=4):
    """the k nearest of each show in the full vectors"""
    sim = V @ V.T; np.fill_diagonal(sim, -1); return np.argsort(-sim, 1)[:, :k].tolist(), sim


TOLD = set("comedy comedies drama dramas television story starts when main character characters question whether season seasons episode episodes each trouble comes from about asks tone series show shows their they them that this with have into while what more than must being other others where which only after before over does doing between both keep keeps still like will between can".split())


def clusters(V, has, texts, genres):
    """Groups in the full vectors of one layer, not on the picture: 40 by k-means, gathered into 8 by Ward's method, and split into some 300: every group lies wholly inside one of the step above. Each is named by the genre and
    the words that set it apart from the rest (share inside, times the log of how much more common that is than overall)."""
    from sklearn.cluster import KMeans, AgglomerativeClustering
    C = V - V.mean(0); _, _, U = np.linalg.svd(C, full_matrices=False); Z = C @ U[:50].T; k = KMeans(40, n_init=4, random_state=7).fit(Z); up = AgglomerativeClustering(8).fit_predict(k.cluster_centers_)
    small = np.full(len(has), -1); small[has] = k.labels_; big = np.where(small >= 0, up[small], -1); sizes = np.bincount(big[big >= 0], minlength=8); new = np.empty(8, int); new[np.argsort(-sizes)] = np.arange(8); big = np.where(big >= 0, new[big], -1)
    tidy = lambda g: re.sub(r" (?:(?:television|tv) )?series$", "", str(g).lower()).strip(); G = [{tidy(x) for x in g} for g in genres]
    W = [{w for w in re.findall(r"[a-z]{4,}", t.lower()) if w not in TOLD} for t in texts]; W = [{(w[:-1] if w.endswith("s") and not w.endswith("ss") and len(w) > 4 else w) for w in x} for x in W]
    said = collections.defaultdict(collections.Counter); _ = [said[w[:-1] if w.endswith("s") and not w.endswith("ss") and len(w) > 4 else w].update([w]) for t in texts for w in re.findall(r"[a-z]{4,}", t.lower())]; full = lambda w: said[w].most_common(1)[0][0]      # the commonest spelling of each word
    allG, allW = (collections.Counter(x for i, s in enumerate(X) if has[i] for x in s) for X in (G, W)); n = int(has.sum())
    def best(X, all_, rows, least):
        c = collections.Counter(x for i in rows for x in X[i]); return sorted((x for x in c if all_[x] >= least and c[x] > 2), key=lambda x: -(c[x] / len(rows)) * np.log((c[x] / len(rows)) / (all_[x] / n)))
    def name(rows):
        g = best(G, allG, rows, 5)[:1]; w = [x for x in best(W, allW, rows, 8) if not g or x[:5] not in g[0]]; w = w[:1] + [x for x in w[1:6] if x[:5] != w[0][:5]][:1]; return (g[0] if g else "shows") + (f": {', '.join(map(full, w))}" if w else "")
    tiny = np.full(len(has), -1); n_tiny = 0; at = np.flatnonzero(has)      # third step: each of the 40 split again, about twelve shows a piece
    for j in range(40):
        own = np.flatnonzero(k.labels_ == j); parts = max(1, round(len(own) / 12)); lab = KMeans(parts, n_init=2, random_state=7).fit_predict(Z[own]) if parts > 1 else np.zeros(len(own), int); tiny[at[own]] = lab + n_tiny; n_tiny += parts
    return dict(big=big.tolist(), small=small.tolist(), tiny=tiny.tolist(), names=dict(tiny=[name(np.flatnonzero(tiny == j)) for j in range(n_tiny)], big=[name(np.flatnonzero(big == j)) for j in range(8)], small=[name(np.flatnonzero(small == j)) for j in range(40)]))


def ranks(R, order):
    """0 for the show whose name matters most: the 24, then by scripts/layers/source.py known()"""
    k = source.known(R); at = np.argsort([-(1000 if i < 24 else 0) - k[u] for i, u in enumerate(order)], kind="stable"); r = np.empty(len(order), int); r[at] = np.arange(len(order)); return r.tolist()


def tone(R, order):
    """wonder and dread as data/tone/shows.json reads them from a show's opening. tone: -1 low, 1 high, 0 cannot say, null not read; feel: the
    likely value in hundredths, 0 being the middle of the Apple and HBO rosters"""
    d = load("data/tone/shows.json")["shows"]; at = {}
    for u, x in R.items():
        t = d.get(f"{x['_net']}/{x['id']}") or (d.get(x["id"]) if x["_net"] in ("apple", "hbo") else None)
        if t and t.get("title") == x["title"] and t.get("from_opening"): at[u] = t["from_opening"]
    each = lambda get: {f: [get(at[u][f]) if u in at else None for u in order] for f in ("wonder", "dread")}
    return dict(tone=each(lambda x: {"low": -1, "high": 1}.get(x["says"], 0)), feel=each(lambda x: round(100 * x["likely"])))


def cards(R, order):
    """what the pinned card adds: makers as the Wikipedia page credits them"""
    by = collections.defaultdict(list)
    for n, us in source.makers(R).items():
        for u in us: by[u].append(n)
    out = [dict(makers=sorted(by[u])) if by[u] else 0 for u in order]
    return dict(evidence=dict(makers=dict(tag="fact", source="the show's Wikipedia page", reason="Read from “created by”, “written by” or “developed by” in its text.")), shows=out)


CLOSE = 0.45      # chosen by looking: ER fell under the great flood at 0.25, 2 Broke Girls under the greedy one punished at 0.41; from here most matches make sense


def myths(jobs, order):
    """Regions of myth (data/myths/map.json) and single myths, put among the shows nearest to them on what drives the story: engine, question
    and theme. Laid straight on the axes they would fall into one heap, for their settings are unlike any show's. Shows and myths are each
    measured from their own middle. The stories marked ask_first are left out."""
    d = load("data/myths/map.json"); M_ = [m for m in d["myths"] if not m["ask_first"]]; ask = len(d["myths"]) - len(M_); reg = load("data/myths/regions.json"); unit = lambda Z: Z / np.linalg.norm(Z, axis=-1, keepdims=True)
    told = {m["id"]: m for m in (json.load(open(f)) for f in sorted(glob.glob(os.path.join(ROOT, "data/myths/*/*.json")))) if isinstance(m, dict) and m.get("pilot")}; near = {}; of = None; C = None; own = None
    for name in ("story", *MEET):
        has, V = jobs[name]; rows = np.flatnonzero(has); t = [story(m) if name == "story" else m[name].strip() for m in M_]; ok = [i for i, x in enumerate(t) if x]
        Y = vectors.embed("minilm", [t[i] for i in ok], MODEL_DIR, 4).astype(float); Y = unit(unit(Y) - unit(Y).mean(0)); S = unit(V - V.mean(0)); near[name] = {i: rows[np.argsort(-(S @ y))[:5]].tolist() for i, y in zip(ok, Y)}
        if name == "story":
            drawn = [[k for k, v in M_[i]["motifs"].items() if v == 2] or list(M_[i]["motifs"]) for i in ok]; F = np.array([unit(Y[[str(k) in q for q in drawn]].mean(0)) for k in range(len(d["families"]))]); fits = np.full((len(has), len(F)), -1.0); fits[rows] = S @ F.T      # how close each show lies to the middle of each motif's stories
            told_of = [f"It is about {x['name'][0].lower() + x['name'][1:]}. {x['description']}" for x in d["families"]]; T_ = unit(vectors.embed("minilm", told_of, MODEL_DIR, 4).astype(float)); by_story = np.array([[M_[i]["motifs"].get(str(k), 0) for k in range(len(F))] for i in ok]); z = lambda A: (A - A.mean(0)) / A.std(0)
            Z_ = z(S @ unit(by_story.T @ Y).T) + z(S @ unit(T_ - T_.mean(0)).T); Z_ = z(Z_ - Z_.mean(1, keepdims=True))      # as scripts/myths/backbone.py does it: what lies near everything is taken out
            own = rows; share = np.array([[M_[i]["regions"].get(str(x["id"]), 0) for x in d["regions"]] for i in ok]); C = unit(share.T @ Y); score = S @ C.T; of = np.full(len(has), -1); of[rows] = score.argmax(1); best = [rows[np.argsort(-score[:, k])[:40]].tolist() for k in range(len(d["regions"]))]; fit = {i: float(Y[j] @ C[[x["id"] for x in d["regions"]].index(M_[i]["region"])]) for j, i in enumerate(ok)}
    shows = load("data/myths/motif-shows.json"); on_cards = {k for x in shows["of"] if x for k in x}      # families about how the world came to be are kept off the cards; made here again because that file follows one order of shows
    rows = own; reach = [rows[np.argsort(-Z_[:, k])[:24]].tolist() for k in range(len(F))]; of3 = [[]] * len(has)
    for r, z_ in zip(rows, Z_): of3[r] = [k for k in np.argsort(-z_).tolist() if k in on_cards and z_[k] > 1.5][:3]
    close = [sorted((k for k in x if fits[i, k] >= CLOSE), key=lambda k: -fits[i, k])[:2] for i, x in enumerate(of3)]; here = {m["id"]: i for i, m in enumerate(M_)}; pairs = [x for x in load("data/myths/links.json")["links"] if x["show"] and x["a"] in here and x["b"] in here]
    lens = load("data/myths/lenses.json")
    out = []
    for k, x in enumerate(d["regions"]):
        mine = sorted((i for i, m in enumerate(M_) if m["region"] == x["id"]), key=lambda i: -fit.get(i, -1))
        out.append(dict(id=x["id"], name=x["name"], drives=x["drives"], evidence=reg["names"][str(x["id"])]["evidence"], near=best[k], myths=[dict(id=M_[i]["id"], gist=M_[i]["gist"], motifs={int(a): b for a, b in M_[i]["motifs"].items()}, lenses=M_[i]["lenses"], title=M_[i]["title"], tradition=told[M_[i]["id"]]["tradition_name"], url=M_[i]["url"], opening=told[M_[i]["id"]]["pilot"]["named"]["opening"], near={n: v[i] for n, v in near.items() if i in v}) for i in mine]))
    if os.environ.get("CHECK"): json.dump(dict(order=order, of=of3, reach=reach), open(os.environ["CHECK"], "w"))
    return dict(of=of.tolist(), evidence=dict(tag="calculated", method="Engine, question and theme texts of myths and shows, one embedding model, each kind measured from its own middle; closeness in words, not proof of descent. Texts and regions are from data/myths; the texts are judged, written by a language model from one Wikipedia page each."), count=len(M_), left_out_ask_first=ask, regions=out, motif_of=close, motif_evidence=shows["evidence"],
                families=[dict(name=x["name"], description=x["description"], near=n) for x, n in zip(d["families"], reach)], links=[dict(a=x["a"], b=x["b"], stated=x["how"] == "stated", kind=x["kind"], says=x["says"], source=(x.get("sources") or [None])[0]) for x in pairs], link_evidence=load("data/myths/links.json")["evidence"],
                lenses=[{k: x.get(k) for k in ("id", "name", "who", "says", "objection", "source", "parts")} for x in lens["lenses"] if x["used"].startswith("scored")], lens_evidence=lens["evidence"])


def lineage(order):
    """[child, parent, how, confidence]: how 0 stated by Wikipedia, 1 chosen by a reader, 2 the finder's first"""
    at = {u: i for i, u in enumerate(order)}; out = []
    for e in load("data/twists/graph.json")["edges"]:
        if e.get("how") == "read" and e.get("confidence") == 0: continue      # the reader said it owes nothing to it
        c, p = at.get(e["child"]), at.get(e.get("parent"))
        if c is not None and p is not None and c != p: out.append([c, p, {"stated": 0, "read": 1}.get(e.get("how"), 2), -1 if e.get("confidence") is None else e["confidence"]])
    return out


if __name__ == "__main__": main()
