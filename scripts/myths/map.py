"""Myths as a layer on the Meaning map, and what a set of liked shows sits near.

  map.py build [layer files of shows]     data/myths/map.json, and checks in data/myths/map-check.json (default: data/layers/*.json)
  map.py taste <show> <show> ...          the regions of stories nearest to these shows, with a few examples from each
The space is Meaning's: the five layer texts joined, all-MiniLM-L6-v2. Shows and myths are each centred on their own mean, so that
"further from every show" does not count as a difference between stories.
"""
import collections, glob, json, os, re, sys, unicodedata
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..")); OUT = os.path.join(ROOT, "data", "myths"); sys.path[:0] = [os.path.join(ROOT, "scripts", "axes"), HERE]
from roster import vectors, MODEL_DIR
import layers
LAYERS = layers.LAYERS; whole = lambda t: " ".join(t[l].strip() for l in LAYERS if t.get(l, "").strip()); unit = lambda X: X / np.maximum(1e-9, np.linalg.norm(X, axis=1, keepdims=True)); SOFT = .08
load = lambda f: json.load(open(f)); emb = lambda T, m="minilm": unit(vectors.embed(m, T, MODEL_DIR, 4).astype(float)); plain = lambda t: re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()).strip()


def shows(files=None):
    """{id: (title, joined text)}: the 24 by hand, and every show with layer texts (keyed by Wikipedia address)"""
    out = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "data/shows/*.json"))): d = load(f); out[d["id"]] = (d["title"], whole(d["layer_texts"]))
    for f in files or sorted(glob.glob(os.path.join(ROOT, "data/layers/*.json"))):
        d = load(f)
        if "shows" in d and "evidence" in d:
            for u, t in d["shows"].items():
                if sum(bool(t[l].strip()) for l in LAYERS) >= 3: out[u] = (re.sub(r"_", " ", u.rsplit("/", 1)[1]), whole(t))
    return out


def same(S, lab, k=5, n=1000):
    N = np.argsort(-S, 1)[:, 1:k + 1]; lab = np.unique(lab, return_inverse=True)[1]; f = lambda l: float((l[N] == l[:, None]).mean()); g = np.random.default_rng(0); d = [f(g.permutation(lab)) for _ in range(n)]
    return dict(shared=round(f(lab), 3), dealt=round(float(np.mean(d)), 3))


def soft(X, C):
    s = X @ C.T; w = np.exp((s - s.max(1, keepdims=True)) / SOFT); return w / w.sum(1, keepdims=True)


def place():
    J, L = load(os.path.join(OUT, "regions.json")), load(os.path.join(OUT, "layers.json"))["myths"]; P = load(os.path.join(OUT, "parents.json"))["shows"]; M = {m["id"]: m for m in layers.myths()}; ids = sorted(L); at = {i: r["region"] for r in J["list"] for i in r["members"]}; lab = np.array([at[i] for i in ids]); X = emb([whole(L[i]) for i in ids]); mu = X.mean(0)
    Y = unit(X - mu); regs = [r["region"] for r in J["list"]]; C = np.array([unit(Y[lab == r].mean(0)[None])[0] for r in regs]); return J, L, P, M, ids, lab, X, mu, Y, regs, C


