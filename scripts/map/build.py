"""The wide map: every show with layer texts, on the Meaning axes.
-> public/data/map-myths.json (regions of myth among the shows nearest to them), pool-shows.json, pool-vectors.bin (read by src/core/pool.js) and map.json (families, lineage), all in one order;
map-<whole or layer>.json (positions) and map-<layer>.bin (vectors for the lists by one layer), loaded when picked.

Three pictures of all-MiniLM-L6-v2 vectors, for the five layer texts joined and for each layer alone:
  fixed   PCA, the axes Meaning already had, fitted on the 24 detailed shows. The 24 stay exactly where they were.
  refit   PCA axes fitted on every show here.
  umap    keeps near neighbours together; fixed seed. Distances between groups mean nothing.
Texts of the 24 were written by hand for them; the rest by a model from Wikipedia (data/layers/). Closeness never uses the map.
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


def record(u, d, slug=None):
    """the fields src/core reads; a field with no value is left out"""
    text = d.get("opening_text") or d.get("premise_text") or ""; first = re.split(r"(?<=[.!?])\s+|\n+", text)
    story = next((s for s in first if not source.MAKING.search(s) and len(s.split()) > 6), first[0]).split()
    x = dict(id=u, slug=slug, title=d["title"], year=year(d.get("first_release")), last=year(d.get("last_release")), running=d.get("running") or None, network={"apple": "apple", "hbo": "hbo"}.get(d["_net"], (d.get("network") or d["_net"]).lstrip("_")),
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
    rest = sorted(u for u in texts if u in R and u not in own and sum(bool(texts[u][l].strip()) for l in M.LAYERS) >= 3)      # two layers say too little
    order = own + rest; tier = [0] * len(own) + [1 if u in slug else 2 for u in rest]; shows = [record(u, R[u], slug.get(u)) for u in order]
    for x, i in zip(shows, ids): x["title"] = hand[i]["title"]
    say(f"{len(order)} shows by tier {collections.Counter(tier)}, {len(texts)} with layer texts, left out for fewer than three layers {len([u for u in texts if u not in own]) - len(rest)}")

    said = [hand[i]["layer_texts"] for i in ids] + [texts[u] for u in rest]; n24 = len(ids); emb = lambda t: vectors.embed("minilm", t, MODEL_DIR, 4).astype(float); unit = lambda X: X / np.linalg.norm(X, axis=1, keepdims=True)
    spaces = {"whole": [whole(t) for t in said]} | {l: [t[l].strip() for t in said] for l in M.LAYERS}; X = None; jobs = {}
    for name, t in spaces.items():
        has = np.array([bool(x) for x in t]); V = unit(emb([x for x in t if x])); jobs[name] = (has, V)
        if name == "whole": X = V
    say("embedded"); dump = lambda o, f: json.dump(M.tidy(o), open(os.path.join(OUT, f), "w"), ensure_ascii=False, separators=(",", ":")); r3 = lambda P: np.round(np.asarray(P) * 1000).astype(int)
    for f in glob.glob(os.path.join(OUT, "map-*")): os.remove(f)
    share, off = {}, 0
    with concurrent.futures.ProcessPoolExecutor(4) as pool: flat = {k: v for k, v in zip([(n, d) for n in jobs for d in (3, 2)], pool.map(umap_of, [(jobs[n][1], d) for n in jobs for d in (3, 2)]))}
    say("UMAP done")
    for name, (has, V) in jobs.items():
        at24 = np.flatnonzero(has[:n24]); assert len(at24) == n24, name; W = V[:n24]; mu = W.mean(0); _, _, U = np.linalg.svd(W - mu, full_matrices=False); mid = V.mean(0); _, s, U2 = np.linalg.svd(V - mid, full_matrices=False); total = float(((V - mid) ** 2).sum()); pos, sh = {}, {}
        for d in (3, 2):
            P = np.array([L["spaces"][name][f"pca{d}"][i] for i in ids]); base = (W - mu) @ U[:d].T; A = np.linalg.lstsq(base, P, rcond=None)[0]; off = max(off, float(np.abs(base @ A - P).max()))
            pos[f"fixed{d}"] = (V - mu) @ U[:d].T @ A; pos[f"fixed{d}"][:n24] = P; sh[f"fixed{d}"] = float((((V - mid) @ U[:d].T) ** 2).sum()) / total
            pos[f"refit{d}"] = M.turn_to((V - mid) @ U2[:d].T, pos[f"fixed{d}"]); sh[f"refit{d}"] = float((s[:d] ** 2).sum()) / total
            Z = flat[name, d]; pos[f"umap{d}"] = M.turn_to(Z / np.quantile(np.linalg.norm(Z, axis=1), .98), pos[f"refit{d}"])
        def full(p): q = np.zeros((len(has), p.shape[1])); q[has] = p; return r3(q).ravel().tolist()
        share[name] = sh; dump(dict(radius={k: float(np.quantile(np.linalg.norm(p, axis=1), .98)) for k, p in pos.items()}, share=sh, without=np.flatnonzero(~has).tolist(), **{k: full(p) for k, p in pos.items()}), f"map-{name}.json")
        if name != "whole":     # for the lists by one layer: 128 numbers a show are enough
            Y = unit(V @ U2[:128].T + 0) if len(V) > 128 else V; Q = np.zeros((len(has), Y.shape[1]), np.int8); Q[has] = np.round(Y * 127 / np.abs(Y).max(1, keepdims=True)); Q.tofile(os.path.join(OUT, f"map-{name}.bin"))
    assert off < 0.01, f"the rebuilt axes miss the committed picture by {off}"
    B = np.round(X * 127 / np.abs(X).max(1, keepdims=True)).astype(np.int8)
    g = [" ".join(map(str, R[u].get("genres") or [])).lower() + " " + str(R[u].get("format") or "").lower() + (" anim" if R[u].get("animated") else "") for u in order]
    ev = dict(tag="calculated", method=f"Five layer texts per show joined and embedded with {vectors.MODELS['minilm']['id']}. The texts are judged: by hand for the 24, by {' and '.join(sorted(by))} from the Wikipedia opening and premise for the rest.")
    res = dict(evidence=ev, families=[n for n, _ in KINDS], family=[sum(1 << k for k, (_, p) in enumerate(KINDS) if re.search(p, t)) for t in g], tier=tier, umap=UMAP, layers=M.LAYERS, edges=lineage(order), tone=tone(R, order))
    dump(dict(evidence=ev, dims=X.shape[1], shows=shows), "pool-shows.json"); B.tofile(os.path.join(OUT, "pool-vectors.bin")); dump(res, "map.json"); my = myths(X); of = my.pop("of"); dump(my, "map-myths.json"); dump(cards(R, order) | dict(regions=[dict(name=r["name"], evidence=r["evidence"]) for r in my["regions"]], region=of), "map-cards.json")
    say(f"{len(res['edges'])} lineage edges; " + ", ".join(f"{f} {os.path.getsize(os.path.join(OUT, f)) // 1024} KB" for f in sorted(x for x in os.listdir(OUT) if x.startswith(("pool-", "map")))))


def tone(R, order):
    """wonder and dread as data/tone/shows.json reads them from a show's opening: -1 low, 1 high, 0 cannot say, null not read"""
    d = load("data/tone/shows.json")["shows"]; at = {}
    for u, x in R.items():
        t = d.get(f"{x['_net']}/{x['id']}") or (d.get(x["id"]) if x["_net"] in ("apple", "hbo") else None)
        if t and t.get("title") == x["title"] and t.get("from_opening"): at[u] = t["from_opening"]
    return {f: [{"low": -1, "high": 1}.get(at[u][f]["says"], 0) if u in at else None for u in order] for f in ("wonder", "dread")}


