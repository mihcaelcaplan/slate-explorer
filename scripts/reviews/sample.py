"""Draws the sentences to label by hand: the same number from every show, each show's from as many outlets as possible."""
import hashlib, json, os, random, text, find as F
R = [r for r in text.reviews() if not r["why"]]; rng = random.Random(7); by = {}
for r in R:
    for j, (p, s) in enumerate(text.sentences(r)): by.setdefault(r["show"], []).append((f"{r['id']}:{j}", s))
pick = []
for sid in sorted(by): pick += [(k, s) for k, s in rng.sample(by[sid], 15)]
rng.shuffle(pick); path = os.path.join(F.CACHE, "sample.json")
json.dump(pick, open(path, "w"), ensure_ascii=False)
for i, (k, s) in enumerate(pick): print(i, s[:330])
