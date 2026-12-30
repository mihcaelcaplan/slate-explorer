"""Every show we may use, in one shape: the two rosters, plus the wider pool from the two pool lanes when it is there.

The pool lives on other branches. `python scripts/twists/pool.py` fetches them and unpacks data/pool into .cache (nothing
is committed twice); without it, or before they land, everything runs on the rosters alone and says so.
"""
import glob, io, json, os, re, subprocess, sys, tarfile, unicodedata
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts", "axes"))
import roster
from roster import mask, vectors, MODEL_DIR

CACHE = os.path.join(HERE, ".cache"); OUT = os.path.join(ROOT, "data", "twists")
BRANCHES = ("lane/pool-a", "lane/pool-b")
FIELD = os.environ.get("TWIST_FIELD", "opening")      # "premise": the first words of the premise wherever there is one; tried, see README
WORDS = 35                       # the cut scripts/axes uses: what could have been written in the first week
OWNER = {"apple": "apple", "hbo": "hbo"}


def fetch():         # this MOVES the snapshot: every file in data/twists then has to be rebuilt
    got = {}
    for b in BRANCHES:
        ref = f"refs/remotes/origin/{b}"
        subprocess.run(["git", "fetch", "-q", "origin", f"+refs/heads/{b}:{ref}"], cwd=ROOT, capture_output=True)
        sha = subprocess.run(["git", "rev-parse", "-q", "--verify", ref], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if not sha: got[b] = None; continue
        got[b] = sha if unpack(sha, os.path.join(CACHE, b.split("/")[1])) else None
    os.makedirs(CACHE, exist_ok=True); json.dump(got, open(os.path.join(CACHE, "branches.json"), "w")); json.dump(got, open(os.path.join(OUT, "snapshot.json"), "w"))
    return got


def unpack(sha, where):
    tar = subprocess.run(["git", "archive", sha, "data/pool"], cwd=ROOT, capture_output=True)
    if tar.returncode: return False
    subprocess.run(["rm", "-rf", where]); os.makedirs(where); tarfile.open(fileobj=io.BytesIO(tar.stdout)).extractall(where, filter="data"); return True


def frozen():
    """The pool at exactly the commits in data/twists/snapshot.json, whatever data/pool in this checkout has grown to."""
    other = os.environ.get("TWIST_SNAPSHOT")          # a side run on other commits: its own cache, and nothing published moves
    snap = json.load(open(other or os.path.join(OUT, "snapshot.json"))); where = os.path.join(CACHE, "side") if other else CACHE; os.makedirs(where, exist_ok=True); have = os.path.join(where, "branches.json")
    if not os.path.exists(have) or json.load(open(have)) != snap:
        for b, sha in snap.items():
            subprocess.run(["git", "fetch", "-q", "origin", f"+refs/heads/{b}:refs/remotes/origin/{b}"], cwd=ROOT, capture_output=True)
            if not unpack(sha, os.path.join(where, b.split("/")[1])): sys.exit(f"cannot read {b} at {sha}")
        json.dump(snap, open(have, "w"))
    return [os.path.join(where, b.split("/")[1], "data/pool") for b in snap]


def plain(t):
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"\((?:[^)]*(?:series|tv|miniseries|show|serial|program)[^)]*)\)", "", t)
    return re.sub(r"[^a-z0-9]+", " ", t.replace("&", " and ")).strip()


def month(d):
    """First release as a sortable number of months. A bare year sorts as its January for a child and its December for a
    parent (see `earlier`), so an unknown month can never let a later show be a parent."""
    m = re.match(r"(\d{4})(?:-(\d{2}))?", str(d or ""))
    return (int(m[1]), int(m[2]) if m[2] else None) if m else None


def earlier(p, c):
    """Strictly earlier, for certain."""
    return p[0] < c[0] or (p[0] == c[0] and p[1] is not None and c[1] is not None and p[1] < c[1])


