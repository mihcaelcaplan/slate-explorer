"""Does a blind reader find the parent better than closeness does? The reader sees a child and a shuffled shortlist.

  pick.py ask test|all    prompts: for shows with a stated parent only, or for every show we word a twist for
  pick.py keep <writer>   answers into data/twists/picks.json
  pick.py score           against the stated parents, next to the finder and the baselines -> data/twists/picks-score.json
The shortlist is the finder's first fifteen, so a parent the finder has below fifteenth place is lost before the reader starts.
"""
import json, os, sys
import numpy as np
import coding, pairs, parents, pool, words

LIST, PER = 15, 35; PICKS = os.path.join(pool.OUT, "picks.json")
PROMPT = """Below are {n} television shows (B), each with {k} earlier shows (1 to {k}). The texts are the opening words of a description,
cut off after a fixed length; names were replaced by "someone", "somewhere", "a group" and "something".

For each B, say which earlier show it most descends from: the one a writer or a buyer would have had in mind, so that B could be
sold as "like that one, but ...". What the story is built on counts (who the people are to each other, what keeps making
trouble, what the audience comes back for), more than sharing a place, a period or a word.

Judge only from the texts. Do not guess which shows they are. Read them yourself; do not use a script to choose.
Give "best" (a number), "second" (another number) and "fit": 0 if B owes nothing to any of them, 1 if a loose likeness, 2 if B is
plainly that show with a change, 3 if it looks like a remake or a spin-off.

Write a JSON list with exactly {n} objects, in the same order, to the file you were told to write:
[ {{ "show": "s001", "best": 4, "second": 9, "fit": 2 }} ]

{shows}
"""


def shortlist(d, c):
    o = [int(p) for p in np.argsort(-d["F"][pairs.CHOSEN][c])[:LIST] if d["B"][c, p]]
    return [o[i] for i in np.random.default_rng(int.from_bytes(d["R"][c]["id"].encode()[-6:], "big")).permutation(len(o))]


def ask(which):
    d = pairs.setup(); R = d["R"]; have = coding.read(PICKS); kids = sorted(set(d["kids"]) & (set(d["lin"]) if which == "test" else set(pairs.sample(d)))); idx = {}
    todo = [c for c in kids if R[c]["id"] not in have]; todo = [todo[i] for i in np.random.default_rng(2).permutation(len(todo))]
    for b, part in enumerate(np.array_split(np.arange(len(todo)), max(1, round(len(todo) / PER))) if todo else []):
        name = f"pick-{which}-{len(have)}-{b + 1:02d}"; t = []
        for j, i in enumerate(part):
            c, L = todo[i], shortlist(d, todo[i]); t.append(f"s{j + 1:03d}\nB: {R[c]['text']}\n" + "\n".join(f"{q + 1}. {R[p]['text']}" for q, p in enumerate(L)) + "\n")
            idx.setdefault(name, []).append(dict(show=f"s{j + 1:03d}", child=R[c]["id"], list=[R[p]["id"] for p in L]))
        open(os.path.join(words.ASKED, name + ".md"), "w").write(PROMPT.format(n=len(part), k=LIST, shows="\n".join(t))); print(name, len(part))
    f = os.path.join(words.ASKED, "pick-key.json"); json.dump(coding.read(f) | idx, open(f, "w"), indent=0)


def keep(writer):
    P = coding.read(PICKS); bad = []
    for n, rows in coding.read(os.path.join(words.ASKED, "pick-key.json")).items():
        f = os.path.join(words.ANSWERS, n + ".json")
        if not os.path.exists(f): continue
        got = {x["show"]: x for x in json.load(open(f))}
        for r in rows:
            x = got.get(r["show"])
            if not x or not all(isinstance(x.get(q), int) and 1 <= x[q] <= len(r["list"]) for q in ("best", "second")): bad.append((n, r["show"])); continue
            P[r["child"]] = dict(best=r["list"][x["best"] - 1], second=r["list"][x["second"] - 1], fit=x.get("fit"), list=r["list"], evidence=dict(tag="judged", by=writer, reason="Chosen from the finder's first fifteen, from masked opening words alone, in shuffled order."))
    json.dump(P, open(PICKS, "w"), indent=0); print(len(P), "picks; problems", bad[:5])


def score():
    d = pairs.setup(); R = d["R"]; P = coding.read(PICKS); at = {r["id"]: i for i, r in enumerate(R)}; F = d["F"][pairs.CHOSEN]; rows = []
    for c, ps in d["lin"].items():
        x = P.get(R[c]["id"])
        if not x: continue
        L = [at.get(i) for i in x["list"]]; inn = bool(set(L) & set(ps)); top = [int(p) for p in np.argsort(-F[c])[:3]]
        rows.append(dict(child=R[c]["id"], reader=at.get(x["best"]) in ps, reader2=bool({at.get(x["best"]), at.get(x["second"])} & set(ps)), finder=top[0] in ps, finder2=bool(set(top[:2]) & set(ps)), listed=inn, right_in_list=len(set(L) & set(ps)) / len(L), fit=x["fit"]))
    m = lambda k, W=rows: float(np.mean([w[k] for w in W])) if W else None; I = [w for w in rows if w["listed"]]; r1 = np.array([w["reader"] for w in rows], int); f1 = np.array([w["finder"] for w in rows], int); a, b = int(((r1 > f1)).sum()), int((f1 > r1).sum())
    from scipy.stats import binomtest
    out = dict(evidence=dict(tag="calculated", method="picks.json against stated lineage"), shows=len(rows), on_the_list=m("listed"), all=dict(reader_first=m("reader"), finder_first=m("finder"), reader_first_two=m("reader2"), finder_first_two=m("finder2")),
        when_on_the_list=dict(shows=len(I), reader_first=m("reader", I), finder_first=m("finder", I), blind_pick=m("right_in_list", I)), reader_only=a, finder_only=b, p=float(binomtest(a, a + b).pvalue) if a + b else None,
        fit={str(f): dict(shows=len(W), right=m("reader", W)) for f in range(4) for W in [[w for w in rows if w["fit"] == f]] if W})
    pool.save("picks-score.json", out); print(json.dumps(pool.tidy(out, 2), indent=1))


if __name__ == "__main__":
    a = sys.argv[1:]; dict(ask=ask, keep=keep, score=score)[a[0]](*a[1:])
