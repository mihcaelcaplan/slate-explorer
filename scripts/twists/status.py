"""How much of the child's-own-text score is tense and status words ("was", "original", "ended")? On all 2,000 and more shows,
today's openings, held out, over network, period and genre. Adds `status_words` to data/twists/premiere.json."""
import json, os
import numpy as np
from sklearn.decomposition import PCA
import outcome, pairs, pool, premiere, tests


def main():
    d = pairs.setup(); R, B = d["R"], d["B"]
    I = [i for i, r in enumerate(R) if r["seasons"] and outcome.FROM <= r["year"] <= outcome.TO and not (r["limited"] or r["animated"] or r["childrens"] or (r["running"] and r["seasons"] < outcome.LONG)) and B[i].sum() >= pairs.LEAST]
    y = np.array([R[i]["seasons"] >= outcome.LONG for i in I], float); per = [R[i]["year"] // 5 for i in I]; net = list(zip([R[i]["owner"] for i in I], per)); kin = list(zip([tests.main_kind(R[i]) for i in I], [p // 2 for p in per]))
    e, g = outcome.expected(y, per, net), outcome.expected(y, per, net, kin); L = lambda p: np.log(np.clip(p, .02, .98) / (1 - np.clip(p, .02, .98))); base = np.c_[L(e), L(g)]
    T = {"as used before": [R[i]["text"] for i in I], "tense and status words out": premiere.best([R[i]["opening_raw"] for i in I], [R[i]["premise"] for i in I], [R[i]["id"] for i in I], [R[i]["title"] for i in I])}; out = {}
    for n, t in T.items():
        for m in ("bge-small", "minilm"):
            X = PCA(50, random_state=0).fit_transform(pool.embed(m, [x or "something" for x in t])); X = X / X.std(0); out[f"{n}, {m}"] = dict(facts=outcome.auc(y, base), text_alone=outcome.auc(y, X), both=outcome.auc(y, np.c_[base, X])); print(n, m, pool.tidy(out[f"{n}, {m}"]), flush=True)
    f = os.path.join(pool.OUT, "premiere.json"); j = json.load(open(f)); j["status_words"] = dict(shows=len(I), **out); pool.save("premiere.json", j)


if __name__ == "__main__": main()