def records(roots=None):
    files = [(o, f, "roster") for o in ("apple", "hbo") for f in sorted(glob.glob(os.path.join(ROOT, "data/roster", o, "*.json")))]
    roots = roots or frozen()
    files += [(os.path.basename(os.path.dirname(f)), f, "pool") for r in roots for f in sorted(glob.glob(os.path.join(r, "*", "*.json")))]
    out, seen, pages = [], {}, {}
    for owner, f, src in files:
        if os.path.basename(f).startswith("_"): continue
        d = json.load(open(f))
        if not isinstance(d, dict) or not d.get("id") or not d.get("title"): continue
        when = month(d.get("premiere") or d.get("first_release"))
        page = (d.get("wikipedia_url") or "").split("#")[0]
        key = (plain(d["title"]), when and when[0])
        twin = seen.get(key) or (pages.get(page) if page else None)
        if twin:                           # one show, two lists: keep the first, add what only the second knows
            twin["lineage"] = twin["lineage"] or d.get("lineage") or []; twin["also"].append(owner); twin["alias"].append(f"{owner}/{d['id']}")
            twin["opening_raw"] = twin["opening_raw"] or (d.get("opening_text") or "")
            continue
        g = d.get("genres") or d.get("genre") or []; g = [g] if isinstance(g, str) else list(g)
        if src == "pool": g += [x for x in (d.get("format"), d.get("short_description"), "children's" if d.get("childrens") else None) if x]
        r = dict(id=d["id"] if src == "roster" else f"{owner}/{d['id']}", sid=d["id"], title=d["title"], owner=owner, source=src, also=[], alias=[f"{owner}/{d['id']}"],
                 when=when, year=when and when[0], genres=g, list_genre=d.get("list_genre") or d.get("list_section"), world=d.get("world"), related=d.get("related"),
                 lineage=d.get("lineage") or [], premise=(d.get("premise_text") or "").strip(), opening_raw=(d.get("opening_text") or "").strip(),
                 platform=d.get("platform") or d.get("network"), url=d.get("wikipedia_url"), animated=bool(d.get("animated")), non_english=bool(d.get("non_english")),
                 status=d.get("status_kind"), last=month(d.get("last_release")), running=bool(d.get("running")), episodes=d.get("episodes") if isinstance(d.get("episodes"), int) else None, childrens=bool(d.get("childrens")), leaks=d.get("opening_leaks") or [],
                 limited=d.get("status_kind") == "limited" or bool(re.search(r"mini-?series|limited series|television film|serial\b|(?:two|three|four|five|six)-part|one-off", f"{d.get('format')} {d.get('short_description')} {' '.join(g)}", re.I)), seasons=d.get("seasons") if isinstance(d.get("seasons"), int) else None)
        out.append(r); seen[key] = r
        if page: pages[page] = r
    return out


GENRES = {       # broad kinds, from Wikipedia's genre labels; a show can have several
    "comedy": r"comed|sitcom|satir|dramed|parody|mockument", "crime": r"crime|detective|police|legal|law|procedural|heist|gangster|noir|murder|whodunit",
    "mystery": r"myster", "thriller": r"thriller|suspense|spy|espionage|action|conspiracy", "science fiction": r"sci-?fi|science[- ]fiction|dystop|apocalyp|cyberpunk|space|time travel|alternate hist",
    "fantasy": r"fantas|supernatural|superhero|fairy|myth|paranormal|sword", "horror": r"horror|slasher|zombie|vampire|gothic", "romance": r"roman|soap|telenovela",
    "period": r"histor|period|western|war|biograph|biopic|docudrama|costume|true crime", "medical": r"medical|hospital", "teen": r"teen|coming[- ]of|young adult|high school",
    "family": r"family (?:drama|comedy|show|film)|children|kids|preschool", "musical": r"music", "political": r"politic", "drama": r"drama"}
GRE = {k: re.compile(v, re.I) for k, v in GENRES.items()}


CAST = re.compile(r"^(?:\W*(?:it|the (?:series|show|programme|cast|drama|comedy|sitcom)|someone|something|also)\W+)?(?:also )?(?:stars?|starring|co-stars?|featur\w+ (?:an? )?(?:\w+ )?(?:ensemble|cast)|cast)\b", re.I)


