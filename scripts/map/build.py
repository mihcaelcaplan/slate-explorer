"""The wide map: every show with layer texts, on the Meaning axes.
-> public/data/map-myths.json (regions of myth among the shows nearest to them), pool-shows.json, pool-vectors.bin (read by src/core/pool.js) and map.json (positions, lineage), all in one order.

Two sets of axes, both PCA of all-MiniLM-L6-v2 vectors of the five layer texts joined:
  fixed   the axes Meaning already had, fitted on the 24 detailed shows. The 24 stay exactly where they were.
  refit   axes fitted on every show here.
Texts of the 24 were written by hand for them; the rest by a model from Wikipedia (data/layers/). Closeness never uses the map.
"""
import collections, glob, json, os, re, sys, time, warnings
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

    joined = [whole(hand[i]["layer_texts"]) for i in ids] + [whole(texts[u]) for u in rest]; e = M.Embedder(M.MODELS[0]); W = np.stack([e(t) for t in joined[:len(ids)]]); X = np.concatenate([W, vectors.embed("minilm", joined[len(ids):], MODEL_DIR, 4).astype(float)]); X /= np.linalg.norm(X, axis=1, keepdims=True); n24 = len(ids)
    say(f"embedded; the two embedders agree to {float((vectors.embed('minilm', joined[:n24], MODEL_DIR, 4) * W).sum(1).min()):.4f}")
    # ---- the axes Meaning has now, rebuilt and checked against the committed picture ----
    mu = W.mean(0); _, _, V = np.linalg.svd(W - mu, full_matrices=False); mid = X.mean(0); _, s, V2 = np.linalg.svd(X - mid, full_matrices=False); total = float(((X - mid) ** 2).sum()); pos, share, off = {}, {}, 0
    for d in (3, 2):
        P = np.array([L["spaces"]["whole"][f"pca{d}"][i] for i in ids]); base = (W - mu) @ V[:d].T; A = np.linalg.lstsq(base, P, rcond=None)[0]; off = max(off, float(np.abs(base @ A - P).max()))
        pos[f"fixed{d}"] = (X - mu) @ V[:d].T @ A; pos[f"fixed{d}"][:n24] = P; share[f"fixed{d}"] = float((((X - mid) @ V[:d].T) ** 2).sum()) / total
        Z = (X - mid) @ V2[:d].T; pos[f"refit{d}"] = M.turn_to(Z, pos[f"fixed{d}"]); share[f"refit{d}"] = float((s[:d] ** 2).sum()) / total
    assert off < 0.01, f"the rebuilt axes miss the committed picture by {off}"
    radius = {k: float(np.quantile(np.linalg.norm(p, axis=1), .98)) for k, p in pos.items()}; r3 = lambda P: np.round(np.asarray(P) * 1000).astype(int)

    B = np.round(X * 127 / np.abs(X).max(1, keepdims=True)).astype(np.int8); Y = B / np.linalg.norm(B.astype(float), axis=1, keepdims=True); near = lambda Z: np.argsort(-(Z @ Z.T), 1)[:, 1:11]; a = near(X); overlap = lambda b: float(np.mean([len(set(p) & set(q)) / 10 for p, q in zip(a, b)]))
    keeps = {k: overlap(np.argsort(((p[:, None] - p[None]) ** 2).sum(-1), 1)[:, 1:11]) for k, p in pos.items()} if len(order) < 2500 else {}
    check = dict(axes_rebuilt_within=off, bytes_keep=overlap(near(Y)), picture_keeps=keeps, chance=10 / len(order)); own_twice = [k for k, u in enumerate(own) if u in texts and whole(texts[u])]
    if own_twice:   # the 24 written a second time by the model: does the new text land by the old one?
        T = vectors.embed("minilm", [whole(texts[own[k]]) for k in own_twice], MODEL_DIR, 4); sim = T @ X.T; check["second_text_rank"] = dict(of=len(order), shows=len(own_twice), median=float(np.median([(sim[j] > sim[j, k]).sum() + 1 for j, k in enumerate(own_twice)])), first=int(sum((sim[j] > sim[j, k]).sum() == 0 for j, k in enumerate(own_twice))))
    say(json.dumps(check))
    g = [" ".join(map(str, R[u].get("genres") or [])).lower() + " " + str(R[u].get("format") or "").lower() + (" anim" if R[u].get("animated") else "") for u in order]
    ev = dict(tag="calculated", method=f"Five layer texts per show joined and embedded with {vectors.MODELS['minilm']['id']}. The texts are judged: by hand for the 24, by {' and '.join(sorted(by))} from the Wikipedia opening and premise for the rest.")
    res = dict(evidence=ev, families=[n for n, _ in KINDS], family=[sum(1 << k for k, (_, p) in enumerate(KINDS) if re.search(p, t)) for t in g], tier=tier, share=share, radius=radius, check=check, edges=lineage(order), **{k: r3(p).ravel().tolist() for k, p in pos.items()})
    dump = lambda o, f: json.dump(M.tidy(o), open(os.path.join(OUT, f), "w"), ensure_ascii=False, separators=(",", ":"))
    dump(dict(evidence=ev, dims=X.shape[1], shows=shows), "pool-shows.json"); B.tofile(os.path.join(OUT, "pool-vectors.bin")); dump(res, "map.json"); my = myths(X, pos); dump(my, "map-myths.json"); say(f"{my['count']} myths; how gathered each region's shows are " + ", ".join(f"{r['gathered']:.2f}" for r in my["regions"]))
    say(f"{len(res['edges'])} lineage edges; " + ", ".join(f"{f} {os.path.getsize(os.path.join(OUT, f)) // 1024} KB" for f in ("pool-shows.json", "pool-vectors.bin", "map.json", "map-myths.json")))


