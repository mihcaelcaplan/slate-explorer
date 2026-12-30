"""The vocabulary by reading instead of by k-means: fresh readers draw up a list of moves, other fresh readers sort every
worded move into it, blind to which pair it came from and whether the parent was real.

  coding.py book <A|B>           a prompt for one list-maker; A and B get different halves of the moves
  coding.py sort <run> <book>    prompts for one sorter, over everything written (and the second writer's versions)
  coding.py again <n>            the same n children's real and random pairs, to be worded by a second writer
Answers go to .cache/answers/<name>.json. `coding.py keep` collects them into data/twists/codes.json and books.json.
"""
import json, os, sys, glob
import numpy as np
import pool, words
from words import ASKED, ANSWERS

AGAIN = os.path.join(pool.OUT, "statements-second-writer.json"); BOOKS = os.path.join(pool.OUT, "books.json"); CODES = os.path.join(pool.OUT, "codes.json")
read = lambda f: json.load(open(f)) if os.path.exists(f) else {}
BOOK = """Below are {n} one-sentence descriptions of how one television show differs from an earlier one. Draw up a list of the moves
they are made of: a vocabulary of twists.

- 18 to 26 moves. Each must fit many shows of any genre; none may name a genre, setting, job or period.
- A move has a direction ("one lead becomes a group" and "a group becomes one lead" are two moves, unless one of them is rare).
- The moves should not overlap: a stranger must be able to pick one for almost every sentence. Together they should cover at least
  nine in ten of the sentences.
- Leave out catch-alls such as "a different story" or "higher stakes" unless the sentences really are about that.

Write a JSON list to the file you were told to write:
[ {{ "id": "short-kebab-id", "name": "at most 7 plain words", "description": "one or two sentences: from what to what, and where the border with the closest other move lies" }} ]

{rows}
"""
SORT = """Here is a list of moves: ways in which one television show can differ from an earlier one.

{book}

Below are {n} sentences, each describing such a difference. For every sentence choose the one move that fits best, by its id.
If none fits, write "none"; do not force it. Read each sentence; do not sort by keywords or with a script.

Write a JSON object to the file you were told to write, with every number: {{ "1": "move-id", "2": "none", ... }}

{rows}
"""


def settled(C=None):
    """One move per sentence from two sorters: {key: (move, both agree)}. Where one says "none" the other's move stands,
    unconfirmed; where they name different moves the second sorter's stands, unconfirmed (it left fewer unsorted)."""
    C = C or read(CODES); a, b = C.get("s1", {}), C.get("s2", {})
    return {k: (b[k] if b[k] != "none" else a[k], a[k] == b[k] != "none") for k in a if k in b}


def everything():
    """[(key, writer, move)]: key alone for the first writer, key+'/2' for the second."""
    return [(k, v["move"]) for k, v in words.store().items()] + [(k + "/2", v["move"]) for k, v in read(AGAIN).items()]


def book(which, per=380):
    """Only moves against a real parent: on the roster, with random pairs mixed in, the list missed three in ten of the real ones."""
    real = {x["key"] for f in glob.glob(os.path.join(ASKED, "w*-key.json")) for v in read(f).values() for x in v if x["sort"] == "real"}
    k = sorted((q, v) for q, v in words.store().items() if q in real); o = np.random.default_rng(5).permutation(len(k)); half = (o[::2] if which == "A" else o[1::2])[:per]
    rows = [k[i][1]["move"] for i in half]; open(os.path.join(ASKED, f"book-{which}.md"), "w").write(BOOK.format(n=len(rows), rows="\n".join("- " + r for r in rows))); print(len(rows), "moves")


def sort(run, which, per=350):
    b = read(BOOKS)[which]; done = read(CODES).get(run, {}); E = [e for e in everything() if e[0] not in done]
    E = [E[i] for i in np.random.default_rng(sum(map(ord, run))).permutation(len(E))]; n = max(1, round(len(E) / per)); idx = read(os.path.join(ASKED, "sort-key.json"))
    for j, part in enumerate(np.array_split(np.arange(len(E)), n)):
        name = f"sort-{run}-{len(done)}-{j + 1}"; idx[name] = dict(run=run, book=which, keys=[E[i][0] for i in part])
        open(os.path.join(ASKED, name + ".md"), "w").write(SORT.format(n=len(part), book="\n".join(f"- {x['id']}: {x['name']}. {x['description']}" for x in b), rows="\n".join(f"{q + 1}. {E[i][1]}" for q, i in enumerate(part)))); print(name, len(part))
    json.dump(idx, open(os.path.join(ASKED, "sort-key.json"), "w"))


def again(n, name="again"):
    import pairs
    d = pairs.setup(); R = d["R"]; have = words.store(); k = lambda c, p: words.key(R[c]["text"], R[p]["text"])
    kids = [c for c in d["kids"] if k(c, d["found"][c][0]) in have and k(c, d["random"][c]) in have]
    kids = np.random.default_rng(11).choice(kids, min(n, len(kids)), replace=False); P = [(int(c), d["found"][c][0], "real") for c in kids] + [(int(c), d["random"][c], "random") for c in kids]
    words.ask(name, P, R, seed=3, have=read(AGAIN))


def keep():
    B, C = read(BOOKS), read(CODES)
    for f in glob.glob(os.path.join(ANSWERS, "book-?.json")): B[os.path.basename(f)[5]] = read(f)
    json.dump(B, open(BOOKS, "w"), indent=1, ensure_ascii=False)
    for n, x in read(os.path.join(ASKED, "sort-key.json")).items():
        f = os.path.join(ANSWERS, n + ".json")
        if not os.path.exists(f): print("no answer yet:", n); continue
        a = read(f); ids = {b["id"] for b in B[x["book"]]}; odd = 0
        for i, k in enumerate(x["keys"]):
            v = a.get(str(i + 1)); odd += v is None or (v != "none" and v not in ids)
            if v == "none" or v in ids: C.setdefault(x["run"], {})[k] = v
        if odd: print(n, odd, "missing or unknown")
    json.dump(C, open(CODES, "w"), indent=0); print({r: len(v) for r, v in C.items()}, {b: len(v) for b, v in B.items()})


if __name__ == "__main__":
    a = sys.argv[1:]
    dict(book=book, sort=sort, again=lambda n: again(int(n)), keep=keep)[a[0]](*a[1:])
