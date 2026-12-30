"""Closeness numbers for every text we have about the 24 shows, so the tests can be rerun without the reviews.

Review text is not committed. With it at hand (REVIEW_CACHE = the reviews lane's .cache after its measure.py),
`python scripts/tone/views.py` rewrites data/tone/review_closeness.npz: numbers only, one row per passage.
"""
import glob, json, os
import numpy as np
import reader as T

OUT = os.path.join(T.ROOT, "data", "tone")


def closeness_of(texts, shows):
    V = {m: T.vectors.embed(m, T.names_out(texts, shows), T.MODEL_DIR, 4) for m in T.MODELS}
    return {m: T.closeness(V[m], m) for m in T.MODELS}


def plots(seasons=(1,)):
    P = [(d["show"], p["text"]) for f in sorted(glob.glob(os.path.join(T.ROOT, "data/corpus/wikipedia/*.json"))) for d in [json.load(open(f))] for p in d["passages"] if p["season"] in seasons]
    return [t for _, t in P], np.array([s for s, _ in P])


def reviews():
    z = np.load(os.path.join(OUT, "review_closeness.npz")); return {m: (z[m + "_f"].astype(float), z[m + "_n"].astype(float)) for m in T.MODELS}, z["show"], z["review"]


if __name__ == "__main__":
    raw = json.load(open(os.path.join(os.environ["REVIEW_CACHE"], "passages.json"))); z = np.load(os.path.join(T.ROOT, "data/reviews/vectors.npz"))
    import hashlib
    ids = [hashlib.sha256(r.encode()).hexdigest()[:16] for r in raw]; assert ids == z["id"].tolist(), "not the passages data/reviews/vectors.npz was made from"
    C = closeness_of(raw, z["show"]); os.makedirs(OUT, exist_ok=True)
    np.savez_compressed(os.path.join(OUT, "review_closeness.npz"), show=z["show"], review=z["review"], **{m + "_f": C[m][0].astype(np.float16) for m in C}, **{m + "_n": C[m][1].astype(np.float16) for m in C})
    print(len(raw), "review passages read")
