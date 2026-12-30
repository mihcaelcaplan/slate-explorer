"""Casting shape by network, for PLAN_networks.md -> data/cast/pool/<network>__<id>.json and data/cast/networks.json (kinds and counts only)

  networks.py <folder with data/pool> [--pages] [--views]     then   networks.py <folder> --test
"""
import collections, glob, json, os, random, re, sys, urllib.parse
import numpy as np
import cast as K, find as F

ROOT = sys.argv[1]
STREAM, OLDER = ["netflix", "amazon", "disney-plus", "hulu", "peacock", "paramount-plus"], ["fx", "amc", "bbc", "showtime", "starz"]
HOME = {"United States", "United Kingdom", "Ireland", "Canada", "Australia", "New Zealand", "England", "Scotland", "Wales", "Northern Ireland", "US", "USA", "UK"}
OUT = os.path.join(F.ROOT, "data", "cast", "pool")
js = lambda p: json.load(open(p))
limited = lambda d: bool(re.search(r"mini-?series|limited series|serial\b|anthology", " ".join([d.get("format") or "", d.get("short_description") or "", d.get("wikipedia_url") or ""] + (d.get("genres") or [])), re.I))


def pool(n):
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data/pool", n, "*.json"))):
        d = js(f); c = d.get("country") or []
        if not d.get("first_release") or d.get("non_english") or d.get("animated") or d.get("childrens") or d.get("elsewhere_first") or (c and not set(c) & HOME): continue
        if not c and re.search(r"\b(?:Spanish|French|German|Italian|Korean|Japanese|Indian|Turkish|Brazilian|Mexican|Argentine|Colombian|Polish|Danish|Swedish|Norwegian|Dutch|Thai|Nigerian|Chinese|Taiwanese|Arabic|Israeli|Belgian|Icelandic|Finnish|Hindi|Tamil|Telugu)\b", d.get("format") or ""): continue
        out.append(d)
    return out


def sample():
    todo = {}
    for n in STREAM + OLDER:
        P = pool(n)
        for part, lo, hi in (("2019 on", "2019-01", "2026-12"), ("outcome", "2015-10", "2023-12")):
            q = [d for d in P if lo <= (d["first_release"] + "-01")[:7] <= hi]; got = random.Random(1).sample(q, 100) if len(q) > 100 else q
            for d in got:
                k = f"{n}__{d['id']}"; url = d["wikipedia_url"]
                v = todo.setdefault(k, dict(title=d["title"], premiere=(d["first_release"] + "-01-01")[:10], url=url, genres=" ".join(d.get("genres") or []) + " " + (d.get("format") or ""), animated=False, list=n, parts=[], limited=limited(d), seasons=d.get("seasons"), running=d.get("running")))
                v["parts"].append(part)
            print(n, part, len(q), "eligible,", len(got), "drawn")
    for v in todo.values():
        v["page"] = urllib.parse.unquote(v["url"].split("/wiki/")[1]).replace("_", " ").split("#")[0]; v["comedy"] = bool(re.search("comed|comic|satire|sitcom", v["genres"], re.I)); v["base"] = re.sub(r" \((?:.*TV series|miniseries|.*series)\)$", "", v["page"])
    return todo


if __name__ == "__main__" and "--test" not in sys.argv:
    todo = sample(); print(len(todo), "shows"); brief = K.main(todo, OUT, True)
    json.dump({k: dict(b, **{x: todo[k][x] for x in ("parts", "limited", "seasons", "running", "premiere", "url")}) for k, b in brief.items()}, open(os.path.join(F.CACHE, "networks.json"), "w"))


def wilson(k, n):
    if not n: return None
    p, z = k / n, 1.96; c = (p + z * z / 2 / n) / (1 + z * z / n); h = z * np.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n); return [round(float(max(0, c - h)), 3), round(float(min(1, c + h)), 3)]


def shuffle(a, b, rng, times=20000):
    """Two-sided p for a difference in shares."""
    a, b = np.array(a, float), np.array(b, float); z = np.r_[a, b]; real = a.mean() - b.mean(); n = 0
    for _ in range(times): rng.shuffle(z); n += abs(z[:len(a)].mean() - z[len(a):].mean()) >= abs(real) - 1e-12
    return dict(share_first=round(a.mean(), 3), share_second=round(b.mean(), 3), shows=[len(a), len(b)], p=float((n + 1) / (times + 1)))


def holm(ps):
    order = np.argsort(ps); out, top = [0] * len(ps), 0
    for r, i in enumerate(order): top = max(top, min(1, ps[i] * (len(ps) - r))); out[i] = top
    return out


