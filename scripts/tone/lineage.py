"""Does a child keep its parent's tone? Shows with a parent stated by Wikipedia -> data/tone/lineage.json

Two readings of 35 words differ even for one show. So each parent and child pair is compared with two yardsticks:
two different stretches of text about the SAME show (as alike as our reading can ever find), and random pairs.
"""
import collections, json, os, re, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np
import reader as T, publish as P, views


TV = {"spin_off_of", "sequel_to", "prequel_to", "remake_of", "reboot_of", "revival_of"}


def parents_of(rows):
    """(child, parent, kind) where both are shows with a readable opening. The parent is found by the pool's own id, else
    by its Wikipedia page, else, for links that can only mean a series, by a title that one earlier show alone has."""
    page = lambda u: (u or "").split("/wiki/")[-1].replace("_", " ").lower() or None; norm = lambda t: re.sub(r"[^a-z0-9]+", " ", re.sub(r"\((?:[^)]*(?:series|TV)[^)]*)\)", "", str(t or ""), flags=re.I).lower()).strip()
    year = lambda r: str(r["record"].get("first_release") or "9999")[:4]
    byid, bypage, bytitle = {r["id"]: i for i, r in enumerate(rows)}, {page(r["record"].get("wikipedia_url")): i for i, r in enumerate(rows)}, collections.defaultdict(list); out = {}
    for i, r in enumerate(rows): bytitle[norm(r["title"])].append(i)
    for i, r in enumerate(rows):
        for l in (x for x in (r["record"].get("lineage") or []) if isinstance(x, dict)):
            j = byid.get(l.get("pool_id"));
            if j is None and page(l.get("wikipedia_url")): j = bypage.get(page(l["wikipedia_url"]))
            if j is None and (l.get("kind") in TV or l.get("target_is_show")):
                c = [x for x in bytitle.get(norm(l.get("title")), []) if x != i and year(rows[x]) <= year(r)]; j = c[0] if len(c) == 1 else None
            if j is not None and j != i and year(rows[j]) <= year(r): out.setdefault((i, j), l.get("kind"))
    return [(a, b, k) for (a, b), k in out.items()]


def families(pairs):
    up = {}
    def find(x):
        while up.setdefault(x, x) != x: x = up[x]
        return x
    for a, b, *_ in pairs: up[find(a)] = find(b)
    return np.array([find(a) for a, *_ in pairs])


def corr(x, y): return float(np.corrcoef(x, y)[0, 1])


def compare(z, pairs, genre, year, same, rng, says):
    """z: the readings of one feeling. same: (first stretch, second stretch) readings of single shows."""
    a, b = np.array([p[0] for p in pairs]), np.array([p[1] for p in pairs]); fam = families(pairs); F = np.unique(fam); n = len(z); r = corr(z[a], z[b])
    boot = [corr(z[a][i], z[b][i]) for i in (np.concatenate([np.flatnonzero(fam == f) for f in rng.choice(F, len(F))]) for _ in range(1000))]
    top = corr(*same); tb = [corr(same[0][i], same[1][i]) for i in (rng.integers(0, len(same[0]), len(same[0])) for _ in range(1000))]
    # another show of the parent's years and genre in the parent's place: what kinship adds to "both are crime dramas of 2005"
    def stand_in(j):
        c = [k for k in range(n) if k != j and genre[k] & genre[j] and abs(year[k] - year[j]) <= 5]; return rng.choice(c) if c else rng.integers(n)
    sib = [corr(z[a], z[np.array([stand_in(j) for j in b])]) for _ in range(200)]
    gap = np.abs(z[a] - z[b]).mean(); any_ = np.mean([np.abs(z[a] - z[rng.permutation(b)]).mean() for _ in range(500)]); same_gap = np.abs(same[0] - same[1]).mean()
    kept = r / top if top > 0 else None; kb = np.array(boot) / np.array(tb)
    s = lambda i: says[i]; both = [(s(i), s(j)) for i, j in zip(a, b) if "cannot say" not in (s(i), s(j))]
    exp = [np.mean([x != y for x, y in ((s(i), s(j)) for i, j in zip(a, rng.permutation(b))) if "cannot say" not in (x, y)] or [np.nan]) for _ in range(300)]
    d = z[a] - z[b]; db = [d[i].mean() for i in (np.concatenate([np.flatnonzero(fam == f) for f in rng.choice(F, len(F))]) for _ in range(1000))]
    # does the child sit nearer the middle than its parent only because extreme parents were noisy readings? slope tells
    return dict(pairs=len(pairs), families=len(F), alike=r, alike_low=float(np.quantile(boot, .05)), alike_high=float(np.quantile(boot, .95)), same_show=top, same_shows=len(same[0]), same_genre_and_years=float(np.mean(sib)), same_genre_high=float(np.quantile(sib, .95)),
                share_of_tone_kept=kept, kept_low=float(np.quantile(kb, .05)), kept_high=float(np.quantile(kb, .95)), distance=float(gap), distance_random=float(any_), distance_same_show=float(same_gap),
                clear_pairs=len(both), clear_flips=sum(x != y for x, y in both), flips_if_random=float(np.nanmean(exp)), up=sum(x == "high" and y == "low" for x, y in both), down=sum(x == "low" and y == "high" for x, y in both), shift=float(d.mean()), shift_low=float(np.quantile(db, .05)), shift_high=float(np.quantile(db, .95)))


