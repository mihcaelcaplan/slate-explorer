"""A text as a path, after Toubia, Berger and Eliashberg (PNAS 2021): speed, volume and circuitousness.

Definitions are theirs. x_1 ... x_T are the points in reading order.
  speed           mean Euclidean distance between neighbours in the order
  circuitousness  distance travelled over the shortest route that starts at x_1, ends at x_T and visits the rest
  volume          geometric mean of the axes of the smallest ellipsoid around the points, in the subspace they span
Volume does not look at the order at all, so shuffling cannot test it.
"""
import numpy as np
from numba import njit


@njit(cache=True)
def travelled(D, order):
    s = 0.0
    for i in range(len(order) - 1): s += D[order[i], order[i + 1]]
    return s


@njit(cache=True)
def shortest(D, first, last):
    """Shortest route with both ends fixed: nearest and farthest insertion starts, then 2-opt and moving single stops.
    check.py compares it with exact routes (293 of 300 the same); the paper solves the same problem as a travelling salesman."""
    n = len(D); best = 1e18
    for start in range(3):
        r = np.empty(n, np.int64); used = np.zeros(n, np.bool_); used[first] = used[last] = True; r[0] = first; m = 1
        if start == 0:                                       # nearest next
            while m < n - 1:
                j, d = -1, 1e18
                for k in range(n):
                    if not used[k] and D[r[m - 1], k] < d: j, d = k, D[r[m - 1], k]
                r[m] = j; used[j] = True; m += 1
        else:                                                # by position between the two ends
            v = np.empty(n)
            for k in range(n): v[k] = D[first, k] - D[last, k] if start == 1 else D[first, k]
            o = np.argsort(v)
            for k in o:
                if not used[k]: r[m] = k; m += 1
        r[n - 1] = last
        better = True
        while better:
            better = False
            for i in range(1, n - 2):
                for j in range(i + 1, n - 1):
                    if D[r[i - 1], r[j]] + D[r[i], r[j + 1]] < D[r[i - 1], r[i]] + D[r[j], r[j + 1]] - 1e-12:
                        r[i:j + 1] = r[i:j + 1][::-1].copy(); better = True
            for i in range(1, n - 1):
                x = r[i]; gain = D[r[i - 1], x] + D[x, r[i + 1]] - D[r[i - 1], r[i + 1]]; t, bj = 1e-12, -1
                for j in range(0, n - 1):
                    if j == i or j == i - 1: continue
                    c = gain - (D[r[j], x] + D[x, r[j + 1]] - D[r[j], r[j + 1]])
                    if c > t: t, bj = c, j
                if bj >= 0:
                    if bj < i: r[bj + 2:i + 1] = r[bj + 1:i].copy(); r[bj + 1] = x
                    else: r[i:bj] = r[i + 1:bj + 1].copy(); r[bj] = x
                    better = True
        s = travelled(D, r)
        if s < best: best = s
    return best


def distances(X):
    G = X @ X.T; q = np.diag(G)
    return np.sqrt(np.maximum(0, q[:, None] + q[None] - 2 * G))


def volume(X):
    """With no more points than dimensions plus one, the points form a simplex and the smallest ellipsoid has a closed
    form: centre at the mean, shape r times their covariance (r = T - 1). Every season here is in that case."""
    r = len(X) - 1; s = np.linalg.svd(X - X.mean(0), compute_uv=False)[:r]
    s = s[s > 1e-9 * s[0]]
    return float(np.exp(np.mean(np.log(np.sqrt(len(s)) * s / np.sqrt(len(X))))))


@njit(cache=True)
def measure(D, orders):
    """speed and circuitousness for each row of orders"""
    out = np.empty((len(orders), 2))
    for k in range(len(orders)):
        o = orders[k]; d = travelled(D, o)
        out[k, 0] = d / (len(o) - 1); out[k, 1] = d / shortest(D, o[0], o[-1])
    return out


def shuffles(episode, kind, n, rng):
    """kind 'all': every passage anywhere. 'episodes': whole episodes trade places. 'inside': only within an episode."""
    T = len(episode); eps = [np.flatnonzero(episode == e) for e in dict.fromkeys(episode)]
    if kind == "all": return np.array([rng.permutation(T) for _ in range(n)])
    if kind == "episodes": return np.array([np.concatenate([eps[i] for i in rng.permutation(len(eps))]) for _ in range(n)])
    return np.array([np.concatenate([rng.permutation(e) for e in eps]) for _ in range(n)])