def test():
    rng = np.random.default_rng(0); rows = []; well = lambda path: any((x["views_before"] or {}).get("monthly_mean", 0) >= 30000 for x in js(path)["leads"])
    for k, b in js(os.path.join(F.CACHE, "networks.json")).items():
        s = b["seasons"]; more = None if b["limited"] or not s else True if s >= 2 else None if b["running"] else False
        rows.append(dict(key=k, url=b["url"], net=b["list"], house=b["list"], parts=b["parts"], date=b["premiere"], shape=b["shape"], first_lead=b["first_lead"], well=well(os.path.join(OUT, k + ".json")), limited=b["limited"], more=more))
    prof = js(os.path.join(F.ROOT, "data/cast/profiles.json"))["shows"]
    for f in sorted(glob.glob(os.path.join(F.ROOT, "data/roster/*/*.json"))):
        d = js(f); k = os.path.basename(f)[:-5]; r = f.split(os.sep)[-2]
        if k not in prof or d["non_english"] or d["animated"]: continue
        date = (d.get("premiere") or d["first_release"] + "-01")[:10]; s = d.get("seasons"); s = int(s) if s else None
        more = None if d["status_kind"] == "limited" or not s else s >= 2 or bool(re.search(r"season 2|renew", str(d.get("status")), re.I)) or (None if d["status_kind"] == "running" else False)
        rows.append(dict(key=k, url=d["wikipedia_url"], net=r, house=("hbo channel" if d["platform"] == "HBO" else "hbo max") if r == "hbo" else r, parts=["2019 on"] * (date >= "2019") + ["outcome"] * ("2015-10" <= date < "2024"), date=date, shape=prof[k]["shape"], first_lead=prof[k]["first_lead"],
                         well=well(os.path.join(F.ROOT, "data/cast", k + ".json")), limited=d["status_kind"] == "limited", more=more))
    ok = [r for r in rows if r["shape"]]; one = [r for r in ok if "2019 on" in r["parts"]]; little = lambda r: r["shape"] == "little-known ensemble"
    table = []
    for n in ["apple"] + STREAM + ["hbo", "hbo channel", "hbo max"] + OLDER:
        q = [r for r in one if n in (r["net"], r["house"])]; a, b = sum(map(little, q)), sum(r["well"] for r in q)
        table.append(dict(network=n, shows=len(q), dropped_without_shape=sum(n in (r["net"], r["house"]) and "2019 on" in r["parts"] and not r["shape"] for r in rows), little_known=a, little_known_share=round(a / max(1, len(q)), 3), little_known_95=wilson(a, len(q)), well_known_lead=b, well_known_share=round(b / max(1, len(q)), 3), well_known_95=wilson(b, len(q)),
                          shapes=dict(collections.Counter(r["shape"] for r in q).most_common())))
    of = lambda ns, f: [f(r) for r in one if r["net"] in ns]; tests = []
    for m, f in (("A little-known ensemble", little), ("B a well-known lead", lambda r: r["well"])):
        for name, x, y in (("streamers without Apple / older houses without HBO", STREAM, OLDER), ("Apple / other streamers", ["apple"], STREAM), ("HBO and HBO Max / other older houses", ["hbo"], OLDER)): tests.append(dict(measure=m, compare=name, **shuffle(of(x, f), of(y, f), rng)))
    for t, p in zip(tests, holm([t["p"] for t in tests])): t["p_holm"] = p
    # ---- part 2: second season, inside network and two-year span ----
    two = [r for r in ok if "outcome" in r["parts"] and r["more"] is not None and (little(r) or r["well"])]; cells = collections.defaultdict(list)
    for r in two: cells[r["net"], (int(r["date"][:4]) - 2015) // 2].append((little(r), r["more"]))
    use = {k: np.array(v, bool) for k, v in cells.items() if 0 < sum(a for a, _ in v) < len(v)}
    def mh(C):
        d = w = 0
        for v in C: a, b = v[v[:, 0], 1], v[~v[:, 0], 1]; g = len(a) * len(b) / len(v); d += g * (a.mean() - b.mean()); w += g
        return d / w
    real = mh(use.values()); null = []
    for _ in range(10000): null.append(mh([np.c_[v[:, 0], rng.permutation(v[:, 1])] for v in use.values()]))
    null = np.array(null); inside = np.concatenate(list(use.values())); share = lambda q: dict(shows=len(q), second_season=int(sum(r["more"] for r in q)), share=round(float(np.mean([r["more"] for r in q])), 3))
    part2 = dict(little_known=share([r for r in two if little(r)]), well_known=share([r for r in two if not little(r)]), cells_used=len(use), shows_in_them=len(inside), little_known_in_them=int(inside[:, 0].sum()), difference_inside_cells=round(float(real), 3), p=float((1 + (abs(null) >= abs(real) - 1e-12).sum()) / 10001), smallest_difference_it_could_find=round(float(2.8 * null.std()), 3), left_out=dict(limited=sum("outcome" in r["parts"] and r["limited"] for r in ok), not_yet_known=sum("outcome" in r["parts"] and not r["limited"] and r["more"] is None for r in ok)),
                 by_network={n: dict(little_known=share(a) if (a := [r for r in two if r["net"] == n and little(r)]) else None, well_known=share(b) if (b := [r for r in two if r["net"] == n and not little(r)]) else None) for n in ["apple", "hbo"] + STREAM + OLDER})
    doc = dict(evidence=dict(tag="calculated", method="scripts/reviews/PLAN_networks.md, fixed before any network but Apple and HBO was built. Kinds and counts only; no names."), networks_2019_on=table, tests=tests, second_season=part2,
               shows=[dict(network=r["house"], wikipedia_url=r["url"], first_release=r["date"][:7], shape=r["shape"], first_lead=r["first_lead"], well_known_lead=bool(r["well"]), second_season=r["more"], limited=bool(r["limited"]), parts=r["parts"]) for r in rows if r["parts"]])
    json.dump(doc, open(os.path.join(F.ROOT, "data/cast/networks.json"), "w"), indent=1, ensure_ascii=False)
    for t in table: print(f'{t["network"]:15}{t["shows"]:4} dropped {t["dropped_without_shape"]:3}  little {t["little_known"]:3} {t["little_known_share"]:.2f} {t["little_known_95"]}  well {t["well_known_share"]:.2f} {t["well_known_95"]}')
    for t in tests: print(t)
    print(json.dumps(part2, indent=1))


if __name__ == "__main__" and "--test" in sys.argv: test()
