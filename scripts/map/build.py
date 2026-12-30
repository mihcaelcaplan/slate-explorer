"""The wide map: every show with layer texts, on the Meaning axes.
-> public/data/pool-shows.json, pool-vectors.bin (read by src/core/pool.js) and map.json (positions, lineage), all in one order.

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
        if "shows" in d and "evidence" in d: texts |= d["shows"]; by.add(d["evidence"]["by"])
    missing = [i for i in ids if i not in by_slug]; assert not missing, f"no roster record with a Wikipedia page for {missing}"
    slug = {u: i for i, u in by_slug.items()}; own = [by_slug[i] for i in ids]
    rest = sorted(u for u in texts if u in R and u not in own and sum(bool(texts[u][l].strip()) for l in M.LAYERS) >= 3)      # two layers say too little
    order = own + rest; tier = [0] * len(own) + [1 if u in slug else 2 for u in rest]; shows = [record(u, R[u], slug.get(u)) for u in order]
    for x, i in zip(shows, ids): x["title"] = hand[i]["title"]
    say(f"{len(order)} shows by tier {collections.Counter(tier)}, {len(texts)} with layer texts, left out for fewer than three layers {len([u for u in texts if u not in own]) - len(rest)}")

    joined = [whole(hand[i]["layer_texts"]) for i in ids] + [whole(texts[u]) for u in rest]; e = M.Embedder(M.MODELS[0]); W = np.stack([e(t) for t in joined[:len(ids)]]); X = np.concatenate([W, vectors.embed("minilm", joined[len(ids):], MODEL_DIR, 4).astype(float)]); X /= np.linalg.norm(X, axis=1, keepdims=True); n24 = len(ids)
    say(f"embedded; the two embedders agree to {float((vectors.embed('minilm', joined[:n24], MODEL_DIR, 4) * W).sum(1).min()):.4f}")
    # ---- the axes Meaning has now, rebuilt and checked against the committed picture ----
    mu = W.mean(0); _, _, V = np.linalg.svd(W - mu, full_matrices=False); mid = X.mean(0); _, s, V2 = np.linalg.svd(X - mid, full_matrices=False); total = float(((X - mid) ** 2).sum()); pos, share, off, turn = {}, {}, 0, {}
    for d in (3, 2):
        P = np.array([L["spaces"]["whole"][f"pca{d}"][i] for i in ids]); base = (W - mu) @ V[:d].T; A = np.linalg.lstsq(base, P, rcond=None)[0]; off = max(off, float(np.abs(base @ A - P).max()))
        pos[f"fixed{d}"] = (X - mu) @ V[:d].T @ A; pos[f"fixed{d}"][:n24] = P; share[f"fixed{d}"] = float((((X - mid) @ V[:d].T) ** 2).sum()) / total
        Z = (X - mid) @ V2[:d].T; pos[f"refit{d}"] = M.turn_to(Z, pos[f"fixed{d}"]); share[f"refit{d}"] = float((s[:d] ** 2).sum()) / total; turn[d] = (V[:d].T @ A, np.linalg.lstsq(Z, pos[f"refit{d}"], rcond=None)[0])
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
    res = dict(evidence=ev, families=[n for n, _ in KINDS], family=[sum(1 << k for k, (_, p) in enumerate(KINDS) if re.search(p, t)) for t in g], tier=tier, share=share, radius=radius, check=check, edges=lineage(order), pitches=pitches(mu, mid, turn), **{k: r3(p).ravel().tolist() for k, p in pos.items()})
    dump = lambda o, f: json.dump(M.tidy(o), open(os.path.join(OUT, f), "w"), ensure_ascii=False, separators=(",", ":"))
    dump(dict(evidence=ev, dims=X.shape[1], shows=shows), "pool-shows.json"); B.tofile(os.path.join(OUT, "pool-vectors.bin")); dump(res, "map.json")
    say(f"{len(res['edges'])} lineage edges, {len(res['pitches'])} pitches; " + ", ".join(f"{f} {os.path.getsize(os.path.join(OUT, f)) // 1024} KB" for f in ("pool-shows.json", "pool-vectors.bin", "map.json")))


def pitches(mu, mid, turn):
    """invented pitches with layer texts of their own (data/layers/pitches/*.json), placed on both sets of axes"""
    f = "data/layers/pitches/texts.json"
    if not os.path.exists(os.path.join(ROOT, f)): return []
    T = load(f)["pitches"]; P = [p for p in load("data/proposals/for-map.json")["pitches"] if p["id"] in T]
    X = vectors.embed("minilm", [whole(T[p["id"]]) for p in P], MODEL_DIR, 4).astype(float); X /= np.linalg.norm(X, axis=1, keepdims=True); at = {}
    _ = [at.update({f"fixed{d}": (X - mu) @ turn[d][0], f"refit{d}": (X - mid) @ turn[d][1]}) for d in (3, 2)]
    return [dict(id=p["id"], arm=p["arm"], text=p["text"], lineage=p["lineage"], evidence=p["evidence"], **{k: np.round(v[i] * 1000).astype(int).tolist() for k, v in at.items()}) for i, p in enumerate(P)]


def lineage(order):
    """[child, parent, how, confidence]: how 0 stated by Wikipedia, 1 chosen by a reader, 2 the finder's first"""
    at = {u: i for i, u in enumerate(order)}; out = []
    for e in load("data/twists/graph.json")["edges"]:
        if e.get("how") == "read" and e.get("confidence") == 0: continue      # the reader said it owes nothing to it
        c, p = at.get(e["child"]), at.get(e.get("parent"))
        if c is not None and p is not None and c != p: out.append([c, p, {"stated": 0, "read": 1}.get(e.get("how"), 2), -1 if e.get("confidence") is None else e["confidence"]])
    return out


if __name__ == "__main__": main()
