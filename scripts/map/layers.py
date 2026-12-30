"""More ways to colour the map, read from what the repo already holds. -> public/data/map-layers.json
Order of shows as in pool-shows.json; run after build.py. Two kinds: a class (values index `classes`, -1: not known) and a scale (numbers, null: not known).
Left out: the pace of a pilot (scripts and subtitles of the same 15 episodes do not agree on it, rank agreement -0.39) and closeness by reviews
(39 shows, no better than chance, data/reviews/alike.json)."""
import collections, glob, json, os, re, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); sys.path[:0] = [os.path.join(ROOT, "scripts", "layers")]
import source
load = lambda f: json.load(open(os.path.join(ROOT, f)))
R = source.records(); P = load("public/data/pool-shows.json")["shows"]; ids = [x["id"] for x in P]; D = [R[u] for u in ids]; at = {u: i for i, u in enumerate(ids)}; slug = {x["slug"]: i for i, x in enumerate(P) if x.get("slug")}; out = {}
WIKI = dict(tag="fact", reason="From the Wikipedia page of each show; its record in data/roster or data/pool names the version read.")
def classes(key, group, name, names, of, note, evidence=WIKI, **more): v = [names.index(x) if x in names else -1 for x in of]; out[key] = dict(group=group, name=name, kind="class", classes=names, values=v, note=note, evidence=evidence, have=sum(x >= 0 for x in v), **more)
def scale(key, group, name, values, ends, note, evidence=WIKI): v = [None if x is None else round(x, 2) for x in values]; out[key] = dict(group=group, name=name, kind="scale", values=v, ends=ends, note=note, evidence=evidence, have=sum(x is not None for x in v))
def first(text, rules, other=None): return next((n for n, r in rules if re.search(r, text)), other)

# ---- the run ----
whole = lambda v: v if isinstance(v, int) and v > 0 else None
scale("seasons", "Run", "seasons", [n if (n := whole(d.get("seasons"))) and n < 100 else None for d in D], ["one season", "many seasons"], "seasons so far")
scale("episodes", "Run", "episodes", [whole(d.get("episodes")) for d in D], ["few episodes", "many episodes"], "episodes so far"); out["episodes"]["transform"] = "log"      # how sizes.js turns the number into the size of a dot
scale("first", "Run", "first year", [x.get("year") for x in P], ["older", "newer"], "year of first release")
status = lambda d: "still running" if d.get("running") is True or d.get("status_kind") in ("running", "current", "upcoming") else "ended" if d.get("running") is False or d.get("status_kind") else None
classes("running", "Run", "still running", ["still running", "ended"], [status(d) for d in D], "as Wikipedia had it when read")
FORM = [("limited series", r"mini-?series|limited|two-part|three-part|four-part|serial\b"), ("sitcom", r"sitcom|situation comedy"), ("sketch or variety", r"sketch|variety"), ("soap opera", r"soap|telenovela"), ("anthology", r"anthology"), ("animated", r"anim|anime|cartoon"), ("procedural", r"procedural")]
classes("format", "Run", "format", [n for n, _ in FORM] + ["other series"], [first(d["format"].lower(), FORM, "other series") if d.get("format") else None for d in D], "the first of these that the page’s short description names")

# ---- where from ----
LAND = [("United Kingdom", r"british|united kingdom|england|scot|welsh|wales|northern ir"), ("United States", r"american|united states"), ("Canada", r"canad"), ("India", r"india|hindi"), ("South Korea", r"korea"), ("Spanish-speaking", r"spain|spanish|mexic|argentin|colombia|chile"), ("other Europe", r"french|france|german|ital|dan|denmark|norw|swed|dutch|netherl|belgi|irish|ireland|poland|polish|portug|turk|austria|finn|iceland")]
def land(d): c = d.get("country"); t = (str(c[0]) if c else d.get("format") or d.get("short_description") or "").lower(); return first(t, LAND, "elsewhere" if c else None)
classes("country", "Network", "country", [n for n, _ in LAND] + ["elsewhere"], [land(d) for d in D], "the first country the page names, else the nationality in its short description")
TONGUE = ["Hindi", "Spanish", "Korean", "Japanese", "French", "Italian"]
def tongue(d): l = (d.get("language") or [None])[0]; return "English" if d.get("non_english") is False and l in (None, "English") else l if l in TONGUE else "another language" if d.get("non_english") or l else None
classes("language", "Network", "language", ["English", *TONGUE, "another language"], [tongue(d) for d in D], "English unless the page says otherwise")

