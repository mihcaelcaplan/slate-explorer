"""Path shapes per season, tested against shuffled order in three readings. Imported by build.py."""
import collections, os
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
from joblib import Parallel, delayed
import paths

N = 400
KINDS = ("all", "episodes", "inside")
MEASURES = ("speed", "circuitousness")


def one(X, episode, seed):
    """Real values and shuffled ones for a season, passage by passage and episode by episode."""
    rng = np.random.default_rng(seed); out = {}
    D = paths.distances(X); T = len(X)
    real = paths.measure(D, np.arange(T)[None])[0]
    out["passages"] = dict(T=T, real=real, volume=paths.volume(X), null={k: paths.measure(D, paths.shuffles(episode, k, N, rng)) for k in KINDS})
    E = np.array([X[episode == e].mean(0) for e in dict.fromkeys(episode)])
    if len(E) >= 4:
        D = paths.distances(E)
        out["episodes"] = dict(T=len(E), real=paths.measure(D, np.arange(len(E))[None])[0], volume=paths.volume(E),
                               null={"all": paths.measure(D, paths.shuffles(np.arange(len(E)), "all", N, rng))})
    return out


def all_seasons(X, keys, episode):
    rows = [np.array([i for i, k in enumerate(keys) if k == key]) for key in dict.fromkeys(keys)]
    rows = [r for r in rows if len(r) >= 5]
    return [keys[r[0]] for r in rows], Parallel(4)(delayed(one)(X[r], episode[r], j) for j, r in enumerate(rows))


def verdict(res, unit, kind, m):
    """Over all seasons: is the real order different from shuffled ones? Each season is compared with its own shuffles,
    so length, vocabulary and subject cancel out. ratio < 1: calmer or straighter than chance."""
    R = [r[unit] for r in res if unit in r and kind in r[unit]["null"]]
    real = np.array([np.log(r["real"][m]) for r in R]); null = np.array([np.log(r["null"][kind][:, m]) for r in R])      # seasons x shuffles
    c = null.mean(1); stat = (real - c).mean(); draw = (null - c[:, None]).mean(0)
    return dict(seasons=len(R), ratio=float(np.exp(stat)), below=float((real < np.median(null, 1)).mean()), alone=float(np.mean([(np.mean(n <= r) < .025) or (np.mean(n >= r) < .025) for r, n in zip(real, null)])),
                p=float((1 + (np.abs(draw) >= abs(stat)).sum()) / (1 + null.shape[1])))


def ratios(res, unit, kind, m):
    return np.array([np.exp(np.log(r[unit]["real"][m]) - np.log(r[unit]["null"][kind][:, m]).mean()) if unit in r else np.nan for r in res])
