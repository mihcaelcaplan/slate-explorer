"""One small, linear, regularised classifier (ridge on +1/-1), its held-out tests and its permutation tests.

Everything that does not depend on the labels is worked out once per split, so thousands of shuffled labelings go
through exactly the same procedure as the real one, the choice of regularisation included.
"""
import numpy as np

ALPHAS = np.array([0.03, 0.1, 0.3, 1.0, 3.0, 10.0])     # times the mean of the kernel's diagonal


def linear(X):
    X = np.asarray(X, float)
    X = X - X.mean(0)
    K = X @ X.T
    return K / max(1e-9, np.trace(K) / len(K))


def splits(groups, y, repeats, folds=5, seed=0):
    """Whole groups held out together; both classes spread over the folds."""
    rng, out = np.random.default_rng(seed), []
    ids, inv = np.unique(groups, return_inverse=True)
    first = np.array([y[inv == g].mean() for g in range(len(ids))])
    for _ in range(repeats):
        fold = np.empty(len(ids), int); n = 0
        for cls in (first > 0, first <= 0):
            for g in rng.permutation(np.flatnonzero(cls)): fold[g] = n % folds; n += 1
        out.append(fold[inv])
    return out


def shuffles(groups, y, n, strata=None, seed=1):
    """Labels dealt again between groups of the same size (and, if given, within strata), so worlds stay whole."""
    rng = np.random.default_rng(seed)
    ids, inv = np.unique(groups, return_inverse=True)
    rows = [np.flatnonzero(inv == g) for g in range(len(ids))]
    bins = {}
    for g, r in enumerate(rows): bins.setdefault((len(r), None if strata is None else strata[r[0]]), []).append(g)
    Y = np.empty((len(y), n))
    for k in range(n):
        for gs in bins.values():
            for a, b in zip(gs, rng.permutation(gs)): Y[rows[a], k] = y[rows[b]]
    return Y


def held_out(K, Y, folds_list, ridge=None, B=None):
    """Scores for every show from models that never saw it. Y: shows x labelings. Returns repeats x shows x labelings.

    B: plain facts to take out of the vectors first. What they predict is learned from the training shows only and then
    subtracted from both sides. Doing it on all shows at once looks harmless and is not: it ties the held-out shows to the
    training shows with the opposite sign, and pushes a real signal below a coin toss (see check.py)."""
    Y = Y.reshape(len(Y), -1); out = []
    for fold in folds_list:
        S = np.zeros(Y.shape)
        for f in np.unique(fold):
            te, tr = fold == f, fold != f
            m = Y[tr].mean(0); T = Y[tr] - m
            Ktr, Kte = K[np.ix_(tr, tr)], K[np.ix_(te, tr)]
            if B is not None:
                b0 = B[tr].mean(0); sd = np.maximum(1e-9, B[tr].std(0)); Btr, Bte = (B[tr] - b0) / sd, (B[te] - b0) / sd
                G = np.linalg.solve(Btr.T @ Btr + 3.0 * np.eye(B.shape[1]), Btr.T)       # training shows -> facts' weights
                H = np.eye(len(Btr)) - Btr @ G
                Kte = (Kte - (Bte @ G) @ Ktr) @ H.T; Ktr = H @ Ktr @ H.T
            c = Ktr.mean(0); Ktc = Ktr - c - c[:, None] + Ktr.mean(); Kec = Kte - c - Kte.mean(1, keepdims=True) + Ktr.mean()
            w, U = np.linalg.eigh(Ktc); w = np.maximum(w, 0); UT = U.T @ T
            best, err = None, None
            for a in ALPHAS if ridge is None else [ridge]:
                d = 1 / (w + a * len(T) / 20)
                coef = U @ (d[:, None] * UT); diag = (U ** 2) @ d
                e = ((coef / diag[:, None]) ** 2).mean(0)               # leave-one-out error, in closed form
                if best is None: best, err = coef, e
                else: better = e < err; best = np.where(better, coef, best); err = np.where(better, e, err)
            s = Kec @ best                                               # centred, so 0 is the middle of the training shows
            S[te] = s / np.maximum(1e-9, (Ktc @ best).std(0))
        out.append(S)
    return np.array(out)


def auc(S, Y, near=None):
    """Chance that a random +1 show scores above a random -1 show. `near` limits it to comparable pairs."""
    P = near if near is not None else np.ones((len(Y), len(Y)), bool)
    out = np.zeros(S.shape[1])
    for k in range(S.shape[1]):
        y = Y[:, k]; a, b = np.flatnonzero(y > 0), np.flatnonzero(y <= 0)
        M = P[np.ix_(a, b)]; D = S[a, k][:, None] - S[b, k][None]
        out[k] = (((D > 0) + 0.5 * (D == 0)) * M).sum() / max(1, M.sum())
    return out


def balanced(S, Y):
    """Share right in each class, averaged. The cut is the training middle shifted to the class sizes."""
    out = np.zeros(S.shape[1])
    for k in range(S.shape[1]):
        y = Y[:, k] > 0; cut = np.quantile(S[:, k], 1 - y.mean())
        g = S[:, k] > cut; out[k] = (g[y].mean() + (~g[~y]).mean()) / 2
    return out


def test(K, y, groups, shuffled=1000, repeats=6, near=None, strata=None, seed=0, B=None):
    """Held-out result of one representation, with a permutation p value."""
    F = splits(groups, y, repeats, seed=seed)
    real = held_out(K, y.astype(float), F, B=B)[:, :, 0]
    a = np.array([auc(r[:, None], y[:, None], near)[0] for r in real]); b = np.array([balanced(r[:, None], y[:, None])[0] for r in real])
    out = dict(n=len(y), positive=int((y > 0).sum()), auc=float(a.mean()), auc_low=float(a.min()), auc_high=float(a.max()), accuracy=float(b.mean()), scores=real.mean(0))
    if shuffled:
        Y = shuffles(groups, y, shuffled, strata)
        S = held_out(K, Y, F[:2], B=B)                                         # two splits are enough for the shape of chance
        null = np.mean([auc(s, Y, near) for s in S], 0)
        ref = float(a[:2].mean())
        out.update(chance_low=float(np.quantile(null, .025)), chance_high=float(np.quantile(null, .975)), p=float((1 + (null >= ref).sum()) / (1 + shuffled)))
    return out


def take_out(K, B):
    """The tempting way: facts taken out of all shows at once. Kept only so check.py can show why it is not used."""
    B = np.asarray(B, float); B = (B - B.mean(0)) / np.maximum(1e-9, B.std(0))
    H = np.eye(len(B)) - np.ones((len(B), len(B))) / len(B)
    R = H - B @ np.linalg.solve(B.T @ B + 1.0 * np.eye(B.shape[1]), B.T)
    M = R @ K @ R
    return M / max(1e-9, np.trace(M) / len(M))