# ---- stated origin ----
BOOK, FILM, COMIC, GAME, STAGE = r"novel|book|short stor|memoir|biograph|autobiograph|trilogy|tales", r"\bfilm|movie", r"comic|manga|webtoon|graphic|cartoon strip", r"video game|\bgame\b|toy", r"\bplay\b|stage|musical|radio|podcast|web series|blog|column"
TRUE = r"true stor|real[- ]life|actual event|real event|life of|life story|real people|true crime"; AGAIN = {"spin_off_of": "spin-off", "same_universe_as": "spin-off", "remake_of": "remake, reboot or revival", "reboot_of": "remake, reboot or revival", "revival_of": "remake, reboot or revival", "sequel_to": "sequel or prequel", "prequel_to": "sequel or prequel"}
ORIGIN = ["book", "comic", "film", "real people or events", "spin-off", "remake, reboot or revival", "sequel or prequel", "other stated source"]
def origin(d):
    L = d.get("lineage") if isinstance(d.get("lineage"), list) else []; kinds = [x.get("kind") for x in L]
    for k in AGAIN:
        if k in kinds: return AGAIN[k]
    text = " ".join(str(x.get(f) or "") for x in L if x.get("kind") == "based_on" for f in ("target_type", "target_description", "stated")).lower(); cats = " ".join(re.sub(r"(?i)^.*adapted into.*$", "", c) for c in map(str, d.get("lineage_categories") or []) if not c.startswith("Films")).lower()
    for t in (text, cats):
        n = first(t, [("real people or events", TRUE), ("comic", COMIC), ("book", BOOK), ("film", FILM)])
        if n: return n
    return "other stated source" if "based_on" in kinds or re.search(r"\bbased on\b|spin-?off|reboot", cats) else None
classes("origin", "Origin", "stated origin", ORIGIN, [origin(d) for d in D], "what the page says it comes from; grey: the page names no source, which is not proof of an original")
M = load("public/data/map.json"); born = collections.Counter(e[1] for e in M["edges"] if e[2] == 0); classes("children", "Origin", "stated children", ["one", "two", "three or more"], [("one", "two", "three or more")[min(n, 3) - 1] if (n := born.get(i)) else None for i in range(len(P))], "shows on this map whose page says they come from it")
G = load("data/twists/graph.json"); owes = ["owes it nothing", "a loose likeness", "that show with a change", "like a remake or spin-off"]; found = {e["child"]: owes[e["confidence"]] for e in G["edges"] if isinstance(e.get("confidence"), int)}
classes("parent", "Origin", "nearest older show", owes, [found.get(u) for u in ids], "how close a model judged each show to the older show picked for it; a guess, not a source", dict(tag="judged", by="a language model", reason="data/twists/graph.json; masked openings of both shows."))

# ---- twist: the move from that older show ----
V = load("data/twists/vocabulary.json"); V = V if isinstance(V, list) else next(x for x in V.values() if isinstance(x, list)); known = {v["id"]: u for u, v in G["shows"].items()}; twist = {known[s["id"]]: s["twist"]["id"] for s in load("data/twists/shows.json")["shows"] if s.get("twist") and s["id"] in known}
FAMILY = {"leads": 0, "standing": 0, "age": 0, "whose eyes": 0, "side of the trouble": 1, "source of trouble": 1, "danger": 1, "between people": 2, "kind of tie": 2, "reach": 2, "will": 3, "fortune": 3, "knowledge": 4, "rules of the world": 4, "time": 5, "form": 6}
names = [v["name"] for v in V]; by = {v["id"]: v["name"] for v in V}
classes("twist", "Story", "twist", names, [by.get(twist.get(u)) for u in ids], "what changes from the older show picked for it; two readers chose the same of 33 moves 62% of the time", dict(tag="judged", by="a language model", reason="data/twists/shows.json; sorted blind from masked openings."),
        families=["who leads", "the trouble", "ties between people", "will and fortune", "what is known or possible", "when it is told", "the form", "on no list"], family=[FAMILY.get(v.get("axis"), 7) for v in V])

