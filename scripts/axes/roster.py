"""Rosters in, comparable text and labels out. Used by both the training and the judge, so pitches get the same treatment."""
import collections, glob, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts", "clusters"))
import mask, vectors

MODEL_DIR = os.path.join(ROOT, "scripts", "embed", ".models")
# A sentence about how the show was made or sold says nothing about the show, and may give the studio away.
OPENERS = re.compile(r"^(?:set (?:in|during) [^,]{0,60}, )?(?:the|this|each|it)?\s*(?:first |second |third )?(?:\w+[- ]){0,3}?(?:series|show|season|story|narrative|plot|drama|comedy)\s+(?:mainly |primarily |largely |also |loosely )?(?:is about|follows?|centers? (?:on|around)|centres? (?:on|around)|focus(?:s?es)? on|revolves around|tells (?:the story )?of|explores|takes place|chronicles|depicts|concerns|details|deals with|is set)\s*", re.I)
FACTS = re.compile(r"\b(created|written|directed|produced|developed|adapted|executive|showrunner|starring|premiere\w*|premiering|debut\w*|released|aired|airs|airing|broadcast\w*|stream(?:s|ed|ing)|network|cable|subscription|original (?:series|programming)|finale|renewed|cancel\w+|greenlit|critic\w*|acclaim\w*|award\w*|nominat\w+|Emmys?|Rotten|miniseries|limited series|docuseries|spin-?off|sequel|prequel|reboot|remake|episodes?|based on|adaptation|inspired by|television (?:series|show|program\w*)|TV (?:series|show))\b", re.I)
GENRE_WORDS = re.compile(r"\b(sci-?fi|science[- ]fiction|fantasy|thriller|comed(?:y|ies|ic)|comedy-drama|dramed(?:y|ies)|drama\w*|crime|horror|myster(?:y|ies)|western|sitcom|satir\w+|romance|romantic|historical|period|spy|espionage|noir|musical|anthology|supernatural|superhero|dystopia\w*|post-apocalyptic|alternate history|biograph\w+|detective|animated|adventure|action|medical|legal|political|psychological)\b", re.I)
BRANDS = re.compile(r"\b(?:Apple(?: TV)?\+?|HBO(?: Max)?|Max|Cinemax|Warner(?: Bros\.?)?|Netflix|BBC(?: One| Two)?|Sky(?: Atlantic)?|Hulu|Amazon|Disney\+?)\b")
YEARS = re.compile(r"\b(?:1[5-9]|20)\d\d(?:s|[–-]\d{2,4})?\b|\b(?:early|mid|late)[- ](?:\d\ds|\d{4}s)\b|\b\d{1,2}(?:th|st|nd|rd)[- ]century\b", re.I)
SENTENCE = re.compile(r"(?<!\b[A-Z]\.)(?<!\bDr\.)(?<!\bMr\.)(?<!\bMrs\.)(?<!\bMs\.)(?<!\bSt\.)(?<!\bJr\.)(?<!\bvs\.)(?<=[.!?])[\"”')]*\s+(?=[\"“(]?[A-Z0-9])")
SHORT = 12          # with fewer words than this left, there is no story to compare


def story(text, title=None):
    """The sentences about the story: production sentences out, "The series follows" and its cousins cut off."""
    keep = []
    if title:            # "Silo follows" is the same opener as "The series follows"
        text = re.sub(r"(^|(?<=[.!?] ))" + re.escape(title) + r"(?= (?:is|was|follows|cent|focus|tells|explores|takes|chronicles|depicts|concerns|revolves|details|deals)\b)", "The series", text)
    for s in SENTENCE.split(text.strip()):
        if FACTS.search(s): continue
        t = OPENERS.sub("", s, 1)
        keep.append(t[:1].upper() + t[1:] if t else "")
    return " ".join(x for x in keep if x)


AFTERWARDS = re.compile(r"\b(seasons?|series (?:two|three|four|[2-9])|later|subsequent\w*|eventually|over the years|continu\w+|return\w*|meanwhile)\b", re.I)


def opening(text, words=35):
    """Only what could have been written in the first week: no sentence about seasons or what came later, and the same
    short length for all. Pages of long-running shows keep growing, so the full text partly knows how things turned out."""
    keep = [x for x in SENTENCE.split(text) if not AFTERWARDS.search(x)] or [AFTERWARDS.sub("", text)]
    return " ".join(" ".join(keep).split()[:words])


def cached_ner(texts):
    path = os.path.join(HERE, ".cache", "ner.json")
    store = json.load(open(path)) if os.path.exists(path) else {}
    key = lambda t: hashlib.sha1((mask.NER["revision"] + t).encode()).hexdigest()
    todo = [t for t in dict.fromkeys(texts) if key(t) not in store]
    if todo:
        for t, h in zip(todo, mask.ner(todo, MODEL_DIR)): store[key(t)] = h
        os.makedirs(os.path.dirname(path), exist_ok=True); json.dump(store, open(path, "w"))
    return [{int(k): v for k, v in store[key(t)].items()} for t in texts]


def masked(texts, ids, low=None, titles=None):
    """Story sentences only; brands, years and names out. The judge passes the word list of the training texts as `low`."""
    t = [YEARS.sub("some time", BRANDS.sub("Something", story(x, t))) for x, t in zip(texts, titles or [None] * len(texts))]
    return mask.mask_names(t, ids, cached_ner(t), low)


def place(x):
    """Where on the page the premise came from: the two roster lanes write it differently."""
    x = (x.get("section") or x.get("kind") or "") if isinstance(x, dict) else str(x or "")
    return "lead" if "lead" in x.lower() else "plot" if re.search("plot|synopsis|summary", x, re.I) else "premise"


def read(folder=None):
    """One dict per show: id, title, studio, text, year, status, seasons, genres, world."""
    folder = folder or os.path.join(ROOT, "data", "roster")
    out = []
    for studio in ("apple", "hbo"):
        for f in sorted(glob.glob(os.path.join(folder, studio, "*.json"))):
            d = json.load(open(f)); g = d.get("genres") or d.get("genre") or []
            out.append(dict(id=d["id"], title=d.get("title", d["id"]), studio=studio, raw=(d.get("premise_text") or "").strip(),
                            year=int(d["first_release"][:4]) if d.get("first_release") else None, status=d.get("status_kind") or d.get("status"),
                            seasons=d.get("seasons") if isinstance(d.get("seasons"), int) else len(d["seasons"]) if d.get("seasons") else None,
                            genres=[g] if isinstance(g, str) else g, world=d.get("world") or d["id"], animated=bool(d.get("animated")), non_english=bool(d.get("non_english")),
                            url=next((x["url"] for x in (d.get("pages") or [d.get("page")]) if x and x.get("url")), d.get("wikipedia_url")), record=d, **{"from": place(d.get("premise_from"))}))
    return out
