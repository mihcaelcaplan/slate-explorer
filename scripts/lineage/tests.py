"""Does a parent's run say anything about its child's? -> data/lineage/tests.json

  scripts/embed/.venv/bin/python scripts/lineage/tests.py

Child: scripted series for adults that began 1980-2021, not limited, animated or for children, with a season count.
Run: 3 or more seasons ("long"), and log2 of the season count. Both are judged against other shows of the same network and
five-year period (shows.Base), the child itself left out.
Chance: (1) rates - each child replaced by a random show of its own network and period; (2) links between parent and child -
the parents dealt out again at random among the children, whole parents at a time, so that a parent with many children
counts once. 10,000 rounds each. q corrects p for all tests in the file (Benjamini-Hochberg)."""
import collections, json, os, re
import numpy as np
from scipy.stats import spearmanr
from shows import OUT, POOL, REMAKE, REVIVE, FOLLOW, SPIN, Base, eligible, load, long_run, size
# Children the pools hold that are improvisation, hidden camera, clip or rescue shows and not stories. Set before any result was seen.
NOT_STORIES = {"abc/whose-line-is-it-anyway", "abc/trust-us-with-your-life", "bbc/999", "nbc/betty-whites-off-their-rockers", "itv/off-their-rockers", "nbc/thank-god-youre-here"}
N = 10000; rng = np.random.default_rng(2026); RESULTS = []


def country(v):
    t = " ".join(v).lower(); return {n for n, w in dict(us=r"united states|\bu\.?s\.?a?\b|american", uk=r"united kingdom|\bu\.?k\.?\b|england|britain|british|scotland|wales").items() if re.search(w, t)} | {x.lower().strip() for x in v if not re.search(r"united|\bu\.?[sk]\b|england|britain|british|american|scotland|wales", x, re.I)}


def kind_of(j, c, foreign):
    """Pages say "based on" for remakes, spin-offs and new versions alike, so country and title sort those out."""
    same_title = re.sub(r"[^a-z0-9]", "", c["title"].lower()) == re.sub(r"[^a-z0-9]", "", re.sub(r"_?\(.*?\)", "", j["parent_title"].lower()))
    if j["kind"] in REMAKE: return "remake" if foreign or j["kind"] == "remake_of" else "revival" if same_title else "spin-off"
    return "spin-off" if j["kind"] in SPIN else "revival" if j["kind"] in REVIVE else "follow-on"


def add(part, name, **k): RESULTS.append(dict(part=part, test=name, **k)); print(part, "|", name, "|", k, flush=True)


