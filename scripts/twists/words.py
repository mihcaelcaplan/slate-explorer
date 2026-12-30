"""The twist in words. Two steps, so that the writer is a fresh language model that sees only two masked texts:

  words.py ask  <round> [--pairs file]   writes data/twists/asked/<round>-<nn>.md (what each writer is shown) and <round>-key.json
  words.py keep <round> <writer>         reads the answers from .cache/answers/<round>-<nn>.json into data/twists/statements.json

Real pairs (child and its found parent) and random pairs (the same child and a random earlier show) are shuffled together.
The writer is not told that there are two sorts, nor any title, platform, year or outcome.
"""
import argparse, glob, hashlib, json, os, re, sys
import numpy as np
import pool

ASKED = os.path.join(pool.OUT, "asked"); ANSWERS = os.path.join(pool.CACHE, "answers"); STORE = os.path.join(pool.OUT, "statements.json")
PER = 80
PROMPT = """Below are {n} pairs of television shows. In each pair, A came first and B came later. The texts are the opening words of a
description, cut off after a fixed length; names were replaced by "someone", "somewhere", "a group" and "something".

For each pair, say what B does differently, as if B had been sold as "A, but ...". Write three things in plain English:

- "keeps": what B keeps from A, at most 12 words. If they share nothing that matters, write "nothing".
- "twist": one sentence in exactly this form: "Like A, but <the one change that matters most>." At most 25 words after "but".
- "move": the same change said so generally that it could be done to any other show. Exactly this form:
  "Instead of <what A does>, <what B does>." At most 20 words. Do not use genre words, places, periods, jobs, or anything
  that tells which shows these are. Say what kind of change it is: to who leads, how many lead, what they want, how close the
  trouble is, who knows what, how time runs, how serious it is, what the rules are, or anything else you see.

Judge only from the two texts. Do not guess which shows they are, and do not use anything you know about them. Pick the one
change that matters most, even if there are many. Do not repeat a stock phrase from pair to pair: say what this pair shows.

Write a JSON list with exactly {n} objects, in the same order, to the file you were told to write:
[ {{ "pair": "p001", "keeps": "...", "twist": "Like A, but ...", "move": "Instead of ..., ..." }} ]

{pairs}
"""
key = lambda c, p: hashlib.sha1((c + "\n" + p).encode()).hexdigest()[:12]
def store(): return json.load(open(STORE)) if os.path.exists(STORE) else {}


def ask(name, pairs, R, seed=0, have=None):
    """pairs: (child index, parent index, sort). Pairs whose two texts were already compared are left out."""
    have, seen, todo = store() if have is None else have, set(), []
    for c, p, sort in pairs:
        k = key(R[c]["text"], R[p]["text"])
        if k in have or k in seen: continue
        seen.add(k); todo.append((k, c, p, sort))
    todo = [todo[i] for i in np.random.default_rng(seed).permutation(len(todo))]
    os.makedirs(ASKED, exist_ok=True); os.makedirs(ANSWERS, exist_ok=True); index = {}
    n = max(1, round(len(todo) / PER)) if todo else 0
    for b, part in enumerate(np.array_split(np.arange(len(todo)), n) if n else []):
        at = f"{name}-{b + 1:02d}"; lines = []
        for j, i in enumerate(part):
            k, c, p, sort = todo[i]; q = f"p{j + 1:03d}"
            lines.append(f"{q}\nA: {R[p]['text']}\nB: {R[c]['text']}\n")
            index.setdefault(at, []).append(dict(pair=q, key=k, child=R[c]["id"], parent=R[p]["id"], sort=sort))
        open(os.path.join(ASKED, at + ".md"), "w").write(PROMPT.format(n=len(part), pairs="\n".join(lines)))
    json.dump(index, open(os.path.join(ASKED, name + "-key.json"), "w"), indent=1)
    print(f"{name}: {len(todo)} pairs in {len(index)} files; {len(pairs) - len(todo)} already written")


def keep(name, writer, to=STORE):
    index = json.load(open(os.path.join(ASKED, name + "-key.json"))); have = json.load(open(to)) if os.path.exists(to) else {}; bad = []
    for at, rows in index.items():
        f = os.path.join(ANSWERS, at + ".json")
        try: got = {x["pair"]: x for x in json.load(open(f))}
        except Exception as e: bad.append(f"{at}: {e}"); continue
        for r in rows:
            x = got.get(r["pair"])
            if not x or not re.match(r"like a, but ", x.get("twist", ""), re.I) or not re.match(r"instead of ", x.get("move", ""), re.I): bad.append(f"{at} {r['pair']}: missing or not in the form"); continue
            have[r["key"]] = dict(child=r["child"], parent=r["parent"], keeps=x["keeps"].strip(), twist=x["twist"].strip(), move=x["move"].strip(), batch=at,
                                  evidence=dict(tag="judged", by=writer, reason="Written from the masked opening words of the two shows, blind to titles, platforms, dates and outcomes."))
    json.dump(have, open(to, "w"), indent=1, ensure_ascii=False)
    print(f"{len(have)} statements kept;", len(bad), "problems", bad[:10])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("do"); ap.add_argument("round"); ap.add_argument("writer", nargs="?"); a = ap.parse_args()
    if a.do == "keep": return keep(a.round, a.writer, *([STORE.replace(".json", "-second-writer.json")] if a.round.startswith("again") else []))
    import pairs; R, P = pairs.plan(); ask(a.round, P, R)


if __name__ == "__main__": main()
