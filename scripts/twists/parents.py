"""Which earlier show does each show most descend from? And is the finder any good? Writes data/twists/parents.json.

A finder scores every strictly earlier show for a child. It never sees titles, names, platforms or the stated origins; those
are the held-out answers. Tested on: stated lineage (spin-off, remake, same world) and our own `resembles` judgements.
"""
import collections, glob, json, os, re
import numpy as np
import pool
from pool import plain

TOP = 3
Z = {}                          # the means and spreads the chosen finder used, so ask.py scores a new text the same way


def unit(X): return X / np.maximum(1e-9, np.linalg.norm(X, axis=1, keepdims=True))


def kinds_table(R):
    names = sorted({k for r in R for k in r["kinds"]}); return names, np.array([[k in r["kinds"] for k in names] for r in R], float)


def close(V, B, hub=False):
    """Cosine. With `hub`, a show that is close to everybody (a hub) is marked down by its mean closeness to its ten nearest."""
    V = unit(V - V.mean(0)); S = V @ V.T
    if hub:
        T = S.copy(); np.fill_diagonal(T, -9); r = np.sort(T, 1)[:, -10:].mean(1); S = 2 * S - r[None, :] - r[:, None]
    return np.where(B, S, -np.inf)


def finders(R, B, rng=np.random.default_rng(0)):
    text, named = [r["text"] for r in R], [r["named"] for r in R]
    V = {m: pool.embed(m, text) for m in ("minilm", "bge-small", "mpnet")}
    G = kinds_table(R)[1]; J = (G @ G.T) / np.maximum(1, G.sum(1)[:, None] + G.sum(1)[None] - G @ G.T)
    t = np.array([r["when"][0] + (r["when"][1] or 6) / 12 for r in R]); gap = np.abs(t[:, None] - t[None])
    z = lambda S: (S - S[B].mean()) / S[B].std()
    def note(n, S): Z[n] = (float(S[B].mean()), float(S[B].std())); return z(np.where(B, S, 0))
    C = {m: close(v, B) for m, v in V.items()}; H = {m: close(v, B, True) for m, v in V.items()}
    both = sum(note(m, H[m]) for m in V); note("genre", J)
    F = {"text": C["minilm"], "text, hubs marked down": H["minilm"], "second model": C["bge-small"], "third model": C["mpnet"],
         "three models": np.where(B, both, -np.inf), "three models and genre": np.where(B, both + 1.5 * z(J), -np.inf),
         "names left in (cheating)": close(pool.embed("minilm", named), B),
         "baseline: same genre, nearest year": np.where(B, J * 1000 - gap, -np.inf)}
    # "Most popular earlier show": we hold no audience figures, so popular means longest running (seasons).
    s = np.array([r["seasons"] or 0 for r in R], float); F["baseline: longest-running earlier show"] = np.where(B, s[None] + 1e-6 * rng.random(len(R))[None], -np.inf)
    return F, V


SHOWS = re.compile(r"\b(series|show|sitcom|miniseries|programme|program|serial|soap|television|tv|franchise)\b", re.I); NOT = re.compile(r"\b(novels?|books?|film|movie|play|radio|comics?|manga|podcast|video game|memoir|web series)\b", re.I)
KIN = ("spin_off_of", "sequel_to", "prequel_to", "remake_of", "reboot_of", "revival_of", "part_of_franchise", "same_universe_as", "preceded_by", "parody_of")


