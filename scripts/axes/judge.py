"""npm run judge -- pitches.json [--out judged.json]

pitches.json   a list of { "id", "text" }, or { "pitches": [...] }; other fields are passed through untouched
Prints JSON, or writes it with --out. README.md here explains every field.
"""
import argparse, json, os, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np
import roster
from roster import HERE, MODEL_DIR, vectors


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("file"); ap.add_argument("--out"); a = ap.parse_args()
    d = json.load(open(a.file)); pitches = d["pitches"] if isinstance(d, dict) else d
    if not pitches or not all(isinstance(p.get("id"), str) and isinstance(p.get("text"), str) for p in pitches): sys.exit("Expected a list of { id, text }, both strings.")
    m = np.load(os.path.join(HERE, "model.npz")); meta = json.loads(str(m["meta"])); X, F, held, closest = m["X"], m["F"], m["held"], m["closest"]
    import collections
    low = collections.Counter(meta["low"])
    text = roster.masked([p["text"] for p in pitches], [p["id"] for p in pitches], low)
    V = vectors.embed("minilm", [t or "something" for t in text], MODEL_DIR, 4)
    S = V @ X.T; pair = V @ V.T; np.fill_diagonal(pair, -1)
    score = (V - m["mu"]) @ m["w"]; at = (V - m["mu"]) @ m["V"]
    p = 1 / (1 + np.exp(-(meta["coef"] * (score - meta["mean"]) / meta["sd"] + meta["intercept"])))
    pct = lambda x, ref: round(float((ref < x).mean()), 3)
    out = []
    for i, q in enumerate(pitches):
        o = np.argsort(-S[i])[:5]; best = float(S[i, o[0]]); n = len(text[i].split())
        notes = []
        if n < roster.SHORT: notes.append(f"only {n} words left after masking: too short to judge")
        elif n < 20 or n > 400: notes.append("much shorter or longer than a real premise: read the scores with care")
        if best < np.quantile(closest, .02): notes.append("unlike any real premise here: the scores are guesses")
        out.append({**q, "masked": text[i],
                    "studio": {"apple": round(float(p[i]), 3), "hbo": round(1 - float(p[i]), 3), "above_real_shows": pct(score[i], held)},
                    "axes": {x["id"]: {"name": x["name"], "at": round(float(at[i, k]), 3), "above_real_shows": pct(at[i, k], F[:, k]), "holds": x["holds"]} for k, x in enumerate(meta["axes"])},
                    "nearest": [{"id": meta["ids"][j], "title": meta["titles"][j], "studio": meta["studio"][j], "sim": round(float(S[i, j]), 3)} for j in o],
                    "collapse": {"closer_than": pct(best, closest), "onto_real_show": bool(best > np.quantile(closest, .95)),
                                 "nearest_pitch": None if len(pitches) < 2 else {"id": pitches[int(pair[i].argmax())]["id"], "sim": round(float(pair[i].max()), 3)}},
                    "notes": notes})
    t, b, c = meta["text"], meta["minus"], meta["second"]
    trust = "No held-out result for studio." if not t else f"Held-out AUC for studio {t['auc']:.2f} (0.5 is a coin; chance reaches {t['chance_high']:.2f}; p = {t['p']:.3f}). With year, length, genre and format taken out: {b['auc']:.2f} (p = {b['p']:.3f}), and {c['auc']:.2f} (p = {c['p']:.3f}) by a second language model."
    res = json.dumps({"draft": meta["draft"], "trained_on": {"shows": len(X), "apple": meta["studio"].count("apple"), "hbo": meta["studio"].count("hbo")}, "trust": trust,
                      "studio_supported": bool(t and all(x["p"] < .05 for x in (t, b, c))), "judged": out}, indent=2, ensure_ascii=False)
    if a.out: open(a.out, "w").write(res + "\n"); print(f"{len(out)} pitches judged -> {a.out}. {trust}")
    else: print(res)


if __name__ == "__main__":
    main()
