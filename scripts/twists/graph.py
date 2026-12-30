"""data/twists/graph.json: who descends from whom, for every pool show, keyed on the Wikipedia address (ids and folders move)."""
import collections, json, os
import numpy as np
import pairs, pool


def main():
    d = pairs.setup(); R, S = d["R"], d["F"][pairs.CHOSEN]; at = {r["id"]: i for i, r in enumerate(R)}; url = lambda i: R[i]["url"]; E = []
    for c in d["kids"]:
        x = d["picks"].get(R[c]["id"]); st = d["lin"].get(c, {}); L = [int(p) for p in np.argsort(-S[c])[:2]]
        e = dict(child=url(c), found=url(L[0]), found_margin=float(S[c, L[0]] - S[c, L[1]]))
        if st: e["stated"] = [dict(parent=url(p), kind=k) for p, k in st.items()]
        if x and x["best"] in at: e.update(read=url(at[x["best"]]), confidence=x["fit"], read_is_stated=at[x["best"]] in st if st else None)
        e["parent"] = url(d["parent"][c]); e["how"] = "stated" if st else "read" if x else "found"; E.append(e)
    pool.save("graph.json", dict(evidence=dict(tag="calculated", method="stated: Wikipedia's words. read: a blind language model's choice from the finder's first fifteen (judged). found: the finder's first. `parent` is the best of these, in that order."),
        how_far_to_trust=json.load(open(os.path.join(pool.OUT, "picks-score.json"))), confidence="0 owes nothing, 1 loose likeness, 2 that show with a change, 3 looks like a remake or spin-off. Only 3, and partly 2, point at real descent.",
        snapshot=json.load(open(os.path.join(pool.OUT, "snapshot.json"))), shows={url(i): dict(id=R[i]["id"], title=R[i]["title"], year=R[i]["year"], owner=R[i]["owner"], kinds=R[i]["kinds"], seasons=R[i]["seasons"]) for i in range(len(R)) if url(i)}, edges=E))
    print(len(E), "children;", collections.Counter(e["how"] for e in E))


if __name__ == "__main__": main()
