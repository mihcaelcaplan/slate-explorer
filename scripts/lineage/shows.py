"""Shows, their runs, their stated links, and what run each would be expected to have from network and years alone."""
import collections, glob, json, math, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", ".."); POOL = os.path.join(ROOT, "data", "pool"); OUT = os.path.join(ROOT, "data", "lineage"); CACHE = os.path.join(HERE, ".cache")
REMAKE, SPIN, REVIVE, FOLLOW = {"remake_of", "based_on"}, {"spin_off_of"}, {"revival_of", "reboot_of"}, {"sequel_to", "prequel_to"}
LIMITED = r"\bmini-?series|\blimited[- ](?:run )?series|\b(?:two|three|four|five|six|seven|eight|\d+)-part\b|\bone-off\b|\btelevision (?:film|movie)|\bspecial\b"
UNSCRIPTED = r"\breality|\bdocu-?(?:mentary|series)|\btalk show|\bgame show|\bparanormal television|\bnews\b.*\bprogram"
year = lambda d: int(d[:4]) if d else None


def load():
    """wikipedia_url -> show, one record per page (the pools hold a few pages twice; the first is kept)."""
    S = {}; stubs = {}
    for f in sorted(glob.glob(os.path.join(POOL, "*", "*.json"))):
        r = json.load(open(f)); k = os.path.relpath(f, POOL)[:-5]; u = r["wikipedia_url"]
        words = " ".join([str(r.get("format") or ""), str(r.get("short_description") or ""), " ".join(r.get("genres") or [])])
        x = dict(key=k, url=u, title=r["title"], network=r["network"], networks=r.get("networks") or [], start=year(r["first_release"]), end=year(r.get("last_release")), running=r.get("running"), seasons=r.get("seasons"), episodes=r.get("episodes"),
                 limited=bool(re.search(LIMITED, words, re.I)), serial=bool(re.search(r"\bserial\b", words, re.I)), unscripted=bool(re.search(UNSCRIPTED, words, re.I)), childrens=bool(r.get("childrens")), animated=bool(r.get("animated")), lineage=r.get("lineage") or [], full="seasons" in r)
        if "/_targets/" in f: stubs.setdefault(u, x)
        else: S.setdefault(u, x)
    return S, {u: x for u, x in stubs.items() if u not in S}


def eligible(x): return x["seasons"] and x["start"] and 1980 <= x["start"] <= 2021 and not (x["limited"] or x["childrens"] or x["animated"] or x["unscripted"])


class Base:
    """Expected outcome of a show from the other shows of its network that began in the same five years.
    Small groups are pulled towards the same years on all networks, as if ten such shows had been added."""
    def __init__(self, shows, value):
        self.v = value; self.g = collections.defaultdict(list); self.y = collections.defaultdict(list)
        for x in shows: self.g[x["network"], x["start"] // 5].append(value(x)); self.y[x["start"] // 5].append(value(x))
    def __call__(self, x):
        g, y = self.g[x["network"], x["start"] // 5], self.y[x["start"] // 5]; v = self.v(x); inside = v in g and x.get("counted", True)
        m = (sum(y) - v * inside) / max(1, len(y) - inside); return (sum(g) - v * inside + 10 * m) / (len(g) - inside + 10)


long_run = lambda x: float(x["seasons"] >= 3)
size = lambda x: math.log2(x["seasons"])


def links(S, stubs):
    """child, parent, kind for every stated link from one television show to another."""
    out = {}
    order = ["remake_of", "revival_of", "reboot_of", "spin_off_of", "prequel_to", "sequel_to", "based_on"]
    for u, x in S.items():
        for l in x["lineage"]:
            p = l.get("wikipedia_url")
            if not l.get("target_is_show") or not p or p == u or l["kind"] not in order: continue
            if (u, p) not in out or order.index(l["kind"]) < order.index(out[u, p]): out[u, p] = l["kind"]
    return [dict(child=c, parent=p, kind=k) for (c, p), k in out.items()]
