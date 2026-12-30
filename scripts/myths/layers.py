"""The five layer texts of a show (hook, genre, engine, character question, theme) for every myth, so both sit on one Meaning map.

  layers.py ask BRIEF.md     prompts: the maps lane's own brief (scripts/layers/BRIEF.md) word for word, with a short note for old stories
  layers.py keep             answers -> data/myths/layers.json, after looking for names left in
"""
import collections, glob, hashlib, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..")); OUT = os.path.join(ROOT, "data", "myths")
WORK = os.environ.get("MYTHS_WORK", os.path.join(HERE, ".cache", "work")); LAYERS = ["hook", "genre", "engine", "character_question", "theme"]; N = 9
NOTE = """
Note for this batch. The texts are old stories told as if each were a series, not real shows; year and genre labels are missing. Write
them exactly as you would a show: the same template, the same plain present-day English, no fairy-tale or scripture manner. For `genre`, say what
kind of show it would be (family drama, fantasy adventure, revenge thriller, comedy ...), not "myth", "legend" or "folk tale". Rule 3 goes for gods,
creatures, objects and peoples too: say what they are (a storm god, a water spirit, a magic mill), never the name or a word left in its own language.
Many belong to living peoples and religions: describe, do not mock, and do not add a moral the text does not carry.
"""


def myths(): return [json.load(open(f)) for f in sorted(glob.glob(os.path.join(OUT, "*", "*.json"))) if os.path.basename(os.path.dirname(f)) not in ("asked", "pilot")]


def ask(brief):
    M = sorted(myths(), key=lambda m: hashlib.sha1(("layers" + m["id"]).encode()).hexdigest()); K = {}; b = open(brief).read().strip()
    for i in range(N):
        part = M[i::N]; name = f"layers-{i + 1}"; K[name] = [m["id"] for m in part]
        rows = [f"n: {j + 1}\n{m['summary']} {' '.join(m['pilot']['named'][k] for k in ('who', 'where', 'wants', 'obstacle', 'repeats'))}\n" for j, m in enumerate(part)]
        open(os.path.join(OUT, "asked", name + ".md"), "w").write(b + "\n" + NOTE + f"\nThe {len(part)} stories:\n\n" + "\n".join(rows))
    json.dump(K, open(os.path.join(OUT, "asked", "layers-key.json"), "w"), indent=0); print({k: len(v) for k, v in K.items()})


# Personal names the writers let through, said as what the person is.
FIX = [("King Arthur's court", "a great king's court"), ("the court of King Arthur", "the court of a great king"), ("in the days of King Arthur", "in a legendary age of kings"), ("King Arthur's", "a great king's"), ("King Arthur", "a great king"), ("before Genghis Khan", "before the empire"), ("in the Buddha's lifetime", "in the lifetime of a great teacher"), ("the pharaohs", "the ancient kings"), ("the pharaoh", "the king")]


def fixed(t):
    for a, b in FIX: t = t.replace(a, b)
    return t


def keep():
    K = json.load(open(os.path.join(OUT, "asked", "layers-key.json"))); M = {m["id"]: m for m in myths()}; out, left, empty = {}, collections.defaultdict(set), collections.Counter()
    for name, ids in K.items():
        A = {x["n"]: x for x in json.load(open(os.path.join(WORK, "answers", name + ".json")))}; assert set(A) == set(range(1, len(ids) + 1)), name
        for j, i in enumerate(ids):
            x = {l: fixed(re.sub(r"\s+", " ", A[j + 1][l]).strip()) for l in LAYERS}; assert all(len(t.split()) <= 60 for t in x.values()), (name, i)
            own = {w for w in re.findall(r"[A-ZÀ-ÞĀ-Ž][\w’'-]{2,}", " ".join(M[i]["pilot"]["named"].values()) + " " + M[i]["title"])}
            for l, t in x.items():
                empty[l] += not t
                for s in re.split(r"(?<=[.!?])\s+", t):
                    for w in re.findall(r"\b[A-ZÀ-ÞĀ-Ž][\w’'-]+", " ".join(s.split()[1:])):
                        if w in own: left[i].add(w)
            out[i] = x
    json.dump(dict(evidence=dict(tag="judged", by="Claude Sonnet", reason="Written from this lane's own summary and named pilot of each story, by the maps lane's brief for shows (scripts/layers/BRIEF.md) with a note for old stories; prompts in asked/. Tone and theme are the writer's judgement."), myths=dict(sorted(out.items()))), open(os.path.join(OUT, "layers.json"), "w"), indent=1, ensure_ascii=False)
    print(len(out), "myths; empty", dict(empty)); print(len(left), "with a capitalised word from the named text (places may stay):", "; ".join(f"{i}: {', '.join(sorted(w))}" for i, w in sorted(left.items())))


if __name__ == "__main__": ask(sys.argv[2]) if sys.argv[1] == "ask" else keep()
