"""Pool A's parser (parse_a.py, a snapshot of scripts/pool/a/parse.py) with the rules British pages need on top.

Both halves of the pool must be cut by the same rules, so nothing is replaced, only widened. British pages say "series" for a
season, "programme" for a show, "transmitted" for aired, "dramatisation" and "serial"."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..", "corpus")]
from parse_a import *
import parse_a as A

ORD = r"(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|last|final|next|new|new|another|each|every|both|further|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|1st|2nd|3rd|\d+(?:st|nd|rd|th)?)"
UK_RUN = rf"{ORD} (?:\w+ )?series(?! of\b)|{ORD} (?:one-hour|half-hour|[\w-]+-part|\d+-minute) \w+|series (?:one|two|three|four|five|six|seven|eight|\d+)\b|transmi\w+|BAFTAs?|repeated|commission\w*|Comic Relief|Children in Need|Christmas specials?|specials?|screened|shown on|televised|recorded (?:in|at|before)|Radio Times|British Comedy Award\w*|National Television Award\w*|iPlayer|available|recommission\w*|axed|shelved|(?:19[5-9]|20[0-3])\d[–-](?:\d\d|(?:19|20)\d\d)"
A.NOT_ABOUT = NOT_ABOUT = A.NOT_ABOUT[:-3] + "|" + UK_RUN + r")\b"
A.STOP = re.compile(A.STOP.pattern.replace(r"\b(?:aired|airs", r"\b(?:transmitted|commissioned|first-run|shot|filmed|recorded|repeated|aired|airs").replace(r"|\bnow in its", rf"|\b(?:over|across|with|for|in) {ORD} series\b|\bnow in its"), re.I)
A.STOP = re.compile(A.STOP.pattern[:-1] + rf"|\b(?:between|from|for|on|in) (?:\d{{1,2}} (?:{MON})|(?:the )?(?:first|last|second|third) (?:two|three|four|\w+)? ?series\b|series \d)|\(series \d)", re.I)
A.MEDIA = A.MEDIA.replace(r"\b(graphic novels?", r"\b(graphic novels?|manhwa|webtoons?|light novels?|autobiograph(?:y|ies)|diar(?:y|ies)|radio (?:sitcom|comedy|play|programme)|stage show|one-(?:wo)?man show|serial|programme|novel series|trilogy|video game series|film series|YouTube")
_new = {
    "spin_off_of": (r"(?:series|show|sitcom|miniseries)", r"(?:series|show|sitcom|miniseries|drama|programme|serial)"),
    "sequel_to": (r"\bfollow-?up to\b", r"\bfollow-?up to\b|\bsequel serial to\b|\bcontinuation from\b"),
}
def _link(kind, pat):
    if kind in _new: pat = pat.replace(*_new[kind])
    if kind == "remake_of": pat = r"\bre-?makes? of\b|\b(?!TV\b|Television\b)[A-Z][\w.]+(?:-language)? (?:version|remake) of\b"         # "British adaptation of" a novel is based_on, below
    if kind == "based_on": pat += r"|\bdramati[sz]ation of\b|\bdramati[sz]ed from\b|\bseriali[sz]ation of\b|\bderived from\b|\bdramati[sz]es\b"
    return kind, pat
A.LINKS = [_link(*x) for x in A.LINKS]
A.GENERIC = re.compile(A.GENERIC.pattern + r"|^(?:bbc (?:one|two|three|four|radio \w+)|bbc1|bbc2|itv\d?|itv1|sky \w+|e4|netflix|amazon.*|hulu|disney\+?|peacock.*|paramount\+|webtoons?|webtoon \(platform\)|naver webtoon|kakaopage|naver|kodansha|shueisha|manhwa|light novel|serial \(.*\)|british comedy|thriller.*|detective fiction|fairy tale|roman à clef|penguin books|the walt disney company|marvel studios|marvel television|lucasfilm|dc studios|dreamworks animation|television adaptation|adaptation.*|dramatization|docudrama|novel series|video game series|new york times.*|the new york times.*|the guardian|wattpad|ubisoft|blumhouse.*|.* \(company\)|.* \(publisher\)|idw publishing|boom! studios|skybound.*|legendary.*|autobiographical novel|short stories|trilogy|tetralogy|dialogue|historical fiction|crime fiction|crime novel|play|stage play|playwright|author|novelist|sketch comedy|web television|streaming television|streaming media|spin-off.*|reality television|historical novel|young adult.*|epic poetry|non-fiction novel|police procedural|science fiction.*|victorian.*|edwardian.*|world war (?:i|ii))$", re.I)

SHOW = r"(?:series|show|programme|program|sitcom|drama|miniseries|serial|comedy|thriller)"


def body_inspired(text, name, me, log):
    """'The series was inspired by X' below the lead, only when the show itself is the subject and that sentence carries a footnote."""
    out = []
    parts = re.split(r"^(==+)\s*(.*?)\s*=+\s*$", no_comments(text), flags=re.M)
    for h, b in zip(parts[2::3], parts[3::3]):
        if "nspired by" not in b: continue
        for raw in re.split(r"\n\s*\n", b):
            if "nspired by" not in raw or not re.search(r"<ref|\{\{\s*(?:r|sfn)\s*\|", raw, re.I): continue
            for p in paragraphs(raw):
                for s in sentences(p):
                    if not s.refs or not re.match(rf"\W*(?:(?:The|This) (?:\w+ )?{SHOW}|It|{re.escape(name)}) (?:is|was|has been|were) (?:[\w-]+ ){{0,3}}inspired (?:[\w-]+ )?by\b", s.text): continue
                    blank = Rich("X.", [], [], [])
                    got = from_lead([blank, s], me, log)
                    out += [dict(x, where="section: " + text_of(h)) for x in got if x["kind"] == "inspired_by"]
    return out


# ---- opening: pool A's, except inside a premise section -----------------------------------------------------------------
# There "later", "run" or "final" is usually plot, not news about the run, and skipping the first sentence leaves a
# fragment that starts in the middle. So a narrower list applies there, and the text never starts on a pronoun.
A.NOT_ABOUT = NOT_ABOUT = NOT_ABOUT[:-3] + r"|returned|guest[- ]star\w*|guest stars|cameos?|opening titles|title sequence|opening credits|co-?stars)\b"
RUN_ONLY = rf"\b(premiered|renewed|cancel\w*|critic\w*|acclaim\w*|awards?|nominat\w*|Emmys?|rating|ratings|viewers?|viewership|audiences?|directed by|theme (?:song|tune|music)|debuted|syndicat\w*|spawned|spin-?offs?|reboot|remake|DVD|aired|airs|broadcast(?:s|ed)?|pilot episode|seasons?|episodes?|finale|sequel|showrunner|filmed|filming|(?:first|second|third|fourth|fifth|sixth|last|final|next|later|each|every|\d+(?:st|nd|rd|th)) series|series (?:one|two|three|four|five|six|\d+)|BBC|ITV|Channel 4|Netflix|Amazon Prime|the actor|the actress|cast members?)\b"
DANGLING = r"^\W*(?:They|He|She|This|These|Those|However|But|Then|After (?:this|that)|Later|Meanwhile|Unbeknownst|Also|Her|His|Their|Eventually|Soon|Now|Another|Other|Additionally|Furthermore|As a result|The two|Both)\b"


def opening(paras, sec, name):
    parts, _ = A.opening(paras, (None, []), name)
    if not any(i or p["source"] != "lead" or not first_is_identity(paras, p) for i, p in enumerate(parts)) and sec[1]:
        got, words = [], sum(len(p["text"].split()) for p in parts)
        for s in [s for p in sec[1][:2] for s in sentences(p)][:6]:
            t = s.text
            if len(got) >= 3 or words >= 90: break
            if len(t.split()) < 5 or re.search(RUN_ONLY, t, re.I) or not re.search(r"[.!?][\"”')\]]*$", t):
                if got: break
                continue
            if not got and re.search(DANGLING, t): continue
            got.append(dict(text=t, source=f"section: {sec[0]}", cut=False)); words += len(t.split())
        parts += got
    return parts, "\n".join(p["text"] for p in parts) or None


def first_is_identity(paras, p):
    f = identity(paras); return f is not None and f.text.startswith(p["text"][:40])


def form(paras):
    t = A.form(paras)
    return (re.sub(r"(?:,? (?:first|originally|initially|also|and|was|which|a|an|co))+$", "", t) or None) if t else None


LEAK = rf"\b(?:short-lived|long-running|longest-running|hit (?:series|show|sitcom|drama|comedy)|award-winning|critically|cult|popular|ratings|seasons?|{ORD} series|series \d+|(?:six|five|four|three|two|seven|eight|nine|ten|\d+)[- ](?:season|series|year run)|premier\w+|renewed|cancell?ed|revived|revival|returned|ended|spawned|(?:19|20)\d\d ?[–-] ?(?:19|20)?\d\d)\b"
def leaks(t): return sorted({m[0].lower() for m in re.finditer(LEAK, t or "", re.I)})