def stated(R):
    """Held-out answers: {child: {parent: kind}} from what Wikipedia states. "Based on" counts only when what it is based on
    is itself a show: a novel that shares its title with an older show is not that show. Two shows based on the same named
    work are kept as a kind of their own. Same-world pairs come from the rosters."""
    by, at = collections.defaultdict(list), {}
    for i, r in enumerate(R):
        by[plain(r["title"])].append(i)
        for a in r["alias"]: at[a] = at["roster/" + a] = at["roster/" + a.split("/")[1]] = i
    pages = {r["url"].split("#")[0]: [i] for i, r in enumerate(R) if r["url"]}
    out = collections.defaultdict(dict); lost = []; w, works = collections.defaultdict(list), collections.defaultdict(set)
    link = lambda c, p, k: out[c].setdefault(p, k) if c != p and pool.earlier(R[p]["when"], R[c]["when"]) else None
    for i, r in enumerate(R):
        if r["world"]: w[r["world"]].append(i)
        for t in ([r["related"]] if isinstance(r["related"], str) else []):
            for j in by.get(plain(t), []): link(i, j, "related"); link(j, i, "related")
        for l in (x for x in r["lineage"] if isinstance(x, dict)):
            k, what = l.get("kind") or "stated", f"{l.get('target_type') or ''} {l.get('target_description') or ''}"
            if l.get("pool_id") in at: link(i, at[l["pool_id"]], k); continue
            kin = l.get("target_is_show") or k in KIN or (l.get("target_is_show") is None and SHOWS.search(what) and not NOT.search(what))
            if kin and not (NOT.search(what) and not SHOWS.search(l.get("target_type") or "")):
                page = (l.get("wikipedia_url") or "").split("#")[0]
                hit = pages.get(page) or [j for j in by.get(plain(l.get("title")), []) if j != i and not page]      # a page we do not hold is another show
                hit = [j for j in hit if pool.earlier(R[j]["when"], r["when"]) and (page or r["year"] - R[j]["year"] <= 15)]      # by title alone, only a recent namesake
                if not hit: lost.append((r["title"], k, l.get("title")))
                for j in hit: link(i, j, k)
            elif l.get("title"): works[(plain(l["title"]), plain((l.get("by") or [""])[0]))].add(i)
    for n, m in (*((("same world"), m) for m in w.values()), *(("same source work", m) for (t, b), m in works.items() if b)):
        for i in m:
            for j in m: link(i, j, n)
    return out, lost


def resembles(R):
    at = {r["sid"]: i for i, r in enumerate(R) if r["source"] == "roster"}; out = collections.defaultdict(dict)
    for f in glob.glob(os.path.join(pool.ROOT, "data/relations/*.json")):
        for x in json.load(open(f)):
            a, b = at.get(x["from"]), at.get(x["to"])
            if x["type"] == "resembles" and a is not None and b is not None:
                for c, p in ((a, b), (b, a)):
                    if pool.earlier(R[p]["when"], R[c]["when"]): out[c][p] = x["layer"]
    return out


def ranks(S, truth):
    """Best rank of any right parent, and how many candidates there were."""
    return {c: (1 + min(int((S[c] > S[c, p]).sum() + ((S[c] == S[c, p]).sum() - 1) / 2) for p in ps), int(np.isfinite(S[c]).sum()), len(ps)) for c, ps in truth.items()}


def score(rk):
    r = np.array([v[0] for v in rk.values()]); n = np.array([v[1] for v in rk.values()])
    if not len(r): return dict(shows=0)
    return dict(shows=len(r), top1=float((r <= 1).mean()), top3=float((r <= 3).mean()), top10=float((r <= 10).mean()), mean_reciprocal_rank=float((1 / r).mean()), median_place=float(np.median(r)), candidates=float(np.median(n)))


def chance(rk):
    """A random earlier show, worked out exactly rather than drawn."""
    from math import comb
    hit = lambda k: float(np.mean([1 - comb(max(0, n - m), min(k, n)) / comb(n, min(k, n)) for _, n, m in rk.values()]))
    return dict(shows=len(rk), top1=hit(1), top3=hit(3), top10=hit(10)) if rk else dict(shows=0)


def test(F, truth):
    out = {k: score(ranks(S, truth)) for k, S in F.items()}
    out["baseline: random earlier show"] = chance(ranks(F["text"], truth)); return out


def main():
    R = pool.load(); B = pool.before(R); F, V = finders(R, B)
    lin, lost = stated(R); res = resembles(R)
    T = {"stated": test(F, lin), "resembles": test(F, res)}
    for k in sorted({k for v in lin.values() for k in v.values()}):
        T[f"stated: {k}"] = test(F, {c: {p: x for p, x in v.items() if x == k} for c, v in lin.items() if k in v.values()})
    for n, t in T.items():
        print("==", n)
        for k, v in t.items(): print(f"   {k:42s}", {a: round(b, 2) for a, b in v.items()})
    pool.save("parents.json", dict(evidence=dict(tag="calculated", method="Places of the stated parent among all strictly earlier shows, from masked opening words. `resembles`: our own judged pairs from data/relations."), pool=len(R), snapshot=json.load(open(os.path.join(pool.OUT, "snapshot.json"))), stated_by_kind=dict(collections.Counter(k for v in lin.values() for k in v.values())), tests=T))
    return R, B, F, V, lin, lost, res, T


if __name__ == "__main__":
    R, *_, lin, lost, res, T = main()
    print(len(lost), "stated sources not in the pool, e.g.", lost[:12])
    for c, v in list(lin.items())[:20]: print(R[c]["title"], "<-", [(R[p]["title"], k) for p, k in v.items()])