def cards(R, order):
    """what the pinned card adds: makers as the Wikipedia page credits them, and the kind of lead (kinds only, no performers' names)"""
    by = collections.defaultdict(list)
    for n, us in source.makers(R).items():
        for u in us: by[u].append(n)
    cast = {}
    for f in glob.glob(os.path.join(ROOT, "data/cast/*.json")):
        d = json.load(open(f))
        if isinstance(d, dict) and d.get("profile"): cast[d["show"]] = d["profile"]
    slug = {u: d["id"] for u, d in R.items() if d["_net"] in ("apple", "hbo")}; out = []
    for u in order:
        c = cast.get(slug.get(u)); x = dict(makers=sorted(by[u]) or None, lead=[c["first_lead"], c["first_lead_known"], c["shape"]] if c else None); out.append({k: v for k, v in x.items() if v} or 0)
    return dict(evidence=dict(makers=dict(tag="fact", source="the show's Wikipedia page", reason="Read from “created by”, “written by” or “developed by” in its text."), lead=dict(tag="judged", reason="A kind of casting read off the leads before the premiere, by the rules in scripts/reviews/cast.py. Kinds only.")), shows=out)


def myths(X):
    """Regions of myth (data/myths/regions.json), each put where the shows nearest to it are.
    Laid on the axes directly, the myths fall into one heap: the axes are made of what tells shows apart. So nearness is taken in the full
    vectors, shows and myths each measured from their own middle because they are told in different registers, and a region or a myth is
    drawn at the middle of its nearest shows (`near`), whichever picture is chosen. The 88 stories marked ask_first are left out."""
    reg = load("data/myths/regions.json"); ask = {k.split("/", 1)[1] for k, v in load("data/myths/parents.json")["shows"].items() if v["myth"].get("ask_first")}; own = {m: x["region"] for x in reg["list"] for m in x["members"]}
    R = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(ROOT, "data/myths/*/*.json")))]; R = [m for m in R if isinstance(m, dict) and m.get("id") in own and m.get("pilot") and m["id"] not in ask]
    Y = vectors.embed("minilm", [" ".join(m["pilot"]["masked"][k] for k in ("who", "where", "wants", "obstacle", "repeats")) for m in R], MODEL_DIR, 4).astype(float); Y /= np.linalg.norm(Y, axis=1, keepdims=True)
    unit = lambda Z: Z / np.linalg.norm(Z, axis=-1, keepdims=True); S = unit(X - X.mean(0)); Y = unit(Y - Y.mean(0)); g = np.array([own[m["id"]] for m in R]); C = {k: unit(Y[g == k].mean(0)) for k in set(g)}
    out = []
    for x in reg["list"]:
        k = x["region"]; near = np.argsort(-(S @ C[k]))[:40]; mine = np.flatnonzero(g == k); mine = mine[np.argsort(-(Y[mine] @ C[k]))]; n = reg["names"][str(k)]
        out.append(dict(id=k, name=x["name"], drives=n["drives"], evidence=n["evidence"], state=x["state"], pull=x["pull"], pull_if_random=x["pull_if_random"], near=near.tolist(),
                        myths=[dict(title=R[i]["title"], tradition=R[i]["tradition_name"], url=R[i]["wikipedia_url"], opening=R[i]["pilot"]["named"]["opening"], near=np.argsort(-(S @ Y[i]))[:10].tolist()) for i in mine]))
    of = np.argmax(S @ np.array([C[x["region"]] for x in reg["list"]]).T, 1).tolist()
    return dict(of=of, evidence=dict(tag="calculated", method="Masked opening situations of the myths and layer texts of the shows, one embedding model, each kind measured from its own middle; closeness in words, not proof of descent. The regions and their names are from data/myths/regions.json. The openings are judged: written by a language model from one Wikipedia page each."), count=len(R), left_out_ask_first=len(ask), regions=out)


def lineage(order):
    """[child, parent, how, confidence]: how 0 stated by Wikipedia, 1 chosen by a reader, 2 the finder's first"""
    at = {u: i for i, u in enumerate(order)}; out = []
    for e in load("data/twists/graph.json")["edges"]:
        if e.get("how") == "read" and e.get("confidence") == 0: continue      # the reader said it owes nothing to it
        c, p = at.get(e["child"]), at.get(e.get("parent"))
        if c is not None and p is not None and c != p: out.append([c, p, {"stated": 0, "read": 1}.get(e.get("how"), 2), -1 if e.get("confidence") is None else e["confidence"]])
    return out


if __name__ == "__main__": main()