def genres(r): return {g.strip().lower() for x in (r["record"].get("genres") or []) for g in re.split(r"[,/]", str(x)) if g.strip()}


def main():
    rows = P.everyone(); op = P.openings(rows); keep = [i for i, x in enumerate(op) if len(x.split()) >= T.roster.SHORT]; rows, op = [rows[i] for i in keep], [op[i] for i in keep]
    k = json.load(open(P.SCALE)); t = P.tests(); short, rel = t["read_from_short_text"]["opening"], t["short"]["both_models"]["opening"]; ref = np.array(k["reference"]); each, Z = P.scale(P.raw(op), k); pairs = parents_of(rows)
    long = [r for r in rows if len(((r["record"].get("premise_text")) or "").split()) >= 90]; m = T.roster.masked([r["record"]["premise_text"] for r in long], [r["id"] for r in long], titles=[r["title"] for r in long]); W = [x.split() for x in m]; W = [w for w in W if len(w) >= 70]
    s1, s2 = (P.scale(P.raw([" ".join(w[i:i + 35]) for w in W]), k)[1] for i in (0, 35)); rng = np.random.default_rng(0)
    print(len(rows), "shows,", len(pairs), "stated pairs,", len(W), "shows with two stretches", dict(collections.Counter(p[2] for p in pairs)))
    year = [int(str(r["record"].get("first_release") or "2000")[:4]) for r in rows]; g = [genres(r) for r in rows]; out = dict(evidence=dict(tag="calculated", method="Tone of the first 35 words of each show; parents as stated on the child's Wikipedia page. Ranges resample whole families."), kinds=collections.Counter(p[2] for p in pairs), feelings={}, by_kind={})
    if len(pairs) < 20: print("too few pairs to say anything"); return
    for e in short:
        f = T.FEELINGS.index(e); says = [P.reading(each, Z, i, f, e, rel[e], ref)["says"] for i in range(len(rows))]
        out["feelings"][e] = compare(Z[:, f], pairs, g, year, (s1[:, f], s2[:, f]), rng, says)
        for kind, n in out["kinds"].items():
            q = [p for p in pairs if p[2] == kind]
            if n >= 25: out["by_kind"].setdefault(kind, {})[e] = {x: v for x, v in compare(Z[:, f], q, g, year, (s1[:, f], s2[:, f]), rng, says).items() if x in ("pairs", "families", "alike", "alike_low", "alike_high", "share_of_tone_kept", "clear_pairs", "clear_flips", "shift")}
    for v in out["feelings"].values(): v["pairs_needed"] = int(np.ceil((1.645 / (.3 * v["same_show"])) ** 2))        # for the share kept to be known within 0.3 either way
    out["enough"] = all(v["pairs"] >= v["pairs_needed"] for v in out["feelings"].values()); out["reads_as"] = "A rate." if out["enough"] else "Too few pairs for a rate: do not use these numbers as one."
    tidy = lambda x: {k: tidy(v) for k, v in x.items()} if isinstance(x, dict) else round(x, 3) if isinstance(x, float) else x
    out = tidy(dict(out, kinds=dict(out["kinds"]))); json.dump(out, open(os.path.join(views.OUT, "lineage.json"), "w"), indent=1); [print(e, r) for e, r in out["feelings"].items()]; [print(kd, r) for kd, r in out["by_kind"].items()]


if __name__ == "__main__": main()
