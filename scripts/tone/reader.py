"""Reads the tone of texts by holding them against plain sentences. Shared by the tests, the table and the command."""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "scripts", "axes")]
import roster
from roster import mask, vectors, MODEL_DIR

PROBES = json.load(open(os.path.join(HERE, "probes.json"))); FEELINGS = list(PROBES["feelings"]); MODELS = ("minilm", "bge-small")


def rows_without(X, ways):
    Q, _ = np.linalg.qr(np.stack(ways).T); X = X - X @ Q @ Q.T
    return X / np.maximum(1e-9, np.linalg.norm(X, axis=1, keepdims=True))


def probe_vectors(m):
    """(feelings x wordings x dims, neutral x dims, the praise direction)"""
    e = lambda t: vectors.embed(m, t, MODEL_DIR, 4).astype(float)
    praise = e(PROBES["praise"]["good"]).mean(0) - e(PROBES["praise"]["bad"]).mean(0)
    F = np.array([rows_without(e(PROBES["feelings"][f]), [praise]) for f in FEELINGS])
    return F, rows_without(e(PROBES["neutral"]), [praise]), praise


def closeness(V, m):
    """texts x feelings x wordings, and texts x neutral sentences. V: one vector per text."""
    F, N, praise = probe_vectors(m); X = rows_without(np.asarray(V, float), [praise])
    return np.einsum("td,fwd->tfw", X, F), X @ N.T


def gather(sim, who, ids):
    """Per show: the mean of its closest quarter of passages (at least three), the reviews lane's rule."""
    return np.array([(lambda s: np.sort(s, 0)[-max(3, len(s) // 4):].mean(0))(sim[who == i]) for i in ids])


def names_out(texts, ids):
    return [" ".join(t.split()[:200]) for t in mask.mask_names(texts, list(ids), roster.cached_ner(texts))]


def rank(x):
    from scipy.stats import rankdata
    r = np.apply_along_axis(rankdata, 0, np.asarray(x, float)); r = r - r.mean(0); return r / np.maximum(1e-9, np.linalg.norm(r, axis=0))


def rho(a, b): return float(rank(np.asarray(a)[:, None])[:, 0] @ rank(np.asarray(b)[:, None])[:, 0])
