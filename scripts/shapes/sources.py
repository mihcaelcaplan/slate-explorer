"""The corpus in reading order, and the published resources the papers used."""
import csv, glob, io, json, os, re, sys, tarfile, urllib.request, zipfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..")); CACHE = os.path.join(HERE, ".cache")
sys.path[:0] = [os.path.join(ROOT, "scripts", "clusters"), os.path.join(ROOT, "scripts", "axes")]
import mask, vectors
import roster
roster_ner = roster.cached_ner
MODEL_DIR = os.path.join(ROOT, "scripts", "embed", ".models")
# Mikolov et al. 2018, the vectors Toubia et al. used (300 dimensions, a million words). CC BY-SA 3.0. 650 MB, read once.
WORDS = "https://dl.fbaipublicfiles.com/fasttext/vectors-english/wiki-news-300d-1M.vec.zip"
# labMT, the happiness ratings Reagan et al. used, from the authors' own package.
LABMT = "https://files.pythonhosted.org/packages/source/l/labMTsimple/labMTsimple-2.8.8.tar.gz"
TOKEN = re.compile(r"[a-z]+(?:['’][a-z]+)?")


def passages():
    """Every passage in order: show, season, episode, text, and the text with names masked."""
    P = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data/corpus/wikipedia/*.json"))):
        d = json.load(open(f))
        P += [dict(p, show=d["show"]) for p in sorted(d["passages"], key=lambda p: (p["season"], p["episode"], int(p["id"].split("/")[-1])))]
    import roster
    hits = roster.cached_ner([p["text"] for p in P])
    for p, m in zip(P, mask.mask_names([p["text"] for p in P], [p["show"] for p in P], hits)): p["masked"] = m
    return P


def fetch(url, name):
    path = os.path.join(CACHE, name); os.makedirs(CACHE, exist_ok=True)
    if not os.path.exists(path): urllib.request.urlretrieve(url, path + ".part"); os.replace(path + ".part", path)
    return path


def word_vectors(texts):
    """Mean word vector of each text, as in the paper: lower case, every word that has a vector. Only our words are kept."""
    need = sorted({w for t in texts for w in TOKEN.findall(t.lower().replace("’", "'"))})
    path = os.path.join(CACHE, "words.npz")
    have = dict(zip(*(lambda z: (z["w"].tolist(), z["v"]))(np.load(path)))) if os.path.exists(path) else {}
    seen = set(json.load(open(path + ".seen"))) if os.path.exists(path + ".seen") else set()
    if set(need) - seen:
        want, big = set(need) - seen, fetch(WORDS, "words.zip")
        with zipfile.ZipFile(big) as z, z.open(z.namelist()[0]) as f:
            next(f)
            for line in f:
                w, _, rest = line.partition(b" "); w = w.decode("utf8", "ignore")
                if w in want: have[w] = np.array(rest.split(), np.float32)
        np.savez(path, w=np.array(list(have)), v=np.stack(list(have.values()))); json.dump(sorted(seen | set(need)), open(path + ".seen", "w")); os.remove(big)
    return np.stack([np.mean([have[w] for w in TOKEN.findall(t.lower().replace("’", "'")) if w in have], 0) for t in texts]).astype(float)


def happiness():
    """word -> average happiness 1 to 9, without the neutral band 4 to 6 that the authors' instrument leaves out"""
    with tarfile.open(fetch(LABMT, "labmt.tar.gz")) as t:
        raw = t.extractfile(next(n for n in t.getnames() if n.endswith("LabMT/labMT2english.txt"))).read().decode("utf8")
    return {r["word"]: float(r["happs"]) for r in csv.DictReader(io.StringIO(raw), delimiter="\t") if abs(float(r["happs"]) - 5) >= 1}
