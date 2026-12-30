"""Does a child keep its parent's tone? Shows with a parent stated by Wikipedia -> data/tone/lineage.json

Two readings of 35 words differ even for one show. So each parent and child pair is compared with two yardsticks:
two different stretches of text about the SAME show (as alike as our reading can ever find), and random pairs.
"""
import collections, json, os, re, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np
import reader as T, publish as P, views


TV = {"spin_off_of", "sequel_to", "prequel_to", "remake_of", "reboot_of", "revival_of"}

KIN = {"part_of_franchise", "same_universe_as"}       # related, but neither is the other's parent


def parents_of(rows):
    """(child, parent, kind) where both are shows with a readable opening. The parent is found by the pool's own id, else
    by its Wikipedia page, else, for links that can only mean a series, by a title that one earlier show alone has."""
    page = lambda u: (u or "").split("/wiki/")[-1].replace("_", " ").lower() or None; norm = lambda t: re.sub(r"[^a-z0-9]+", " ", re.sub(r"\((?:[^)]*(?:series|TV)[^)]*)\)", "", str(t or ""), flags=re.I).lower()).strip()
    year = lambda r: str(r["record"].get("first_release") or "9999")[:4]
    byid, bypage, bytitle = {r["id"]: i for i, r in enumerate(rows)}, {page(r["record"].get("wikipedia_url")): i for i, r in enumerate(rows)}, collections.defaultdict(list); out = {}
    for i, r in enumerate(rows): bytitle[norm(r["title"])].append(i)
    for i, r in enumerate(rows):
        for l in (x for x in (r["record"].get("lineage") or []) if isinstance(x, dict) and x.get("kind") not in KIN):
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


def copies(pairs, rows, op):
    """Pairs that say nothing: one page recorded twice, two shows that each name the other, or texts that share their wording."""
    w = lambda i: set(re.findall(r"[a-z]{4,}", op[i].lower())) - {"someone", "something", "somewhere"}; both = {(b, a) for a, b, _ in pairs}; page = lambda i: rows[i]["record"].get("wikipedia_url")
    return {(a, b) for a, b, _ in pairs if (page(a) and page(a) == page(b)) or (a, b) in both or len(w(a) & w(b)) > .4 * len(w(a) | w(b))}


def compare(z, pairs, genre, year, same, rng, says, same_parent=None):
    """z: the readings of one feeling. same: (first stretch, second stretch) readings of single shows."""
    a, b = np.array([p[0] for p in pairs]), np.array([p[1] for p in pairs]); fam = families(pairs); F = np.unique(fam); n = len(z); r = corr(z[a], z[b])
    boot = [corr(z[a][i], z[b][i]) for i in (np.concatenate([np.flatnonzero(fam == f) for f in rng.choice(F, len(F))]) for _ in range(1000))]
    top = corr(*same); tb = [corr(same[0][i], same[1][i]) for i in (rng.integers(0, len(same[0]), len(same[0])) for _ in range(1000))]
    if same_parent:               # child and parent are different kinds of text: the yardstick is the mean (geometric) of the two
        t2 = corr(*same_parent); tb2 = [corr(same_parent[0][i], same_parent[1][i]) for i in (rng.integers(0, len(same_parent[0]), len(same_parent[0])) for _ in range(1000))]; top, tb = float(np.sqrt(top * t2)), list(np.sqrt(np.array(tb) * np.array(tb2)))
    # another show of the parent's years and genre in the parent's place: what kinship adds to "both are crime dramas of 2005"
    def stand_in(j):
        c = [k for k in range(n) if k != j and genre[k] & genre[j] and abs(year[k] - year[j]) <= 5]; return rng.choice(c) if c else rng.integers(n)
    sib = [corr(z[a], z[np.array([stand_in(j) for j in b])]) for _ in range(200)]
    gap = np.abs(z[a] - z[b]).mean(); any_ = np.mean([np.abs(z[a] - z[rng.permutation(b)]).mean() for _ in range(500)]); same_gap = np.abs(same[0] - same[1]).mean()
    kept = r / top if top > 0 else None; kb = np.array(boot) / np.array(tb)
    # if tone falls on a bell curve: how often a child ends up on the other side of the middle from its parent
    crossed = lambda k: float(np.arccos(np.clip(k, -1, 1)) / np.pi)
    s = lambda i: says[i]; both = [(s(i), s(j)) for i, j in zip(a, b) if "cannot say" not in (s(i), s(j))]
    exp = [np.mean([x != y for x, y in ((s(i), s(j)) for i, j in zip(a, rng.permutation(b))) if "cannot say" not in (x, y)] or [np.nan]) for _ in range(300)]
    d = z[a] - z[b]; db = [d[i].mean() for i in (np.concatenate([np.flatnonzero(fam == f) for f in rng.choice(F, len(F))]) for _ in range(1000))]
    # does the child sit nearer the middle than its parent only because extreme parents were noisy readings? slope tells
    return dict(pairs=len(pairs), families=len(F), alike=r, alike_low=float(np.quantile(boot, .05)), alike_high=float(np.quantile(boot, .95)), same_show=top, same_shows=len(same[0]), same_genre_and_years=float(np.mean(sib)), same_genre_high=float(np.quantile(sib, .95)),
                share_of_tone_kept=kept, kept_low=float(np.quantile(kb, .05)), kept_high=float(np.quantile(kb, .95)), crosses=crossed(kept or 0), crosses_low=crossed(np.quantile(kb, .95)), crosses_high=crossed(np.quantile(kb, .05)), distance=float(gap), distance_random=float(any_), distance_same_show=float(same_gap),
                clear_pairs=len(both), clear_flips=sum(x != y for x, y in both), flips_if_random=float(np.nanmean(exp)), up=sum(x == "high" and y == "low" for x, y in both), down=sum(x == "low" and y == "high" for x, y in both), shift=float(d.mean()), shift_low=float(np.quantile(db, .05)), shift_high=float(np.quantile(db, .95)))


