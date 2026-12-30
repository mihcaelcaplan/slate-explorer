"""Does the test itself tell the truth? Made-up shows where the answer is known. Run: python scripts/axes/check.py"""
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
from joblib import Parallel, delayed
import engine


def world(seed, text, facts, n=235, dims=384, plain=25):
    """Labels come partly from plain facts B, partly from a text-only trait t. The vectors carry both, plus noise."""
    r = np.random.default_rng(seed); B = r.normal(size=(n, plain)); t = r.normal(size=n)
    y = np.where(facts * B[:, 0] + text * t + r.normal(size=n) > 0, 1, -1)
    W = r.normal(size=(plain, dims)) * .25; v = r.normal(size=dims)
    return B @ W + np.outer(t, v) * .35 + r.normal(size=(n, dims)) @ np.diag(1 / np.sqrt(1 + np.arange(dims) / 10)) * 1.5, B, y


def one(seed, text, facts):
    X, B, y = world(seed, text, facts); K = engine.linear(X); g = np.arange(len(y))
    a = engine.test(K, y, g, 200, 3); b = engine.test(K, y, g, 200, 3, B=B); c = engine.test(engine.take_out(K, B), y, g, 200, 3)
    return [a["auc"], b["auc"], c["auc"], a["p"] < .05, b["p"] < .05, c["p"] < .05]


if __name__ == "__main__":
    for name, t, f in (("labels are noise", 0, 0), ("only plain facts matter", 0, 1.2), ("only text matters", 1.2, 0), ("both matter", 1.2, 1.2), ("facts matter, text a little", .5, 1.2)):
        m = np.mean(Parallel(4)(delayed(one)(s, t, f) for s in range(24)), 0)
        print(f"{name:28} text {m[0]:.2f} found {m[3]:.0%} | facts out, learned on training shows {m[1]:.2f} found {m[4]:.0%} | facts out, all shows at once {m[2]:.2f} found {m[5]:.0%}")