# ---- casting: kinds only, never names ----
C, N = load("data/cast/profiles.json"), load("data/cast/networks.json"); cast = {at[x["wikipedia_url"]]: x for x in N["shows"] if x["wikipedia_url"] in at} | {slug[s]: x for s, x in C["shows"].items() if s in slug}
LEAD = {"series regular before": "series regular before", "series regular many times over": "series regular many times", "film actor who has had main parts in series": "film actor, series parts before", "film actor in a first main part in a series": "film actor, first series part", "supporting player in a first main part in a series": "supporting player, first main part", "newcomer": "newcomer", "first screen role": "newcomer"}
KIND = dict(tag="judged", reason="data/cast: kinds of casting from Wikipedia filmographies, no names.")
classes("lead", "Cast", "kind of lead", [*dict.fromkeys(LEAD.values()), "not stated"], [LEAD.get(cast[i].get("first_lead"), "not stated") if i in cast and cast[i].get("first_lead") else None for i in range(len(P))], "the first-billed lead’s work before the show", KIND)
SHAPE = ["ensemble of well-known faces", "a few well-known names among lesser-known players", "one well-known name among lesser-known players", "familiar faces, no big name", "little-known ensemble", "one lead"]
classes("cast", "Cast", "shape of the cast", SHAPE, [cast[i].get("shape") if i in cast else None for i in range(len(P))], "how well known the leads were before", KIND)

# ---- small ones ----
T = {t["show"]: t["arc"]["labmt"]["mean"] for t in load("data/pilots/dialogue.json")["texts"] if t.get("pilot") and t["arc"].get("labmt")}
scale("pilot", "Feeling", "mood of the pilot", [T.get(x.get("slug")) for x in P], ["darker words", "brighter words"], "mean happiness of the words spoken in the first episode", dict(tag="calculated", method="labMT word ratings over the dialogue, scripts/pilots/dialogue.py."))
eve = {r["wikipedia_url"]: {"article": "had an article", "no page yet": "no page yet", "redirect": "no page yet"}.get(r.get("page_then")) for r in map(json.load, map(open, glob.glob(os.path.join(ROOT, "data/pool/_premiere/*.json"))))}
classes("eve", "Run", "page before the premiere", ["had an article", "no page yet"], [eve.get(u) for u in ids], "from a sample of 150, not all on this map", dict(tag="fact", reason="The last version of the Wikipedia page before the first episode, data/pool/_premiere."))

# ---- myths: closeness in words, not descent ----
Y = load("public/data/map-cards.json"); near = lambda names, of, rest: (lambda top: dict(families=[*[names[k] for k in top], rest], family=[top.index(k) if k in top else len(top) for k in range(len(names))]))([k for k, _ in collections.Counter(k for k in of if k >= 0).most_common(7)])
r = [x["name"] for x in Y["regions"]]; classes("myths", "Myth", "nearest region of myth", r, [r[k] if k >= 0 else None for k in Y["region"]], "closeness in words, not descent; the seven commonest have a colour", dict(tag="calculated", method="Engine, question and theme texts of shows and myths, public/data/map-myths.json."), **near(r, Y["region"], "other regions"))
m, of = Y["motifs"], [x[0] if x else -1 for x in Y["motif"]]; classes("motif", "Myth", "nearest motif", m, [m[k] if k >= 0 else None for k in of], "only where the words lie close; closeness in words, not descent", Y["motif_evidence"], **near(m, of, "other motifs"))

