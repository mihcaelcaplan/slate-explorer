"""A second finder: which earlier show does this one FEEL most like, not descend from? Writes data/twists/feel.json.

  feel.py              both finders on both answer keys (stated origins, critics' comparisons)
  feel.py ask          prompts for the blind reader, two questions over the same lists (premise, feel)
  feel.py keep <who>   answers -> feel-reads.json, then scored by feel.py
Feel = tone profile (closeness to the maps lane's probe sentences, ten feelings, less the text's own mean, two models) + genre +
treatment (comedy or not, animated, language, sketch or anthology or serial). Weights equal and set before any scoring: there
are 26 shows with a critic's parent, far too few to tune on. Only wonder and dread passed that lane's tests, so a version with
those two alone is scored too. `fame` (pages with long premises, many seasons) is there because critics name shows people know.
"""
import collections, json, os, re, sys
import numpy as np
import coding, critics, pairs, parents, pool, words
from parents import unit

LISTS = os.path.join(pool.OUT, "feel-reads.json"); LIST = 15
FEELQ = """For each B, say which earlier show it would feel most like to watch: the one a critic would name to tell a friend what B is like.
What counts is the mood and the treatment (warm or cold, funny or grave, how close the danger is, how odd or plain the world is,
how fast it moves, whether it comforts or unsettles). Sharing a subject, a job or a place does not count by itself."""


def tone(R, only=None):
    P = json.load(open(os.path.join(pool.ROOT, "scripts/tone/probes.json")))["feelings"]; F = list(P); T = [r["text"] for r in R]; out = []
    for m in ("minilm", "bge-small"):
        V = pool.embed(m, T); S = np.stack([(V @ pool.embed(m, P[f]).T).mean(1) for f in F], 1); S = S - S.mean(1, keepdims=True); S = (S - S.mean(0)) / S.std(0)
        out.append(S if only is None else S[:, [F.index(f) for f in only]])
    return np.hstack(out)


def treatment(R):
    say = lambda r, w: bool(re.search(w, " ".join(map(str, r["genres"])), re.I))
    return np.array([["comedy" in r["kinds"], r["animated"], r["non_english"], r["childrens"], r["limited"], say(r, "sketch|anthology"), say(r, "sitcom"), say(r, "soap|telenovela")] for r in R], float)


def finders(d):
    R, B = d["R"], d["B"]; z = lambda S: (S - S[B].mean()) / S[B].std(); near = lambda X: -np.sqrt(np.maximum(0, (X ** 2).sum(1)[:, None] + (X ** 2).sum(1)[None] - 2 * X @ X.T))
    cos = lambda X: unit(X) @ unit(X).T; G = parents.kinds_table(R)[1]; J = (G @ G.T) / np.maximum(1, G.sum(1)[:, None] + G.sum(1)[None] - G @ G.T); W = near(treatment(R))
    fame = np.log1p([len(r["premise"].split()) for r in R]) + np.log1p([r["seasons"] or 0 for r in R]); fame = np.broadcast_to(fame[None], B.shape)
    t10, t2 = z(cos(tone(R))), z(near(tone(R, ("wonder", "dread")))); prem = d["F"][pairs.CHOSEN]; pz = z(np.where(B, prem, 0)); feel = t10 + z(J) + z(W)
    mask = lambda S: np.where(B, S, -np.inf)
    return {"premise": prem, "feel": mask(feel), "feel, wonder and dread only": mask(t2 + z(J) + z(W)), "tone alone": mask(t10), "genre and treatment alone (no tone)": mask(z(J) + z(W)), "premise and feel together": mask(pz + z(feel)),
            "fame alone": mask(z(fame)), "feel and fame": mask(feel + z(fame)), "premise and fame": mask(pz + z(fame)), "baseline: same genre, nearest year": d["F"]["baseline: same genre, nearest year"]}


def truths(d):
    R = d["R"]; at = {k: i for i, r in enumerate(R) for a in r["alias"] for k in (f"pool/{a}", f"roster/{a}")}; C = collections.defaultdict(dict)
    for e in json.load(open(os.path.join(pool.ROOT, "data/reviews/parent_truth.json")))["edges"]:
        c = at.get(e["child_ref"])
        if e["grade"] == "contrast" or c is None: continue
        for p in e["parent_refs"]:
            if p in at and pool.earlier(R[at[p]]["when"], R[c]["when"]): C[c][at[p]] = e["grade"]
    return {"stated by Wikipedia": dict(d["lin"]), "named by critics": dict(C)}


def lists(d, F, T):
    """The same lists for both questions: a right parent put in among fourteen others, seven from each finder, never first by rule.
    So this tests the reader alone; how often a parent reaches a list by itself is the finders' score above."""
    rng = np.random.default_rng(23); out = []
    for name, t in T.items():
        kids = sorted(t); kids = [kids[i] for i in rng.permutation(len(kids))[:60]]
        for c in kids:
            right = int(rng.choice(sorted(t[c]))); L = [right]
            for k in ("premise", "feel"):
                for p in np.argsort(-F[k][c]):
                    if sum(1 for _ in L) >= (8 if k == "premise" else 15): break
                    if int(p) not in L and int(p) not in t[c] and np.isfinite(F[k][c, p]): L.append(int(p))
            out.append(dict(truth=name, c=c, right=right, L=[L[i] for i in rng.permutation(len(L))]))
    return [out[i] for i in rng.permutation(len(out))]