def genres(r): return {g.strip().lower() for x in (r["record"].get("genres") or []) for g in re.split(r"[,/]", str(x)) if g.strip()}


def main():
    rows = P.everyone(); op = P.openings(rows); keep = [i for i, x in enumerate(op) if len(x.split()) >= T.roster.SHORT]; rows, op = [rows[i] for i in keep], [op[i] for i in keep]; rng = np.random.default_rng(0)
    k = json.load(open(P.SCALE)); t = P.tests(); short, rel = t["read_from_short_text"]["opening"], t["short"]["both_models"]["opening"]; ref = np.array(k["reference"]); each, Z = P.scale(P.raw(op), k)
    stated = parents_of(rows); bad = copies(stated, rows, op); pairs = [p for p in stated if p[:2] not in bad]
    long = [r for r in rows if len(((r["record"].get("premise_text")) or "").split()) >= 90]; m = T.roster.masked([" ".join(r["record"]["premise_text"].split()[:260]) for r in long], [r["id"] for r in long], titles=[r["title"] for r in long]); W = [w for w in (x.split() for x in m) if len(w) >= 70]
    s1, s2 = (P.scale(P.raw([" ".join(w[i:i + 35]) for w in W]), k)[1] for i in (0, 35))
    year = [int(str(r["record"].get("first_release") or "2000")[:4]) for r in rows]; g = [genres(r) for r in rows]; n = len(rows)
    out = dict(evidence=dict(tag="calculated", method="Tone of the first 35 words of story of each work; parents as stated on the child's Wikipedia page. Ranges are 90% and resample whole families."),
               counts=dict(shows=n, show_pairs=len(pairs), left_out_as_copies=len(bad), show_kinds=dict(collections.Counter(p[2] for p in pairs))), show_to_show={}, by_kind={})
    print(out["counts"])
    f = os.path.join(views.OUT, "outside.json"); O = json.load(open(f)) if os.path.exists(f) else None
    if O:
        names = [w for w, v in O["works"].items() if v["medium"] != "show"]; at = {w: n + i for i, w in enumerate(names)}; med = [O["works"][w]["medium"] for w in names]; page = lambda u: u.split("/wiki/")[-1].replace("_", " ").split("#")[0]
        cross = {}
        for i, r in enumerate(rows):
            for l in (x for x in (r["record"].get("lineage") or []) if isinstance(x, dict) and x.get("wikipedia_url") and x.get("kind") not in KIN):
                w = page(l["wikipedia_url"]); w = w[:1].upper() + w[1:]; w = w if w in at else O["alias"].get(w)
                if w in at: cross.setdefault((i, at[w]), med[at[w] - n])
        cross = [(a, b, x) for (a, b), x in cross.items()]; out["counts"].update(outside_works=len(names), cross_pairs=len(cross), cross_kinds=dict(collections.Counter(p[2] for p in cross)), twins=len(O["twins"])); out.update(show_to_other={}, together={}, by_medium={}, cost_of_medium={}); print(out["counts"])
    for e in short:
        fe = T.FEELINGS.index(e); z = Z[:, fe]; says = [P.reading(each, Z, i, fe, e, rel[e], ref)["says"] for i in range(n)]; same = (s1[:, fe], s2[:, fe])
        out["show_to_show"][e] = compare(z, pairs, g, year, same, rng, says)
        for kind in sorted({p[2] for p in pairs}):
            q = [p for p in pairs if p[2] == kind]
            if len(q) >= 25: out["by_kind"].setdefault(kind, {})[e] = brief(compare(z, q, g, year, same, rng, says))
        if not O: continue
        # each medium on its own scale: plots of novels are written unlike premises of shows, and that shift is not tone
        y = np.array([O["works"][w]["tone"][e] for w in names]); med_ = np.array(med); y2 = y.copy()
        for x in set(med): q = med_ == x; y2[q] = (y[q] - y[q].mean()) / max(1e-9, y[q].std())
        zz = np.concatenate([(z - z.mean()) / z.std(), y2]); gg = g + [{x} for x in med]; yy = year + [0] * len(names); ss = says + ["cannot say"] * len(names)
        st = [O["works"][w]["stretches"] for w in names if "stretches" in O["works"][w]]; same_out = tuple(np.array([s[i][e] for s in st]) for i in (0, 1))
        out["show_to_other"][e] = compare(zz, cross, gg, yy, same, rng, ss, same_out)
        for x in sorted({p[2] for p in cross}):
            q = [p for p in cross if p[2] == x]
            if len(q) >= 25: out["by_medium"].setdefault(x, {})[e] = brief(compare(zz, q, gg, yy, same, rng, ss, same_out))
        out["together"][e] = brief(compare(zz, pairs + cross, gg, yy, same, rng, ss))
        a, b = (np.array([O["works"][p[i]]["tone"][e] for p in O["twins"]]) for i in (0, 1))
        if len(a) >= 15:
            bt = [corr(a[i], b[i]) for i in (rng.integers(0, len(a), len(a)) for _ in range(1000))]; r = corr(a, b)
            out["cost_of_medium"][e] = dict(twins=len(a), alike=r, alike_low=float(np.quantile(bt, .05)), alike_high=float(np.quantile(bt, .95)), same_work=corr(*same_out), works=len(st), kept=r / corr(*same_out))
    for part in ("show_to_show", "show_to_other"):
        for v in out.get(part, {}).values(): v["pairs_needed"] = int(np.ceil((1.645 / (.3 * v["same_show"])) ** 2))        # for the share kept to be known within 0.3 either way
    out["enough"] = all(v["pairs"] >= v["pairs_needed"] for v in out["show_to_show"].values()); tidy = lambda x: {k: tidy(v) for k, v in x.items()} if isinstance(x, dict) else round(x, 3) if isinstance(x, float) else x
    out = tidy(out); json.dump(out, open(os.path.join(views.OUT, "lineage.json"), "w"), indent=1)
    for part in ("show_to_show", "by_kind", "show_to_other", "by_medium", "together", "cost_of_medium"): [print(part, e, r) for e, r in out.get(part, {}).items()]


def brief(v): return {x: v[x] for x in ("pairs", "families", "alike", "alike_low", "alike_high", "same_show", "share_of_tone_kept", "kept_low", "kept_high", "clear_pairs", "clear_flips", "shift", "shift_low", "shift_high")}


if __name__ == "__main__": main()