# ---- scores: critics and audience, never blended. IMDb is not here: scripts/scores/private.py adds it to a private copy ----
F = os.path.join(ROOT, "data/scores/scores.json")
if os.path.exists(F):
    S = load("data/scores/scores.json")["shows"]; crit = [S.get(u, {}).get("critics", {}) for u in ids]; aud = [S.get(u, {}).get("audience", {}).get("tvmaze") for u in ids]; ENDS = ["lower score", "higher score"]
    scale("critics", "Scores", "critics’ score", [c.get("score") for c in crit], ENDS, "Rotten Tomatoes (share of good reviews) and Metacritic (average mark), averaged; as the show’s Wikipedia page gives them", dict(tag="calculated", method="data/scores/scores.json: seasons averaged first, then the two sites."))
    out["critics"]["parts"] = {"Rotten Tomatoes": [c.get("rotten_tomatoes") for c in crit], "Metacritic": [c.get("metacritic") for c in crit]}
    scale("audience", "Scores", "audience score", aud, ENDS, "viewers’ rating on TVmaze, times ten", dict(tag="fact", reason="TVmaze (tvmaze.com), CC BY-SA; data/scores/scores.json.")); out["audience"]["parts"] = {"TVmaze": aud}

# ---- how many watched: two counts that cannot be added, and one that sets a show beside others of its time ----
F = os.path.join(ROOT, "data/scores/viewers.json")
if os.path.exists(F):
    seen = load("data/scores/viewers.json")["shows"]; net = load("data/scores/netflix.json")["shows"]; mil = [seen.get(u, {}).get("millions") for u in ids]; MADE = dict(tag="calculated", method="data/scores/viewers.json: mean over seasons with a stated average, else over episodes with a figure, from Wikipedia's tables.")
    UK = {"bbc", "itv", "channel-4", "sky"}; group = [(x["network"] in UK, x.get("year")) for x in P]
    def beside(i): v = [mil[j] for j in range(len(P)) if mil[j] is not None and group[j][0] == group[i][0] and group[i][1] and group[j][1] and abs(group[j][1] - group[i][1]) <= 4]; return round(100 * (sum(x < mil[i] for x in v) + (sum(x == mil[i] for x in v) - 1) / 2) / (len(v) - 1), 1) if len(v) >= 12 else None
    scale("viewers", "Audience size", "broadcast viewers", mil, ["fewer viewers", "more viewers"], "millions of viewers for an average episode when first broadcast, in the show’s own country; older shows had far less competition; streamers publish none", MADE); out["viewers"].update(transform="log", unit="million")
    scale("viewers_day", "Audience size", "viewers for its time", [beside(i) if m is not None else None for i, m in enumerate(mil)], ["fewer than others then", "more than others then"], "of 100 shows that began within four years of it in the same country, how many had fewer broadcast viewers", MADE)
    scale("netflix_hours", "Audience size", "hours on Netflix", [net[u]["hours"] / 1e6 if u in net else None for u in ids], ["fewer hours", "more hours"], "millions of hours watched on Netflix worldwide, January 2023 to June 2026, all seasons; not its first audience, and a floor", dict(tag="fact", reason="Netflix, What We Watched, seven reports; matched by title, data/scores/netflix.json.")); out["netflix_hours"].update(transform="log", unit="million hours")

json.dump(dict(layers=out), open(os.path.join(ROOT, "public/data/map-layers.json"), "w"), ensure_ascii=False, separators=(",", ":"))
for k, x in out.items(): print(k, x["have"], dict(zip(x["classes"], [x["values"].count(i) for i in range(len(x["classes"]))])) if x["kind"] == "class" else sorted(v for v in x["values"] if v is not None)[:: max(1, x["have"] // 6)])
print(os.path.getsize(os.path.join(ROOT, "public/data/map-layers.json")) // 1024, "KB")