def myths(X, pos):
    """Regions of myth (data/myths/regions.json), each put where the shows nearest to it are.
    Laid on the axes directly, the myths fall into one heap: the axes are made of what tells shows apart. So nearness is taken in the full
    vectors, shows and myths each measured from their own middle because they are told in different registers, and a region or a myth is
    drawn at the middle of its nearest shows. `gathered`: how close together those shows are on the map beside as many drawn at random
    (1 = no closer). The 88 stories marked ask_first are left out."""
    reg = load("data/myths/regions.json"); ask = {k.split("/", 1)[1] for k, v in load("data/myths/parents.json")["shows"].items() if v["myth"].get("ask_first")}; own = {m: x["region"] for x in reg["list"] for m in x["members"]}
    R = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(ROOT, "data/myths/*/*.json")))]; R = [m for m in R if isinstance(m, dict) and m.get("id") in own and m.get("pilot") and m["id"] not in ask]
    Y = vectors.embed("minilm", [" ".join(m["pilot"]["masked"][k] for k in ("who", "where", "wants", "obstacle", "repeats")) for m in R], MODEL_DIR, 4).astype(float); Y /= np.linalg.norm(Y, axis=1, keepdims=True)
    unit = lambda Z: Z / np.linalg.norm(Z, axis=-1, keepdims=True); S = unit(X - X.mean(0)); Y = unit(Y - Y.mean(0)); g = np.array([own[m["id"]] for m in R]); C = {k: unit(Y[g == k].mean(0)) for k in set(g)}
    at = lambda near: {k: np.round(p[near].mean(0) * 1000).astype(int).tolist() for k, p in pos.items()}; rng = np.random.default_rng(0); wide = lambda n: float(np.linalg.norm(pos["refit3"][n] - pos["refit3"][n].mean(0), axis=1).mean()); usual = float(np.mean([wide(rng.choice(len(X), 40, replace=False)) for _ in range(200)])); out = []
    for x in reg["list"]:
        k = x["region"]; near = np.argsort(-(S @ C[k]))[:40]; mine = np.flatnonzero(g == k); mine = mine[np.argsort(-(Y[mine] @ C[k]))]; n = reg["names"][str(k)]
        out.append(dict(id=k, name=x["name"], drives=n["drives"], evidence=n["evidence"], state=x["state"], pull=x["pull"], pull_if_random=x["pull_if_random"], near=near.tolist(), gathered=wide(near) / usual, **at(near[:20]),
                        myths=[dict(title=R[i]["title"], tradition=R[i]["tradition_name"], url=R[i]["wikipedia_url"], opening=R[i]["pilot"]["named"]["opening"], **at(np.argsort(-(S @ Y[i]))[:10])) for i in mine]))
    return dict(evidence=dict(tag="calculated", method="Masked opening situations of the myths and layer texts of the shows, one embedding model, each kind measured from its own middle; closeness in words, not proof of descent. The regions and their names are from data/myths/regions.json. The openings are judged: written by a language model from one Wikipedia page each."), count=len(R), left_out_ask_first=len(ask), regions=out)


def lineage(order):
    """[child, parent, how, confidence]: how 0 stated by Wikipedia, 1 chosen by a reader, 2 the finder's first"""
    at = {u: i for i, u in enumerate(order)}; out = []
    for e in load("data/twists/graph.json")["edges"]:
        if e.get("how") == "read" and e.get("confidence") == 0: continue      # the reader said it owes nothing to it
        c, p = at.get(e["child"]), at.get(e.get("parent"))
        if c is not None and p is not None and c != p: out.append([c, p, {"stated": 0, "read": 1}.get(e.get("how"), 2), -1 if e.get("confidence") is None else e["confidence"]])
    return out


if __name__ == "__main__": main()
