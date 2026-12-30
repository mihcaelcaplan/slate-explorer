"""Main directions of each layer's space, for the Space tab. Needs only numpy and the files under public/data.
-> public/data/space.json (share of the differences and words per axis) and space-directions.bin (Int16 unit directions; K per layer, one layer after another)
The directions, not the shows' positions, are stored: the browser has the full vectors already, and with the directions it can turn from these axes into any other
frame of the same space. Directions 1 to 3 are the axes of the Meaning map (checked below against map-<layer>.json) and keep its words.
Words for the axes beyond the third come from data/space/axis-names.json (scripts/space/names.py), if it is there."""
import json, os
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); D = os.path.join(ROOT, "public", "data"); K = 12
load = lambda f: json.load(open(os.path.join(D, f)))
LAYERS = ["whole", *load("map.json")["layers"]]


def vectors(layer, n):
    V = np.fromfile(os.path.join(D, "pool-vectors.bin" if layer == "whole" else f"map-{layer}.bin"), np.int8).reshape(n, -1).astype(float); return V / np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-9)


def main():
    shows = load("pool-shows.json")["shows"]; n = len(shows); row = {x["id"]: i for i, x in enumerate(shows)}; blob, out = b"", {}
    own = os.path.join(ROOT, "data", "space", "axis-names.json"); said = json.load(open(own)) if os.path.exists(own) else dict(axes={}, evidence=None)
    for l in LAYERS:
        m = load(f"map-{l}.json"); has = np.ones(n, bool); has[m["without"]] = False; V = vectors(l, n); mid = V[has].mean(0); _, s, U = np.linalg.svd(V[has] - mid, full_matrices=False); U = U[:K]; Z = (V - mid) @ U.T; P = np.array(m["refit3"]).reshape(-1, 3)
        whole = m["share"]["refit3"] / float((s[:3] ** 2).sum() / (s ** 2).sum())      # a layer's file keeps 128 numbers a show; shares are of all differences, by the map's own figure
        axes = []
        for k in range(K):
            c = np.corrcoef(Z[has, k], P[has, k])[0, 1] if k < 3 else None; a = m["axes"]["refit3"][k] if k < 3 else said["axes"].get(f"{l}/{k}")
            if k < 3:
                assert abs(c) > .98, (l, k, c); sign = np.sign(c)
            else: sign = np.sign(U[k][np.abs(U[k]).argmax()]) if not a else np.sign(np.mean([Z[row[u], k] for u in a["high"]["shows"]]) - np.mean([Z[row[u], k] for u in a["low"]["shows"]]))
            U[k] *= sign; Z[:, k] *= sign
            axes.append(dict(share=round(whole * float(s[k] ** 2 / (s ** 2).sum()), 4), **({e: a[e]["word"] for e in ("low", "high")} if a and a["clear"] else {}), **({"right": a["right"], "of": a["of"]} if a and a["clear"] else {"like": [row[a[e]["shows"][0]] for e in ("low", "high")]} if a and k > 2 else {})))
        blob += np.round(U * 32767).astype("<i2").tobytes(); out[l] = dict(dims=V.shape[1], axes=axes); print(l, V.shape[1], [x["share"] for x in axes], sum("low" in x for x in axes), "named")
    open(os.path.join(D, "space-directions.bin"), "wb").write(blob)
    json.dump(dict(k=K, layers=out, names=said["evidence"]), open(os.path.join(D, "space.json"), "w"), ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__": main()