def build(files):
    J, L, P, M, ids, lab, X, mu, Y, regs, C = place(); W = soft(Y, C); T = shows(files); keys = list(T); S = emb([T[k][1] for k in keys]); chk = dict(shows=len(keys), myths=len(ids))
    # Do myths and shows mix, or does each sit among its own kind because of how it is told?
    A = np.vstack([S, X]); kind = np.r_[np.zeros(len(S)), np.ones(len(X))]; N = np.argsort(-(A @ A.T), 1)[:, 1:11]; mix = lambda k: float((kind[N[kind == k]] != k).mean()); B = np.vstack([unit(S - S.mean(0)), Y]); N2 = np.argsort(-(B @ B.T), 1)[:, 1:11]
    chk["mixing"] = dict(note="Share of a point's ten nearest that are of the other kind; expected if style and subject did not matter. Centred: each kind moved to its own mean.", show=mix(0), show_expected=len(X) / (len(A) - 1), myth=mix(1), myth_expected=len(S) / (len(A) - 1), show_centred=float((kind[N2[kind == 0]] == 1).mean()), myth_centred=float((kind[N2[kind == 1]] == 0).mean()))
    chk["regions_hold_here"] = {m: same((lambda Z: unit(Z - Z.mean(0)) @ unit(Z - Z.mean(0)).T)(emb([whole(L[i]) for i in ids], m)), lab) for m in ("minilm", "bge-small", "mpnet")}; chk["myth_in_its_own_region"] = float((np.array(regs)[W.argmax(1)] == lab).mean())
    chk["tradition_shared"] = same(Y @ Y.T, [M[i]["tradition"] for i in ids])
    from sklearn.cluster import KMeans; from sklearn.metrics import adjusted_rand_score as ari
    g = np.random.default_rng(1); U = np.linalg.svd(Y, full_matrices=False); Z = unit(Y @ U[2][:20].T); km = lambda Q, s=0: KMeans(len(regs), n_init=10, random_state=s).fit(Q).labels_; full = km(Z); q = [ari(full[x], km(Z[x], n)) for n in range(8) for x in [np.sort(g.permutation(len(Z))[:int(len(Z) * .8)])]]
    chk["regrouped_from_layers"] = dict(agrees_with_regions=float(ari(full, lab)), kept_without_a_fifth=float(np.mean(q)), note="0 chance, 1 the same")
    text = lambda i: re.sub(r"\s+", " ", " ".join(M[i]["pilot"]["masked"][k] for k in ("who", "where", "wants", "obstacle", "repeats")))
    rows = [dict(id=i, title=M[i]["title"], tradition=M[i]["tradition_name"], people=M[i]["people"], url=M[i]["wikipedia_url"], codes=[f"{c['system']} {c['code']}" for c in M[i]["codes"]], region=int(lab[j]), regions={str(r): round(float(W[j, q]), 2) for q, r in enumerate(regs) if W[j, q] >= .05}, ask_first=P["myth/" + i]["myth"]["ask_first"], care=M[i]["care"], premise=text(i), **L[i]) for j, i in enumerate(ids)]
    R = [dict(id=r["region"], name=r["name"], drives=J["names"][str(r["region"])]["drives"], state=r["state"], pull=round(r["pull"], 2), myths=r["myths"], examples=r["centre"][:4]) for r in J["list"]]
    json.dump(dict(evidence=dict(tag="judged", reason="Texts and region names are written by language models; url and codes are facts from the page; region membership, shares and pull are calculated by scripts/myths/map.py and tests.py. The borders are soft: `regions` gives each story's shares. ask_first: stories held by particular peoples, partly restricted, or about real deaths; the lane's caution."), regions=R, myths=rows), open(os.path.join(OUT, "map.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    json.dump(dict(evidence=dict(tag="calculated", method="scripts/myths/map.py build"), **chk), open(os.path.join(OUT, "map-check.json"), "w"), indent=1); print(json.dumps(chk, indent=0)); print(os.path.getsize(os.path.join(OUT, "map.json")) // 1024, "KB")


def near(S, mean, T):
    """regions by share for each liked show, averaged: several tastes stay several, nothing is averaged before it is placed"""
    J, L, P, M, ids, lab, X, mu, Y, regs, C = place(); V = unit(S - mean); W = soft(V, C); base = soft(unit(T - mean), C).mean(0); w = W.mean(0); out = []
    for q in np.argsort(-w / base):
        r = next(x for x in J["list"] if x["region"] == regs[q]); I = np.flatnonzero(lab == regs[q]); s = (V @ Y[I].T).max(0); out.append(dict(region=r["name"], share=float(w[q]), usual=float(base[q]), stories=[M[ids[I[k]]]["title"] + f" ({M[ids[I[k]]]['tradition_name']})" for k in np.argsort(-s)[:3]]))
    return out


def taste(asked, files=None):
    T = shows(files); keys = list(T); S = emb([T[k][1] for k in keys]); pick = []
    for a in asked:
        hit = [i for i, k in enumerate(keys) if a == k or plain(a) in (plain(k), plain(T[k][0]))]
        if hit: pick.append(hit[0])
        else: print("no layer texts for:", a)
    if not pick: return
    print("Liked:", "; ".join(T[keys[i]][0] for i in pick))
    for r in near(S[pick], S.mean(0), S): print(f"{r['share'] / r['usual']:4.1f}x usual ({r['share']:.0%})  {r['region']}: {'; '.join(r['stories'])}")


if __name__ == "__main__":
    a = sys.argv[1:]; f = [x for x in a[1:] if x.endswith(".json")]
    build(f) if a[0] == "build" else taste([x for x in a[1:] if not x.endswith(".json")], f)