def ask(d, F, T):
    import pick
    R = d["R"]; X = lists(d, F, T); key = []
    old = pick.PROMPT[pick.PROMPT.index("For each B, say"):pick.PROMPT.index("Judge only from")]
    for j, x in enumerate(X): key.append(dict(show=f"s{j + 1:03d}", truth=x["truth"], child=R[x["c"]]["id"], right=R[x["right"]]["id"], list=[R[p]["id"] for p in x["L"]]))
    body = lambda S: "\n".join(f"{k['show']}\nB: {R[x['c']]['text']}\n" + "\n".join(f"{q + 1}. {R[p]['text']}" for q, p in enumerate(x["L"])) + "\n" for k, x in S)
    S = list(zip(key, X)); h = (len(S) + 1) // 2
    for q in ("premise", "feel"):
        for i, part in enumerate((S[:h], S[h:])):
            t = pick.PROMPT.replace(old, FEELQ + "\n\n").replace('1 if a loose likeness, 2 if B is\nplainly that show with a change, 3 if it looks like a remake or a spin-off', '1 if a loose likeness, 2 if B would\nplainly please the same viewer in the same mood, 3 if the two would feel nearly the same').replace("0 if B owes nothing to any of them", "0 if B feels like none of them") if q == "feel" else pick.PROMPT
            open(os.path.join(words.ASKED, f"feel-{q}-{i + 1}.md"), "w").write(t.format(n=len(part), k=LIST, shows=body(part)))
    json.dump(key, open(os.path.join(words.ASKED, "feel-key.json"), "w"), indent=0); print(len(key), "shows,", collections.Counter(k["truth"] for k in key))


def keep(who):
    key = json.load(open(os.path.join(words.ASKED, "feel-key.json"))); got = {}
    for q in ("premise", "feel"):
        for i in (1, 2):
            for x in json.load(open(os.path.join(words.ANSWERS, f"feel-{q}-{i}.json"))): got[(q, x["show"])] = x
    for k in key:
        for q in ("premise", "feel"): x = got[(q, k["show"])]; at = lambda n: k["list"][n - 1] if isinstance(n, int) and 1 <= n <= len(k["list"]) else None; k[q] = dict(best=at(x["best"]), second=at(x["second"]), fit=x.get("fit"))      # a number off the list is no answer: a miss
    json.dump(dict(evidence=dict(tag="judged", by=who, reason="Two fresh readers per question, same shuffled lists, masked opening words."), reads=key), open(LISTS, "w"), indent=0); print(len(key), "kept")


def main():
    d = pairs.setup(); F = finders(d); T = truths(d); do = sys.argv[1] if len(sys.argv) > 1 else "score"
    if do == "ask": return ask(d, F, T)
    if do == "keep": return keep(sys.argv[2])
    out = {}
    for n, t in T.items():
        out[n] = {}
        for k, S in F.items():
            rk = parents.ranks(S, t); r = np.array([v[0] for v in rk.values()]); N = np.array([v[1] for v in rk.values()]); out[n][k] = dict(**parents.score(rk), top15=float((r <= 15).mean()), closer_than=float(1 - ((r - .5) / N).mean()))
        print("==", n, len(t)); [print(f"   {k:38s}", {a: round(v[a], 2) for a in ("top1", "top10", "top15", "closer_than", "median_place")}) for k, v in out[n].items()]
    g = {k: {c: v[0] / v[1] for c, v in parents.ranks(F[k], T["named by critics"]).items()} for k in ("premise", "feel")}; dif = np.array([g["premise"][c] - g["feel"][c] for c in g["feel"]]); rng = np.random.default_rng(0); null = [(dif * rng.choice([-1, 1], len(dif))).mean() for _ in range(5000)]
    out["feel closer than premise, critics"] = dict(gain=float(dif.mean()), p=float((1 + sum(abs(x) >= abs(dif.mean()) for x in null)) / 5001)); print(out["feel closer than premise, critics"])
    if os.path.exists(LISTS):
        X = json.load(open(LISTS))["reads"]; out["reader, right parent put on the list"] = o = {}
        for n in T:
            W = [x for x in X if x["truth"] == n]; o[n] = dict(shows=len(W), blind_pick=1 / LIST, both_questions_same_answer=float(np.mean([x["premise"]["best"] == x["feel"]["best"] for x in W])), **{q: dict(right_first=float(np.mean([x[q]["best"] == x["right"] for x in W])), right_in_two=float(np.mean([x["right"] in (x[q]["best"], x[q]["second"]) for x in W]))) for q in ("premise", "feel")})
            print("reader", n, pool.tidy(o[n], 2))
    pool.save("feel.json", dict(evidence=dict(tag="calculated", method=__doc__.strip().replace("\n", " ")), **out))


if __name__ == "__main__": main()