def telling(t):
    """Sentences that say something: a list of masked names, or "It stars someone and someone", is no story. The start of a
    sentence that goes on to a story ("It stars X as a widow who ...") stays."""
    out = []
    for x in roster.SENTENCE.split(t):
        w = x.split(); empty = sum(q.strip(".,;()'\"").lower() in ("someone", "somewhere", "something", "group", "and", "as", "a", "the", "of", "in", "with") for q in w)
        if not w or empty / len(w) > .6 or (CAST.search(x) and not re.search(r"\b(who|whose|when|after|story|must|tries|trying)\b", x)): continue
        out.append(x)
    return " ".join(out)


BRACKETS = re.compile(r"\s*\((?:someone|something|somewhere|a group|[\s,&]|and|as)+\)")        # the cast in brackets, already masked


def kinds(r):
    k = [k for k, e in GRE.items() if any(e.search(str(g)) for g in r["genres"] + [r["list_genre"] or ""])] or ["other"]
    if len(k) > 1 and "drama" in k: k.remove("drama")
    return k


def load():
    """Shows with a date and enough masked opening words. `text` is masked and cut; `named` is the same words unmasked."""
    R = [r for r in records() if r["when"] and (r["opening_raw"] or r["premise"])]
    # The pool's openings come line by line, one part per line, not always with a full stop; each part is its own sentence.
    raw = [re.sub(r"(?<![.!?\"”'’)])\s*\n+", ". ", r["opening_raw"] or r["premise"]).replace("\n", " ") for r in R]
    # Where the opening says next to nothing, the start of the premise does, under the same cut (no seasons, nothing later).
    more = [r["premise"].replace("\n", " ") if r["opening_raw"] else "" for r in R]
    M = roster.masked(raw, [r["id"] for r in R], titles=[r["title"] for r in R])
    N = roster.masked(more, [r["id"] for r in R], titles=[r["title"] for r in R]); keep = []
    for r, w, m, n in zip(R, raw, M, N):
        m = telling(m)
        r["text_from"] = "opening_text" if r["opening_raw"] else "premise_text, first words"
        if FIELD == "premise" and n: m = telling(n); r["text_from"] = "premise_text, first words"
        elif len(roster.opening(m, WORDS).split()) < 20 and n and len(telling(n).split()) > len(m.split()): m = telling(n); r["text_from"] = "premise_text, first words"
        m = BRACKETS.sub("", m)
        r["text"] = roster.opening(m, WORDS); r["named"] = " ".join(w.split()[:WORDS])
        r["kinds"] = kinds(r)
        if len(r["text"].split()) >= roster.SHORT: keep.append(r)
    ids = [r["id"] for r in keep]; assert len(set(ids)) == len(ids), "an id appears twice"
    return keep


def embed(name, texts): return vectors.embed(name, texts, MODEL_DIR, 4)


def before(R):
    """before[c, p]: p came out strictly before c."""
    key = np.array([r["when"][0] * 12 + (r["when"][1] or 1) for r in R]); late = np.array([r["when"][0] * 12 + (r["when"][1] or 12) for r in R])
    B = late[None, :] < key[:, None]
    return B


def tidy(x, n=3):
    if isinstance(x, dict): return {str(k): tidy(v, n) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)): return [tidy(v, n) for v in x]
    if isinstance(x, (bool, np.bool_)): return bool(x)
    if isinstance(x, (float, np.floating)): return round(float(x), n)
    return int(x) if isinstance(x, np.integer) else str(x) if isinstance(x, np.str_) else x


def save(name, d):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w") as f: json.dump(tidy(d), f, indent=1, ensure_ascii=False); f.write("\n")


if __name__ == "__main__":
    import collections; print(fetch() if "--move" in sys.argv else "frozen; --move takes the branches as they are now")
    R = records(); K = load()
    print(len(R), "shows,", len(K), "usable;", sum(bool(r["lineage"]) for r in R), "with stated lineage")
    print(collections.Counter(r["owner"] for r in K)); print(collections.Counter(k for r in K for k in r["kinds"]))
    print(collections.Counter(len(r["text"].split()) for r in K).most_common(4), sorted(r["year"] for r in K)[::max(1, len(K) // 8)])
