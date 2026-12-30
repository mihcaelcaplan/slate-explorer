"""Main directions of each layer's space, for the Space tab. Needs only numpy and the files under public/data.
-> public/data/space.json (share of the differences and words per axis) and space-directions.bin (Int16 unit directions; K per layer, one layer after another)
The directions, not the shows' positions, are stored: the browser has the full vectors already, and with the directions it can turn from these axes into any other
frame of the same space. Directions 1 to 3 are the axes of the Meaning map (checked below against map-<layer>.json) and keep its words.
Words for the axes beyond the third come from data/space/axis-names.json (scripts/space/names.py). Axes change places and drift when shows are added, so words
follow the axis itself, not its number: an axis gets them only if the 400 shows of data/space/axis-marks.json still lie along it as they did when the words were
tested (correlation of at least HOLDS); otherwise it shows an example at each end.
space.json also keeps a fingerprint of the show order and of every vector file it was made from; check.mjs and the tab itself refuse to go on when they differ.
After every rebuild of the map: sh scripts/space/build.sh"""
import json, os, zlib
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); D = os.path.join(ROOT, "public", "data"); K = 12; HOLDS = .9
load = lambda f: json.load(open(os.path.join(D, f)))
LAYERS = ["whole", *load("map.json")["layers"]]


def vectors(layer, n):
    V = np.fromfile(os.path.join(D, "pool-vectors.bin" if layer == "whole" else f"map-{layer}.bin"), np.int8).reshape(n, -1).astype(float); return V / np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-9)


def prints():
    """crc32 of the show order and of each vector file"""
    crc = lambda f: zlib.crc32(open(os.path.join(D, f), "rb").read())
    return dict(shows=len(load("pool-shows.json")["shows"]), order=zlib.crc32("\n".join(x["id"] for x in load("pool-shows.json")["shows"]).encode()), files={f: crc(f) for f in ["pool-vectors.bin"] + [f"map-{l}.bin" for l in LAYERS if l != "whole"]})


def follow(l, Z, has, row, said, marks):
    """which tested words belong to which of these axes: {axis: (old name, +1 or -1, agreement)}"""
    got = {}
    for name, at in marks["at"].items():
        if name.split("/")[0] != l: continue
        both = [(row[u], v) for u, v in zip(marks["shows"], at) if v is not None and u in row and has[row[u]]]; assert len(both) > 100, f"too few shows left to follow {name}"
        r = np.corrcoef(np.array([v for _, v in both]), Z[[i for i, _ in both]].T)[0, 1:]; k = int(np.abs(r).argmax())
        if k < 3 or abs(r[k]) < HOLDS: print(f"  {name} {said[name]['low']['word']} - {said[name]['high']['word']}: no axis is like it any more (best {abs(r[k]):.2f}); words dropped"); continue
        if k not in got or abs(r[k]) > got[k][2]: got[k] = (name, np.sign(r[k]), abs(r[k]))
        if k != int(name.split("/")[1]): print(f"  {name} is now axis {k + 1}")
    return got


def turns(n):
    """for each pair of layers a, b: the turn that lays b on a as well as a turn can, in the full vectors (rows of a, columns of b; Int16). A show's move from a to b is then a difference of two vectors of one space."""
    X = {}
    for l in LAYERS: has = np.ones(n, bool); has[load(f"map-{l}.json")["without"]] = False; V = vectors(l, n); V[has] -= V[has].mean(0); V[~has] = 0; X[l] = (V, has)
    for i, a in enumerate(LAYERS):
        for b in LAYERS[i + 1:]:
            both = X[a][1] & X[b][1]; U, _, W = np.linalg.svd(X[a][0][both].T @ X[b][0][both], full_matrices=False); np.round(U @ W * 32767).astype("<i2").tofile(os.path.join(D, f"space-turn-{a}-{b}.bin"))


def main():
    shows = load("pool-shows.json")["shows"]; n = len(shows); row = {x["id"]: i for i, x in enumerate(shows)}; rank = load("map.json")["rank"]; blob, out = b"", {}
    assert len(row) == n == len(rank), "pool-shows.json and map.json do not hold the same shows"
    own = lambda f: json.load(open(os.path.join(ROOT, "data", "space", f))); said = own("axis-names.json"); marks = own("axis-marks.json")
    for l in LAYERS:
        m = load(f"map-{l}.json"); assert len(m["refit3"]) == 3 * n, f"map-{l}.json was made from other shows than pool-shows.json"
        has = np.ones(n, bool); has[m["without"]] = False; V = vectors(l, n); mid = V[has].mean(0); _, s, U = np.linalg.svd(V[has] - mid, full_matrices=False); U = U[:K]; Z = (V - mid) @ U.T; P = np.array(m["refit3"]).reshape(-1, 3)
        whole = m["share"]["refit3"] / float((s[:3] ** 2).sum() / (s ** 2).sum())      # a layer's file keeps 128 numbers a show; shares are of all differences, by the map's own figure
        got = follow(l, Z, has, row, said["axes"], marks); axes = []
        for k in range(K):
            if k < 3: c = np.corrcoef(Z[has, k], P[has, k])[0, 1]; assert abs(c) > .98, f"{l} axis {k + 1} is not the map's ({c:.2f}): is map-{l}.json older than map-{l}.bin?"; sign = np.sign(c); a = m["axes"]["refit3"][k]
            else: sign = got[k][1] if k in got else np.sign(U[k][np.abs(U[k]).argmax()]); a = said["axes"][got[k][0]] if k in got else None
            U[k] *= sign; Z[:, k] *= sign; x = dict(share=round(whole * float(s[k] ** 2 / (s ** 2).sum()), 4))
            if a and a["clear"]: x |= dict(low=a["low"]["word"], high=a["high"]["word"], right=a["right"], of=a["of"])
            else: o = np.flatnonzero(has)[np.argsort(Z[has, k])]; x["like"] = [int(min(e, key=lambda i: rank[i])) for e in (o[:48], o[-48:])]      # the best known of those far out
            axes.append(x)
        blob += np.round(U * 32767).astype("<i2").tobytes(); out[l] = dict(dims=V.shape[1], axes=axes); print(l, sum("low" in x for x in axes), "of", K, "with words")
    open(os.path.join(D, "space-directions.bin"), "wb").write(blob); turns(n)
    json.dump(dict(k=K, made_from=prints(), layers=out, names=said["evidence"]), open(os.path.join(D, "space.json"), "w"), ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__": main()