def rate(part, name, C, pool, B):
    """Share of long runs among these children against the share expected from network and period."""
    if len(C) < 8: return add(part, name, n=len(C), verdict="too few")
    cell = collections.defaultdict(list); [cell[x["network"], x["start"] // 5].append(x) for x in pool]
    got = np.mean([long_run(x) for x in C]); exp = np.mean([B(x) for x in C]); sims = np.zeros(N); more = np.zeros(N)
    for x in C:
        near = [y for y in cell[x["network"], x["start"] // 5] if y is not x]; near = near if len(near) >= 5 else [y for y in pool if y["start"] // 5 == x["start"] // 5 and y is not x]
        v = np.array([long_run(y) for y in near]); s = np.array([size(y) for y in near]); i = rng.integers(0, len(near), N); sims += v[i]; more += s[i]
    sims /= len(C); more /= len(C); two = lambda s, g: float((1 + (np.abs(s - s.mean()) >= abs(g - s.mean()) - 1e-12).sum()) / (N + 1))
    add(part, name, n=len(C), long=round(float(got), 3), expected=round(float(exp), 3), chance_range=[round(float(np.quantile(sims, q)), 3) for q in (.025, .975)], p=two(sims, got),
        mean_seasons_log2=round(float(np.mean([size(x) for x in C])), 2), expected_log2=round(float(more.mean()), 2), p_log2=two(more, np.mean([size(x) for x in C])))


def linked(part, name, rows, key, note=None):
    """Rank correlation of a number of the parent (or of the pair) with the child's run beyond its base rate."""
    rows = [r for r in rows if r[key] is not None]
    if len(rows) < 12: return add(part, name, n=len(rows), verdict="too few")
    x, y, z = (np.array([r[k] for r in rows], float) for k in (key, "over", "over_log2")); ps = sorted({r["parent"] for r in rows}); g = np.array([ps.index(r["parent"]) for r in rows])
    if len(ps) < 10 or len(set(x)) < 2: return add(part, name, n=len(rows), parents=len(ps), verdict="too few")
    single = len({(a, b) for a, b in zip(g, x)}) == len(ps); one = np.array([x[g == k][0] for k in range(len(ps))]); a, b = spearmanr(x, y)[0], spearmanr(x, z)[0]; na, nb = np.empty(N // 5), np.empty(N // 5)
    for i in range(N // 5): v = one[rng.permutation(len(ps))][g] if single else x[rng.permutation(len(x))]; na[i], nb[i] = spearmanr(v, y)[0], spearmanr(v, z)[0]
    p = lambda n, v: round(float((1 + (np.abs(n) >= abs(v)).sum()) / (len(n) + 1)), 4)
    add(part, name, n=len(rows), parents=len(ps), correlation_long=round(float(a), 3), p=p(na, a), correlation_log2=round(float(b), 3), p_log2=p(nb, b), smallest_visible=round(2.8 / np.sqrt(len(ps)), 2), **({"note": note} if note else {}))


def bins(part, name, rows, key, edges, labels):
    rows = [r for r in rows if r[key] is not None]
    if len(rows) < 20: return add(part, name, n=len(rows), verdict="too few")
    y = np.array([r["over"] for r in rows]); b = np.digitize([r[key] for r in rows], edges); k = len(labels)
    f = lambda b: sum((b == i).sum() * (y[b == i].mean() - y.mean()) ** 2 for i in range(k) if (b == i).any()); t = f(b); null = np.array([f(rng.permutation(b)) for _ in range(N // 2)])
    add(part, name, n=len(rows), p=round(float((1 + (null >= t).sum()) / (len(null) + 1)), 4), groups={labels[i]: dict(n=int((b == i).sum()), long=round(float(np.mean([r["long"] for r, c in zip(rows, b) if c == i])), 3), expected=round(float(np.mean([r["base"] for r, c in zip(rows, b) if c == i])), 3)) for i in range(k) if (b == i).any()})


def two(part, name, rows, key):
    rows = [r for r in rows if r[key] is not None]; g = np.array([bool(r[key]) for r in rows]); y = np.array([r["over"] for r in rows])
    if min(g.sum(), (~g).sum()) < 8: return add(part, name, n=len(rows), yes=int(g.sum()), no=int((~g).sum()), verdict="too few")
    f = lambda g: y[g].mean() - y[~g].mean(); t = f(g); null = np.array([f(rng.permutation(g)) for _ in range(N)]); m = lambda k, s: round(float(np.mean([r[k] for r, a in zip(rows, g) if a == s])), 3)
    add(part, name, yes=dict(n=int(g.sum()), long=m("long", True), expected=m("base", True)), no=dict(n=int((~g).sum()), long=m("long", False), expected=m("base", False)), difference=round(float(t), 3), p=round(float((1 + (np.abs(null) >= abs(t)).sum()) / (N + 1)), 4))


def order(part, name, rows):
    """Later against earlier children of one parent: place shuffled inside each parent."""
    G = collections.defaultdict(list); [G[r["parent"]].append(r) for r in rows]; G = [sorted(v, key=lambda r: r["place"]) for v in G.values() if len({r["place"] for r in v}) > 1]
    if sum(map(len, G)) < 16: return add(part, name, n=sum(map(len, G)), parents=len(G), verdict="too few")
    c = lambda v: np.array(v, float) - np.mean(v); X = [c([r["place"] for r in v]) for v in G]; Y = [c([r["over"] for r in v]) for v in G]; f = lambda X: sum(a @ b for a, b in zip(X, Y)) / sum(a @ a for a in X); t = f(X); null = np.array([f([rng.permutation(a) for a in X]) for _ in range(N)])
    add(part, name, n=sum(map(len, G)), parents=len(G), change_in_long_per_later_place=round(float(t), 3), p=round(float((1 + (np.abs(null) >= abs(t)).sum()) / (N + 1)), 4), first=round(float(np.mean([v[0]["over"] for v in G])), 3), last=round(float(np.mean([v[-1]["over"] for v in G])), 3))


def main():
    S, _ = load(); K = {x["key"]: x for x in S.values()}; pool = [x for x in S.values() if eligible(x)]; B, Bs = Base(pool, long_run), Base(pool, size); J = json.load(open(os.path.join(OUT, "pairs.json")))["pairs"]
    add("check", "all eligible shows", n=len(pool), long=round(float(np.mean([long_run(x) for x in pool])), 3), expected=round(float(np.mean([B(x) for x in pool])), 3))
    kids = collections.defaultdict(list); [kids[j["parent"]].append(K[j["child"]]["start"]) for j in J if K[j["child"]]["start"]]
    rows = []
    for j in J:
        c, p = K[j["child"]], j["parent_run"]
        if not eligible(c) or not p["start"] or p["start"] > c["start"] or p["unscripted"] or c["key"] in NOT_STORIES: continue
        ps = K.get(j["parent"]); pe = ps and eligible(ps); cc, pc = country(j["child_country"]), country(j["parent_country"]); foreign = bool(cc and pc and not cc & pc); j["parent_title"] = ps["title"] if ps else j["parent"].split("/wiki/")[1]; kind = kind_of(j, c, foreign)
        gap = None if p["end"] is None and not p.get("running") else c["start"] - (p["end"] or 9999); rows.append(dict(child=c["key"], parent=j["parent"], kind=kind, x=c, long=long_run(c), base=B(c), over=long_run(c) - B(c), over_log2=size(c) - Bs(c), parent_log2=float(np.log2(p["seasons"])) if p["seasons"] and not p["limited"] else None,
            then_log2=float(np.log2(min(p["seasons"], c["start"] - p["start"] + 1))) if p["seasons"] and not p["limited"] else None, parent_over=(size(ps) - Bs(ps)) if pe else None, gap=None if gap is None else max(gap, -1), foreign=foreign, same_network=j["same_network"], maker=j["shared_lead_makers"], maker_any=j["shared_makers"], place=sorted(kids[j["parent"]]).index(c["start"]) + 1, siblings=len(kids[j["parent"]]), parent_start=p["start"]))
    # One parent per child and kind: the most recent one, so that a chain (A, then B, then C) is read step by step.
    best = {}
    for r in rows:
        k = r["child"], r["kind"]
        if k not in best or r["parent_start"] > best[k]["parent_start"]: best[k] = r
    rows = list(best.values()); of = lambda *k: [r for r in rows if r["kind"] in k]; ch = lambda R: list({r["child"]: r["x"] for r in R}.values()); print({k: len(of(k)) for k in ("remake", "spin-off", "revival", "follow-on")})
    A = of("remake"); F = [r for r in A if r["foreign"]]; X = [r for r in A if not r["same_network"]]
    rate("a", "remakes of a show: long runs", ch(A), pool, B); rate("a", "remakes from another country: long runs", ch(F), pool, B)
    for lab, R in (("all remakes", A), ("from another country", F), ("another network", X)): linked("a", f"original's seasons and remake's run, {lab}", R, "parent_log2")
    linked("a", "original's seasons by the time the remake began, all remakes", A, "then_log2")
    two("a", "original ran 3+ seasons or not, all remakes", [dict(r, k=None if r["parent_log2"] is None else r["parent_log2"] > 1.5) for r in A], "k")
    lab = ["parent still running", "same year to 2 years after", "3 to 10 years after", "11 or more years after"]; ed = [0, 3, 11]
    for name, R in (("spin-offs", of("spin-off")), ("reboots and revivals", of("revival")), ("sequels and prequels", of("follow-on")), ("all three", of("spin-off", "revival", "follow-on"))):
        rate("b", f"{name}: long runs", ch(R), pool, B); linked("b", f"{name}: parent's seasons and child's run", R, "parent_log2"); linked("b", f"{name}: parent's run beyond its own base and child's run", R, "parent_over", "Parents that are themselves eligible pool shows."); linked("b", f"{name}: parent's seasons by the time the child began", R, "then_log2"); bins("b", f"{name}: gap after the parent", R, "gap", ed, lab)
    alln = of("spin-off", "revival", "follow-on", "remake")
    order("c", "later children of the same parent, all kinds", alln); order("c", "later children of the same parent, spin-offs", of("spin-off")); linked("c", "number of children and each child's run", alln, "siblings")
    for name, R in (("spin-offs, revivals and follow-ons", of("spin-off", "revival", "follow-on")), ("all kinds", alln)): two("d", f"shares a creator, developer or showrunner with the parent: {name}", R, "maker"); two("d", f"shares any credited writer or producer: {name}", R, "maker_any"); two("d", f"same network as the parent: {name}", R, "same_network")
    # Checks on the rates: (1) shows without a season count put back as short runs; (2) one child per parent, the first; (3) by country of the network.
    U = [dict(x, seasons=x["seasons"] or 1) for x in S.values() if eligible(dict(x, seasons=x["seasons"] or 1))]; BU = Base(U, long_run); KU = {x["key"]: x for x in U}; uk = {"bbc", "itv", "channel-4", "sky"}
    lone = [j for j in J if j["child"] in KU and not K[j["child"]]["seasons"] and j["child"] not in NOT_STORIES and j["parent_run"]["start"] and j["parent_run"]["start"] <= K[j["child"]]["start"]]
    for name, kinds, raw in (("spin-offs", ("spin-off",), SPIN), ("remakes", ("remake",), REMAKE)):
        R = of(*kinds); rate("check", f"{name}, shows without a season count kept as short runs", [KU[k] for k in sorted({r["child"] for r in R} | {j["child"] for j in lone if j["kind"] in raw})], U, BU)
        first = {}; [first.setdefault(r["parent"], r) for r in sorted(R, key=lambda r: r["x"]["start"])]; rate("check", f"{name}, first child of each parent only", ch(list(first.values())), pool, B)
        rate("check", f"{name}, US networks", [x for x in ch(R) if x["network"] not in uk], pool, B); rate("check", f"{name}, UK networks", [x for x in ch(R) if x["network"] in uk], pool, B)
    P = [(r, k) for r in RESULTS for k in ("p", "p_log2") if k in r]; P.sort(key=lambda t: t[0][t[1]]); q = 1
    for i in range(len(P), 0, -1): r, k = P[i - 1]; q = min(q, r[k] * len(P) / i); r["q" + k[1:]] = round(q, 4)
    top = sorted(kids.items(), key=lambda t: -len(t[1]))[:15]
    json.dump(dict(note=__doc__, evidence={k: {"tag": "calculated", "method": "scripts/lineage/tests.py on data/lineage/pairs.json and data/pool"} for k in ("results", "fertile_parents", "pairs_used")}, results=RESULTS, fertile_parents=[dict(parent=k, children_in_pools=len(v)) for k, v in top],
                   pairs_used=[dict({k: r[k] for k in ("child", "parent", "kind", "gap", "place", "siblings", "maker", "same_network", "foreign", "long")}, expected=round(r["base"], 3)) for r in rows]), open(os.path.join(OUT, "tests.json"), "w"), indent=1, default=lambda v: v.item())
    print("--- lowest q:", [(r["test"], k, r[k], r["q" + k[1:]]) for r, k in P[:8]])


if __name__ == "__main__": main()
