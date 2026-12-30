"""Reads one Wikipedia page about a TV show into plain facts. Copies words, never writes any. See README.md for the rules."""
import os, re, sys, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.append(os.path.join(ROOT, "scripts", "corpus"))
import fetch as corpus            # the text cleaner every other dataset here uses, so all are cleaned alike

MONTHS = {m: i + 1 for i, m in enumerate("January February March April May June July August September October November December".split())}
MON = "|".join(MONTHS)
# Marks that survive cleaning, so that links, italics and footnotes can be found again in the plain text.
L0, L1, L2, IT, REF = "\ue000", "\ue001", "\ue002", "\ue003", "\ue004"


def no_comments(t): return re.sub(r"</?(?:onlyinclude|noinclude|includeonly|section[^>]*)/?>", "", re.sub(r"<!--.*?-->", "", t, flags=re.S), flags=re.I)


def strip_refs(t, mark=""):
    t = re.sub(r"<ref\b[^>]*?/>|<ref\b[^>]*>.*?</ref\s*>", mark, t, flags=re.S | re.I)
    return re.sub(r"\{\{\s*(?:r|sfn|sfnp|efn|refn|cn|citation needed|better source needed|rp|when|by whom|who|clarify)\s*(?:\|(?:[^{}]|\{\{[^{}]*\}\})*)?\}\}", lambda m: mark if re.match(r"\{\{\s*(r|sfnp?|refn)\s*\|", m[0], re.I) else "", t, flags=re.I)


class Rich:
    """Plain text that remembers its links (start, end, page title), italics (start, end) and footnote places."""
    def __init__(self, text, links, ital, refs): self.text, self.links, self.ital, self.refs = text, links, ital, refs

    def cut(self, a, b):
        while a < b and self.text[a].isspace(): a += 1
        while b > a and self.text[b - 1].isspace(): b -= 1
        inside = lambda s, e: s >= a and e <= b
        return Rich(self.text[a:b], [(s - a, e - a, t) for s, e, t in self.links if inside(s, e)],
                    [(s - a, e - a) for s, e in self.ital if inside(s, e)], [r - a for r in self.refs if a <= r <= b + 2])


def rich(wt):
    wt = strip_refs(no_comments(wt), REF)
    wt = re.sub(r"\[\[\s*(?:file|image|category)\s*:(?:[^\[\]]|\[\[[^\]]*\]\])*\]\]", "", wt, flags=re.I)
    targets = []
    def link(m):
        t = m[1].strip().lstrip(":").replace("_", " "); label = m[2] if m[2] is not None else m[1]
        targets.append(t); return f"{L0}{len(targets) - 1}{L1}{label}{L2}"
    wt = re.sub(r"\[\[([^\[\]|]+)(?:\|([^\[\]]*))?\]\]", link, wt)
    def inter(m):                                         # {{ill|Title|lang}}: a page that does not exist in English
        return m[1]
    wt = re.sub(r"\{\{\s*(?:ill|interlanguage link|illm)\s*\|\s*([^|{}]+)[^{}]*\}\}", inter, wt, flags=re.I)
    wt = wt.replace("'''''", IT).replace("'''", "")
    wt = re.sub(r"''", IT, wt)
    t = re.sub(r"\{\{|\}\}|\[\[|\]\]|\[https?:[^\s\]]*\s?|</?ref[^>]*>", "", corpus.plain(wt))        # brackets the page itself left open
    t = re.sub(r"\(\s*[;,]?\s*\)", "", t); t = re.sub(r"\(\s*[;,]\s*", "(", t); t = re.sub(r"\s+", " ", t); t = re.sub(rf"\s+(?=[{REF}{IT}{L2}]*[,.;:])", "", t)
    out, links, ital, refs, i, open_l, open_i = [], [], [], [], 0, None, None; n = 0
    while i < len(t):
        ch = t[i]
        if ch == L0:
            j = t.find(L1, i)
            if j < 0: i += 1; continue
            open_l = (n, targets[int(t[i + 1:j])]); i = j + 1; continue
        if ch == L2:
            if open_l: links.append((open_l[0], n, open_l[1])); open_l = None
        elif ch == IT:
            if open_i is None: open_i = n
            else:
                if n > open_i: ital.append((open_i, n))
                open_i = None
        elif ch == REF: refs.append(n)
        else: out.append(ch); n += 1
        i += 1
    return Rich("".join(out), links, ital, refs)


def text_of(wt): return rich(wt).text.strip()


ABBR = r"(?:\b[A-Z]|\b(?:Dr|Mr|Mrs|Ms|St|Jr|Sr|vs|No|Inc|Lt|Sgt|Capt|Gen|Prof|Bros|Col|Det|Rev|Ltd|Co|Vol|Mt|Ft|Pfc|PFC|Pvt|Cpl|Maj|Adm|Sen|Gov|Cmdr|Cdr|Insp|Supt|Hon|Messrs|feat|approx))$"


def sentences(r):
    """Whole sentences of a Rich text, closing quotes included, not split at initials or titles."""
    out, start, t = [], 0, r.text
    for m in re.finditer(r"[.!?][\"”')\]]*\s+(?=[\"“('‘]?[A-Z0-9])", t):
        if m[0][0] == "." and re.search(ABBR, t[start:m.start()]): continue
        if any(a < m.start() + 1 < b for a, b in r.ital): continue          # "Mr. Show", "Oh, Baby! What a..." inside a title
        out.append(r.cut(start, m.end())); start = m.end()
    if t[start:].strip(): out.append(r.cut(start, len(t)))
    return out


def args(t):
    """Positional and named arguments of the template that opens at 0."""
    a, depth, start, j = [], 0, 2, 0
    while j < len(t):
        two = t[j:j + 2]
        if two in ("{{", "[["): depth += 1; j += 2; continue
        if two in ("}}", "]]"):
            depth -= 1
            if not depth: a.append(t[start:j]); break
            j += 2; continue
        if t[j] == "|" and depth == 1: a.append(t[start:j]); start = j + 1
        j += 1
    pos, named = [], {}
    for x in a[1:]:
        m = re.match(r"\s*([\w ]+?)\s*=(?!=)(.*)", x, re.S)
        if m: named[m[1].strip().lower()] = m[2].strip()
        else: pos.append(x.strip())
    return pos, named, j + 2


def infobox(text):
    m = re.search(r"\{\{\s*Infobox (?:television|TV|TV series|television show|animanga/Header|soap opera|web series)\s*(?=[\n|}])", text, re.I)
    return args(text[m.start():])[1] if m else {}


def items(v):
    """A list-like infobox value, cut into wikitext pieces."""
    v = no_comments(v or "")
    v = re.sub(r"\{\{\s*(?:plainlist|plain list|ubl|ubli|unbulleted list|hlist|flatlist|flat list|indented plainlist|idp|ublist|unbulletedlist|collapsible list|csv|comma separated entries)\s*(?:\|(?:\s*(?:title|framestyle|class|expand|titlestyle|bullets?|style|list_style|item_style)\s*=[^|]*\|)*|\}\})", "\n", v, flags=re.I)
    v = re.sub(r"\{\{\s*end\s*(?:plainlist|flatlist|plain list)\s*\}\}", "\n", v, flags=re.I)
    out, now, depth, i = [], "", 0, 0
    while i < len(v):
        two = v[i:i + 2]
        if two in ("{{", "[["): depth += 1; now += two; i += 2; continue
        if two in ("}}", "]]"):
            if depth: depth -= 1; now += two
            i += 2; continue
        br = re.match(r"<br\s*/?\s*>|\n\s*\*+|\n|\||·|•", v[i:], re.I) if not depth else None
        if br: out.append(now); now = ""; i += br.end(); continue
        now += v[i]; i += 1
    out.append(now)
    return [x.strip(" *\n,") for x in out if x.strip(" *\n,")]


def plain_items(v, commas=True):
    out = []
    for p in items(v):
        t = text_of(p)
        for q in (re.split(r",\s*|\s+/\s+", t) if commas else [t]):
            q = q.strip(" *|,;")
            if q and "=" not in q and q.lower() not in [o.lower() for o in out]: out.append(q)
    return out


def number(v):
    m = re.search(r"\d[\d,]*", strip_refs(text_of(v or "")))
    return int(m[0].replace(",", "")) if m else None


def dates(v):
    """Every date in an infobox field as YYYY[-MM[-DD]]; 'present' when it says so."""
    v = strip_refs(no_comments(v or "")); found = []
    for m in re.finditer(r"\{\{\s*(?:start|end|film|dts|date)[^|{}]*\|([^{}]*)\}\}", v, re.I):
        p = [x.strip() for x in m[1].split("|") if x.strip() and "=" not in x and x.strip()[0].isdigit()]
        if p and re.fullmatch(r"\d{4}", p[0]): found.append((m.start(), "-".join([p[0]] + [f"{int(x):02d}" for x in p[1:3] if x.isdigit()])))
        elif p and re.fullmatch(r"\d{4}-\d\d-\d\d", p[0]): found.append((m.start(), p[0]))
    w = re.sub(r"\{\{[^{}]*\}\}", lambda m: " " * len(m[0]), v)
    for m in re.finditer(rf"\b({MON})\s+(?:(\d{{1,2}}),?\s+)?(\d{{4}})|\b(\d{{1,2}})\s+({MON})\s+(\d{{4}})|\b(\d{{4}})-(\d\d)-(\d\d)\b|\b((?:19|20)\d\d)\b", w):
        if m[1]: found.append((m.start(), f"{m[3]}-{MONTHS[m[1]]:02d}" + (f"-{int(m[2]):02d}" if m[2] else "")))
        elif m[4]: found.append((m.start(), f"{m[6]}-{MONTHS[m[5]]:02d}-{int(m[4]):02d}"))
        elif m[7]: found.append((m.start(), f"{m[7]}-{m[8]}-{m[9]}"))
        else: found.append((m.start(), m[10]))
    out = [d for _, d in sorted(found)]
    if re.search(r"\bpresent\b", v, re.I): out.append("present")
    return out


def categories(text): return [c.strip().replace("_", " ") for c in re.findall(r"\[\[\s*Category\s*:\s*([^\]|]+)", text, re.I)]


def cut_blocks(t):
    """Drops templates that stand on their own line, and tables, by matching their brackets."""
    out, i, bol = [], 0, True
    while i < len(t):
        if (t.startswith("{{", i) and bol) or t.startswith("{|", i):
            depth, j = 0, i
            while j < len(t):
                two = t[j:j + 2]
                if two in ("{{", "{|"): depth += 1; j += 2
                elif two in ("}}", "|}") and not (two == "|}" and t[j:j + 3] == "|}}"): depth -= 1; j += 2
                else: j += 1
                if not depth: break
            inner = t[i:j]
            if re.match(r"\{\{\s*(?:nihongo|lang|nowrap|abbr|'|-|em|\")", inner, re.I): out.append(inner); bol = False   # words, not a block
            i = j; continue
        out.append(t[i]); bol = t[i] == "\n" or (bol and t[i] == " "); i += 1
    return "".join(out)


def paragraphs(raw):
    raw = cut_blocks(strip_refs(no_comments(raw), REF)); out = []           # footnotes first: some hold lists and blank lines
    for p in re.split(r"\n\s*\n|\n(?=[*#:;])", raw):
        if re.match(r"\s*[*#:;|!]", p): continue
        r = rich(p)
        if r.text.strip(): out.append(r.cut(0, len(r.text)))
    return out


def lead(text):
    top = re.split(r"^==[^=]", text, maxsplit=1, flags=re.M)[0]; ps = paragraphs(top)
    bold = re.search(r"^[\"“]?\x27\x27\x27.*", top, flags=re.M | re.S)
    return ps or (paragraphs(bold[0]) if bold else [])        # an infobox with a missing bracket swallows the lead


HEADS = ["premise", "plot", "synopsis", "plot summary", "overview", "plot overview", "story", "summary", "premise and synopsis", "plot synopsis", "series overview",
         "setting", "background and premise", "series premise", "show premise", "premise and plot", "plot and characters", "premise and characters", "storyline", "storylines", "series synopsis",
         "setting and premise", "premise and setting", "plot and setting", "setting and plot", "show synopsis", "story overview", "concept", "format", "series summary", "description", "about", "plotline", "general plot"]


def premise_section(text):
    """The first section whose heading names the premise, up to its first sub-heading. Paragraphs, whole."""
    text = no_comments(text)
    heads = [(m.start(), m.end(), len(m[1]), text_of(m[2]).lower()) for m in re.finditer(r"^(={2,})\s*(.*?)\s*=+\s*$", text, flags=re.M)]
    for want in HEADS:
        for k, (s, e, lvl, h) in enumerate(heads):
            if h != want: continue
            end = next((x[0] for x in heads[k + 1:]), len(text))
            ps = paragraphs(text[e:end])
            if sum(len(p.text.split()) for p in ps) >= 8: return h, ps
    return None, []


ABOUT = r"\b(follow(?:s|ing|ed)?|cent(?:er|re)(?:s|ed|ing|d)?|centring|revolve[sd]?|revolving|tells?|telling|told|depict(?:s|ing|ed)?|chronicl(?:es|ed|ing)|explor(?:es|ed|ing)|focus(?:es|ed|ing|ses|sed)?|set (?:in|at|on|during|within|around|against|aboard|\d+)|about|concern(?:s|ed|ing)|examine[sd]|portray(?:s|ed|ing)|takes? place|took place|dramati[sz]e[sd]|detail(?:s|ed|ing)|features?|featured|traces|story of|involve[sd]|premise|deal(?:s|t) with|adventures of|lives of|life of)\b|\bas (?:[A-Z][\w’'.\" ]+, )?(?:an?|the) [^.]*?\b(?:who|whose|which)\b|\bstar(?:s|ring|red)\b.*\bas\b.*(?:,| )(?:an?|the|who|two|three)\b|\bplay(?:s|ed) (?:an?|the)\b"
# Anything that tells how the run went, or that is not about what the show is.
NOT_ABOUT = r"\b(premier\w*|renew\w*|cancel\w*|critic\w*|acclaim\w*|awards?|nominat\w*|Emmys?|Golden Globes?|Peabody|filmed|filming|taped|shot (?:in|on|at)|order(?:ed)?|rating|ratings|rated|Nielsen|viewers?|viewership|audiences?|directed by|composed|theme song|released|debut\w*|reviews?|reception|syndicat\w*|reruns?|spawned|spin-?offs?|revival|reboot|remake|DVD|Blu-ray|stream(?:ing|ed)|popular\w*|success\w*|hiatus|aired|airs|airing|broadcast\w*|network|pilot|seasons?|episodes?|finale|final|eventually|later|last(?:ed)?|ran|run|originally|replaced|joined|departed|left the|return(?:ed)? to|executive produc\w*|produc(?:ed|tion|er|ers)|showrunner|created by|writers?|longest|cult|greatest|best|sequel|years? (?:after|later)|midseason|time ?slot|ended|conclu\w+|subsequent\w*|initial(?:ly)?|first (?:year|few)|by the (?:end|time)|guest[- ]star\w*|cameos?|opening titles|title sequence|opening credits|co-?stars)\b"
# Inside a premise section most of those words belong to the story ("a news producer"), so only words about the run count.
ABOUT_RUN = r"\b(premiere[sd]?|renewed|cancel+ed|cancellation|ratings|viewers|(?:aired|airs|airing)|Nielsen|DVD|spawned|spin-?offs?|seasons?|episodes?|finale|midseason|reruns?|syndicat\w+|NBC|CBS|ABC|HBO|Showtime|theme song|title sequence|opening credits|guest[- ]star\w*|recurring roles?|hiatus|eventually|later in the (?:series|show)|(?:over|throughout) the (?:course|run))\b"
# Words in an opening that still give the run away and cannot be cut without rewriting the sentence. Same field as pool B.
LEAK = r"\b(?:short-lived|long-running|longest-running|hit (?:series|show|sitcom|drama|comedy)|award-winning|critically|cult|popular|ratings|seasons?|(?:one|two|three|four|five|six|seven|eight|nine|ten|\d+)[- ](?:season|year run)|premier\w+|renewed|cancell?ed|cancellation|revived|revival|returned|ended|spawned|iconic|classic|beloved|influential|landmark|groundbreaking|finale|final|\d+ episodes|syndicat\w+)\b"
def leaks(t): return sorted({m[0].lower() for m in re.finditer(LEAK, t or "", re.I)})
# Where an identity sentence stops saying what the show is and starts saying how its run went.
STOP = re.compile(rf"(?:,|;|\s[–—-])?\s*\(?(?:\b(?:and|that|which|who|it|as|where)\s+)*(?:\b(?:has|have|had|was|were|is|are|also|first|originally|initially|currently|formerly|previously|subsequently|then|later|has been|being)\s+)*"
                  rf"(?:\b(?:aired|airs|airing|air|ran|run|runs|running|premier\w+|debut\w*|broadcast|broadcasts|broadcasted|televised|shown|seen|lasted|lasting|cancel\w*|renewed|conclud\w+|ended|ending|consist\w*|compris\w*|spann\w+|syndicated|released|screened|distributed|originated|streamed|streaming)\b"
                  rf"|\bfrom (?:the )?(?:(?:{MON})\b|\d{{4}}|early|late|mid|fall|spring|summer|\d{{1,2}} )|\b(?:on|in|since|until|beginning|starting|between|during|through|by|of) (?:the )?(?:(?:{MON})\b|\d{{4}}\b(?=\s*(?:[,.;)–-]|$|to\b|and\b|until|through|on\b|with\b|as\b|by\b|for\b))|(?:fall|spring|summer|winter|autumn) (?:of )?\d{{4}}|\d{{4}}[–-])|\bfor (?:only |just |a total of |\w+ )?(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\d+|a single|several) (?:\w+ )?(?:seasons?|episodes?|years?)|\bwith (?:a total of |only )?\d+|\b\d+ (?:half-hour |hour-long |one-hour )?(?:episodes|seasons)|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|\w+teen) (?:seasons|episodes)|\bseasons?\b|\b(?:a |an )?mid-?season\b|\bnow in its|\b\d{{4}}[–-](?:\d{{2,4}}|present))", re.I)


def norm(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower().replace("&", "and")
    return re.sub(r"[^a-z0-9]+", " ", re.sub(r"\s*\([^)]*\)\s*$", "", t)).strip()


def identity(paras):
    """The first sentence of the lead that says 'X is a ...'."""
    for p in paras[:2]:
        for s in sentences(p)[:2]:
            if re.search(r"\b(?:is|was|are|were)\s+(?:an?|the|one|two)\b", s.text): return s
    return None


def opening(paras, sec, name):
    """Verbatim. (parts, text): the identity sentence cut before its run, then up to three sentences on what the show is about."""
    parts, first = [], identity(paras)
    if first:
        k = re.search(r"\b(?:is|was|are|were)\s+(?:an?|the|one|two)\b", first.text)
        m = STOP.search(first.text, k.end())
        # "a 1990 American sitcom": the year sits before the noun and is kept, it is no news about the run
        end = m.start() if m else len(first.text)
        piece = first.text[:end].rstrip(" ,;–—-(")
        while m:                                         # words left hanging by the cut
            t = re.sub(r"(?:[\s,;–—(-]+(?:and|or|but|that|which|who|it|is|was|has|have|had|been|being|are|were|based|loosely|the|an?|of|by|on|in|for|from|to|with|at|as|its|first|then|also|originally|where|when|exclusively|weekly|nightly|half-hour|created|produced|shown))$|[\s,;–—(-]+$", "", piece)
            if t == piece: break
            piece = t
        if len(piece.split()) - len(first.text[:k.end()].split()) >= 1:
            parts.append(dict(text=piece, source="lead", cut=bool(m)))
    words = sum(len(p["text"].split()) for p in parts); n = 0
    def more(sents, source):
        nonlocal words, n
        for s in sents:
            if n >= 3 or words >= 90: return
            if first is not None and s.text == first.text: continue
            if len(s.text.split()) < 5 or re.search(NOT_ABOUT if source == "lead" else ABOUT_RUN, s.text, 0 if source != "lead" else re.I) or not re.search(r"[.!?][\"”')\]]*$", s.text): 
                if n and source != "lead": return            # in a premise section, stop at the first sentence about the run
                continue
            if source == "lead" and not re.search(ABOUT, s.text, re.I): continue
            if not n and (source == "lead" or s is not sents[0]) and re.match(r"(?:There|He|She|They|His|Her|Their|Them|These|Those|However|But|Also|In addition|Additionally|Despite|Although|Unlike|Like|Other|Another|Both|Meanwhile|Soon|Afterwards?|Then)\b", s.text): continue
            parts.append(dict(text=s.text, source=source, cut=False)); words += len(s.text.split()); n += 1
    more([s for p in paras for s in sentences(p)], "lead")
    if not n and sec[1]: more([s for p in sec[1][:1] for s in sentences(p)][:4], f"section: {sec[0]}")
    return parts, "\n".join(p["text"] for p in parts) or None


def lead_premise(paras):
    first = identity(paras)
    hit = [s.text for p in paras for s in sentences(p) if (first is None or s.text != first.text) and re.search(ABOUT, s.text, re.I) and not re.search(NOT_ABOUT, s.text, re.I) and len(s.text.split()) >= 6]
    return " ".join(hit) or None


def form(paras):
    """The words the page uses for what kind of thing this is: 'medical drama television series'."""
    s = identity(paras)
    if not s: return None
    m = re.search(r"\b(?:is|was|are|were)\s+(?:an?|the|one of the|two)\s+(.+)", s.text)
    if not m: return None
    t = re.split(r"\s*(?:,(?! (?:\w+[- ]){0,3}(?:drama|comedy|sitcom|series|television))|;|\()|\s+(?:created|developed|that|which|starring|based|produced|written|aired|broadcast|about|set|on|for|from|by|in|featuring|and (?:the|a) |loosely|directed|centered|centred|following|where|who|inspired|adapted|premiered|airing|hosted|spun|with|conceived|presented|co-produced|filmed|made(?!-)|using|to|adaptation|remake|spin-off)\b", m[1])[0].strip(" .,")
    return t if t and len(t.split()) <= 14 else None


# ---- where the show came from -------------------------------------------------------------------------------------

LINKS = [
    ("spin_off_of", r"\b(?:spin-?off|spinoff|offshoot)(?: (?:television |TV |drama |comedy |animated |sitcom |prequel |sequel )*(?:series|show|sitcom|miniseries|continuation))?(?:,| and (?:sequel|prequel|continuation))? (?:of|from|to)\b|\bspun[- ]off (?:of|from)\b"),
    ("remake_of", r"\bremake of\b|\b(?:American|U\.?S\.?|English-language|Americanized) (?:version|adaptation|remake) of\b|\bre-?make of\b"),
    ("reboot_of", r"\b(?:reboot|re-?imagining|reimagined version|modern update|updated version)(?: (?:and \w+|series))? of\b"),
    ("revival_of", r"\b(?:revival|continuation) (?:series )?of\b|\brevives\b"),
    ("sequel_to", r"\bsequel(?: (?:television |TV )?(?:series|miniseries))? (?:to|of)\b|\bfollow-?up to\b"),
    ("prequel_to", r"\bprequel(?: (?:television |TV )?(?:series|miniseries))? (?:to|of|for)\b"),
    ("same_universe_as", r"\b(?:set in|shar(?:es|ing)|takes place in|part of|within|in) the same (?:\w+ )?(?:universe|continuity|world)(?: (?:as|of|with|created|established))?(?: (?:in|by))?\b|\bsharing continuity with\b|\bshares (?:its )?continuity with\b"),
    ("parody_of", r"\b(?:parody|spoof|satire|send-up) of\b|\bparodies\b"),
    ("inspired_by", r"\b(?:loosely |partly |partially |directly |also )?inspired by\b"),
    ("based_on", r"\b(?:loosely |partly |partially |directly |also |itself |in part )?(?:based|adapted)(?: (?:loosely|partly|in part|partially|directly))? (?:up)?(?:on|from)\b|\badapted by [^.;]{3,110}? from\b|\badaptation of\b|\badapts\b|\bTV version of\b|\btelevision version of\b"),
]
MEDIA = r"\b(graphic novels?|comic (?:book|strip)s?|comics?|webcomic|manga|novellas?|novels?|short stor(?:y|ies)|book series|books?|memoirs?|biograph(?:y|ies)|feature film|films?|movies?|telenovelas?|web series|television series|TV series|television show|miniseries|sitcoms?|series|show|video games?|stage play|plays?|musical|podcasts?|radio (?:program|show|series|drama)|toy line|toys?|characters?|stand-up(?: comedy)?|article|poems?|format|true (?:story|events)|real[- ]life|life of|sketch(?:es)?|board game|song|short|franchise|universe)\b"
# Linked words that describe the source and do not name it.
GENERIC = re.compile(r"^(?:(?:the )?(?:novel|book|film|movie|comic|comic book|comics|comic strip|manga|graphic novel|short story|memoir|television|television series|tv series|miniseries|sitcom|web series|telenovela|podcast|video game|play|musical|toy|toy line|radio|franchise|media franchise|character|fictional character|stand-up comedy|spin-off \(media\)|remake|sequel|prequel|reboot \(fiction\)|parody|satire|novella|trilogy|book series|novel series|film series|play \(theatre\)|biography|autobiography|animated series|animation|anime|science fiction|fantasy|western|western fiction|drama|comedy|crime|soap opera|cartoon|series|united states|united kingdom|british|israel|israeli|australia|australian|canada|canadian|colombia|spain|mexico|argentina|germany|sweden|denmark|norway|france|new zealand|england|the netherlands|netherlands|turkey|south korea|japan|dc comics|marvel comics|dark horse comics|image comics|vertigo \(comics\)|vertigo comics|sword and sorcery|monster movie|b movie|slasher film|film noir|sitcoms|swords and sorcery|superhero|dc vertigo|marvel|dc|wildstorm|disney|hanna-barbera|warner bros\.?|nintendo|hasbro|mattel|bible|character \(arts\)|book trilogy|web comic|webcomic|visual novel|light novel|syndicated|documentary|documentary film|the wb|upn|the wb television network|bbc america|netflix|archie comics|nbc|abc|cbs|fox|hbo|bbc|bbc one|bbc two|itv|channel 4|bbc three|the cw|showtime|fx|usa network|american broadcasting company|fox broadcasting company|fictional universe|shared universe|continuity \(fiction\)|canon \(fiction\)|series fiction|film|feature film|horror film|animated film|television show|television program|television sitcom|television film|british sitcom|british television|television in \w+|true crime|column|magazine|short film|non-fiction|true story|list of .*|.* language|.* people|\d{4} in .*)(?: \((?:tv network|network|tv channel|tv|genre|film|literature|broadcast)\))?)$", re.I)
SELFWORD = r"\b(?:the|this|its|their) (?:original |same |main |parent )?(?:series|show|program|sitcom|title|name)\b"


def title_spans(s):
    """Places in the sentence that name a work: italics and quoted or plain links, with the linked page if there is one."""
    out = []
    for a, b in s.ital:
        while b > a and s.text[b - 1] in " ,;": b -= 1              # "''Grey's Anatomy,''": the comma is not part of the title
        t = s.text[a:b].strip(" ,'\""); t = t if re.search(r"[A-Z]\.[A-Z]\.$", t) else t.rstrip(" .,")
        if not t: continue
        link = next((l[2] for l in s.links if l[0] < b and l[1] > a), None)
        out.append((a, b, t, link, True))
    for a, b, t in s.links:
        if any(x < b and y > a for x, y in s.ital): continue
        name = t.split("#")[0].strip() or t                    # "[[The Office (British TV series)|series of the same name]]" names The Office
        out.append((a, b, re.sub(r"\s*\([^()]*\)$", "", name) or name, t, False))
    for m in re.finditer(r'["“]([A-Z][^"“”]{2,80})["”]', s.text):       # a book or article named in quotation marks, without italics or link
        if not any(x[0] < m.end() and x[1] > m.start() for x in out): out.append((m.start(1), m.end(1), m[1].strip(" ,.?") if not m[1].endswith("?") else m[1], None, False))
    return sorted(out, key=lambda x: x[:2])


AND = re.compile(r"(?:,? and|,|, as well as)\s+(?:(?:is|was|as such is|it is|it was|also|loosely|partly|serves as|acts as|the|an?|direct|\w+(?:th|nd|rd|st)|first|second|third) ?)*(?:[\w-]+ )?$")


def is_self(label, link, me):
    if link is not None:
        l = link.split("#")[0]
        return l == "" or l[:1].upper() + l[1:] == me["page"]
    return norm(label) in me["names"]


def works_named_after(s, at, me):
    """'a sequel to X titled Y': Y is the subject, and it is not this show."""
    t = re.search(r"\b(?:titled|entitled|called|named)\s+", s.text[at:at + 90])
    if not t or re.search(r"[,;]|\bwhich\b", s.text[at:at + t.start()].rstrip(", ")): return False
    y = next((x for x in title_spans(s) if abs(x[0] - at - t.end()) < 4), None)
    if not any(x[0] < at + t.start() and x[1] > at and x[4] for x in title_spans(s)): return False       # "spin-off of the shorts called X"
    return bool(y) and not is_self(y[2], y[3], me) and norm(y[2]) not in me["names"]


def from_lead(paras, me, log):
    """Links the lead states about this show as subject. Every one keeps the sentence it came from."""
    out = []
    for pi, p in enumerate(paras):
        for si, s in enumerate(sentences(p)):
            taken = []
            for kind, pat in LINKS:
                for m in re.finditer(pat, s.text, re.I if kind != "remake_of" else 0):
                    if any(a < m.end() and b > m.start() for a, b in taken): continue
                    before, spans = s.text[:m.start()], title_spans(s)
                    why = None
                    ident = pi == 0 and si == 0
                    others = [x for x in spans if x[1] <= m.start() and x[4] and not is_self(x[2], x[3], me) and norm(x[2]) not in me["names"] and not (x[3] is None and " " in norm(x[2]) and norm(me["title"]).endswith(norm(x[2])))]
                    if others and not ident: why = "another title is the subject"
                    if ident and re.search(r"\b(?:which|itself|who|whose)\b[^,]*$", before) and others: why = "another title is the subject"
                    if re.search(r"\b(?:which (?:is|was|were|are) (?:itself|in turn|also|loosely)?|itself|in turn)\s*$", before) and others: why = "another title is the subject"
                    if others and not ident and re.match(r"\W*(?:It|The (?:[\w-]+ )?(?:series|show|sitcom|program|miniseries)|" + re.escape(me["title"]) + r")\b", s.text) and AND.search(s.text[others[-1][1]:m.start()]): why = None      # "It is a prequel to X and based on Y"
                    if others and not ident and re.search(r",\s*(?:it|the (?:series|show|sitcom|program|miniseries)|" + re.escape(me["title"]) + r")\s+(?:is|was|serves|acts)\b[^,]*$", before): why = None      # "Part of the X franchise, it is a spin-off of X"
                    if re.search(r"^(?:An?|Another|Two|Three|Several|Its|In \w+(?: \d+)?, an?|On .*?, an?) (?:[\w-]+ ){0,5}$", before) and kind not in ("based_on", "inspired_by", "parody_of"): why = "sentence is about a later show"
                    if re.search(r"\b(?:led to|spawned|produced(?! as)|followed by|resulted in|received|inspired|launched|had|has|have|generated|get|got|announced|developing|development|planned|proposed|considered|discuss\w*|attempt\w*|with|there (?:was|were)|as well as|including)\s+(?:an? |two |three |several |its |the )?(?:[\w-]+ ){0,4}$", before) and kind not in ("based_on", "inspired_by"): why = "sentence is about a later show"
                    if re.search(r"\b(?:characters?|theme(?: song| music)?|song|episodes?|title|pilot|role|name|films?|movies?|novels?|books?|seasons?|storylines?|spin-?offs?|plots?|house|set|setting|town|format|video games?|comics?|version|remakes?|adaptation|scripts?|stories|cases|some|many|several|most|segments?|sketch(?:es)?|games?)\b(?: [\w'’-]+){0,6}? (?:is|was|are|were|being|been)(?: \w+)?\s*$", before, re.I) and not re.search(r"^\W*(?:the |this )?(?:(?!of |for |to |from )[\w-]+ ){0,2}(?:series|show|program|sitcom|miniseries)\b", before, re.I): why = "the sentence is about a part of the show"
                    if re.search(r"\b(?:theme songs?|songs?|games?|toys?|books?|novels?|segments?|unrelated \w+)\s*$", before, re.I): why = "the sentence is about a part of the show"
                    if re.search(r"\b(?:itself|in turn|themselves)\b(?: \w+){0,3}\s*$", before): why = "another title is the subject"
                    if kind not in ("based_on", "inspired_by") and works_named_after(s, m.end(), me): why = "sentence is about a later show"
                    if re.search(r"\bnot\b(?: \w+){0,2}\s*$", before): why = "denied"
                    if ident and kind in ("based_on", "inspired_by") and re.search(r"\b(?:character|detective|doctor|lawyer|family|man|woman|person)\s*$", before): why = "a character is the subject"
                    after = s.text[m.end():]
                    stop = re.search(r"\b(?:that (?:aired|ran|was|starred|had)|which|who|(?<!the )starring|created by|developed by|produced by|premier\w+|aired|broadcast|spawned|stars?|is set|follows?|centers?|focus\w*|about|tells|written|with|where|while|following|itself|but|although|when|after|before)\b|[;:]", after)
                    end = m.end() + (stop.start() if stop else len(after))
                    by = re.search(r"\b(?:by|from)\b", s.text[m.end():end]); by_at = m.end() + by.start() if by else end
                    cand = [x for x in spans if m.end() <= x[0] < end and not is_self(x[2], x[3], me) and not (x[3] and GENERIC.match(x[3].split("#")[0].strip()))]
                    writer = lambda x: not x[4] and re.match(r"(?:['’]s?)?\s+(?:(?:[\w-]+ ){0,3}(?:novels?|books?|novellas?|short stor(?:y|ies)|plays?|memoir|comics?|comic books?|characters?|series of|stories)\b)", s.text[x[1]:]) and re.fullmatch(r"(?!The )[A-Z][\w.’'-]*(?: [\w.’'-]+)+", x[2]) or not x[4] and re.match(r"['’]s?\s", s.text[x[1]:])
                    authors = [x for x in cand if writer(x)]; cand = [x for x in cand if not writer(x)]
                    works = [x for x in cand if x[4]]
                    if not works: works = [x for x in cand if x[0] < by_at][:1 if kind != "same_universe_as" else 4]
                    if works:                                      # keep only titles joined to the first by commas, 'and', '&', or 'by Someone'
                        keep = [works[0]]
                        for x in works[1:]:
                            gap = s.text[keep[-1][1]:x[0]]
                            if len(gap) < 70 and re.fullmatch(r"[\s,&\"“”'()\d–-]*(?:(?:and|or|the|its|sequels?|as|well|also|novels?|films?|series|book|books|both|spin-offs?|television|comic|to a lesser extent)[\s,\"“”'(]*)*(?:\d{4}[\s\w]{0,20})?", gap): keep.append(x)
                            else: break
                        works = keep
                    if not works and authors and kind in ("based_on", "inspired_by"): works = [(authors[0][0], authors[0][1], None, None, False)]
                    if not works and by and re.search(MEDIA, s.text[m.end():end], re.I) and kind in ("based_on", "inspired_by"):
                        who = next((x for x in cand if x[0] >= by_at), None)
                        if who: works = [(who[0], who[1], None, None, False)]
                    same = re.search(r"\b(?:of|with|by) (?:the|its) same (?:name|title)\b|\b(?:eponymous|same-titled|self-titled|identically titled)\b", s.text[m.end():end])
                    if (not works or works[0][2] is None) and same and re.search(MEDIA, s.text[m.end():end], re.I):
                        who = next((x for x in spans if m.end() + same.end() <= x[0] < end and not x[4]), None); named = re.match(r"[,\s]*(?:written )?by (?:[a-z-]+ ){0,3}((?:[A-Z][\w.’'-]*\s?)+)", s.text[m.end() + same.end():])
                        works = [(m.end(), m.end() + same.end(), me["title"], None, False)]; same_by = [who[2]] if who else [named[1].strip()] if named else None
                    else: same_by = None
                    if why == "sentence is about a later show" and re.match(r"(?:An?|Another)\b", before) and works and not re.match(rf"\s*{SELFWORD}", s.text[m.end():works[0][0]] + " x") or why == "sentence is about a later show" and works and re.match(r"An? ", before) and "original" in s.text[m.end():works[0][0]]:
                        if re.search(r",\s*(?:the (?:[\w-]+ )?(?:series|show|sitcom|program|miniseries|revival|remake|reboot|spin-?off|sequel|prequel|version|drama|comedy|cartoon)|it|this|each episode|" + "|".join(map(re.escape, [me["title"], *me["title"].split(": ")])) + r")(?!\w)", s.text[works[-1][1]:]): why = None     # "A spin-off of X, the series follows ..."
                    said = s.text[m.start():min(len(s.text), (works[-1][1] if works else min(end, m.end() + 90)))]
                    if works and re.match(rf"\s*{SELFWORD}[^,]{{0,12}}(?:,| titled| called| named)", s.text[m.end():works[0][0]]) and not ident: why = why or "sentence is about a later show"
                    sourced = any(r >= m.start() for r in s.refs)
                    if kind == "inspired_by" and not sourced and not why: why = "inspired by, but the lead gives no source"
                    if not works and not why:
                        why = "no title named"
                    if why:
                        log.append(dict(kind=kind, why=why, sentence=s.text, titles=[(x[2], x[3]) for x in works if x[2]])); taken.append((m.start(), m.end())); continue
                    taken.append((m.start(), max(m.end(), works[-1][1])))
                    for x in works:
                        med = re.search(MEDIA, s.text[m.end():x[0]], re.I) or re.match(r"\W{0,2}(?:\w+ )?" + MEDIA, s.text[x[1]:x[1] + 30], re.I)
                        out.append(dict(kind=kind, title=x[2], link=x[3], target_type=med[1].lower() if med else None, stated=said, sentence=s.text, where="lead", sourced=sourced, by=same_by))
    return out


def franchises(paras, me, log):
    """'part of the X franchise', 'set in the X universe'. Kin, not a parent: the founder of a franchise says it too."""
    out = []
    for p in paras:
        for s in sentences(p):
            for a, b, t, l, it in title_spans(s):
                near = re.match(r"\s*(?:shared |media |television |TV |fictional |expanded )*(franchise|universe|continuity)\b", s.text[b:]) or (re.search(r"\b(franchise|universe|[A-Z]\w+verse)\b", t) and re.search(r"[A-Z]", t))
                pre = re.search(r"\b(?:part|installments?|entry|instalment|series|show|drama|spin-?off|member|program|sitcom|set|component|takes place|chapter)\s+(?:of|in|from|within|to)\s+(?:the )?[\"“]?$", s.text[:a])
                if not near or not pre or (l and GENERIC.match(l.split("#")[0].strip())): continue
                others = [x for x in title_spans(s) if x[1] <= a and x[4] and not is_self(x[2], x[3], me)]
                if others and (AND.search(s.text[others[-1][1]:pre.start() + a - len(s.text[:a])]) or norm(others[-1][2]) in norm(t)): others = []
                why = "another title is the subject" if others else "the page calls it the start of the franchise" if re.search(r"\b(first|original|flagship|launched|spawned|began|parent|start)\b", s.text[:a], re.I) and not re.search(r"\bfirst (?:spin|\w+ spin)", s.text[:a]) else None
                if why: log.append(dict(kind="part_of_franchise", why=why, sentence=s.text)); continue
                e = b + (re.match(r"[^.,;]{0,40}?\b(?:franchise|universe|continuity)\b", s.text[b:]) or re.match("", "")).end()
                out.append(dict(kind="part_of_franchise", title=t, link=l, target_type="franchise", stated=s.text[pre.start():e], sentence=s.text, where="lead", sourced=any(r >= a for r in s.refs)))
    return out


# "An original idea by X", "Characters created by X": a credit, not an earlier work.
CREDIT = re.compile(r"\W*(?:(?:an?|the|his|her|their) )?(?:original )?(?:ideas?|concepts?|creation|created|formats?|screenplay|teleplay|script|stand-?up (?:comedy|act|material|routines?)|life|lives|experiences?|(?:real[- ])?life (?:story|experiences?)|true (?:story|events)|(?:actual|real) events?)\b(?! (?:of|&))", re.I)


def from_box(box, me):
    """based_on, inspired_by and preceded_by are parents; related and followed_by are kept apart because they give no direction."""
    out, rel = [], []
    for field, kind in (("based_on", "based_on"), ("inspired_by", "inspired_by")):
        v = no_comments(box.get(field, ""))
        if not v.strip(): continue
        sourced = "<ref" in v.lower(); v = strip_refs(v); used = False
        for m in re.finditer(r"\{\{\s*(?:based on|basedon)\s*\|", v, re.I):
            pos, named, _ = args(v[m.start():]); used = True
            if not pos: continue
            by = [text_of(x) for x in pos[1:] if text_of(x)]
            for piece in items(pos[0]):
                r = rich(piece); found = [x for x in title_spans(r) if not is_self(x[2], x[3], me) and not (x[3] and GENERIC.match(x[3].split("#")[0].strip()))]
                works = [x for x in found if x[4]] or found[:1]
                if not works and r.text.strip(): works = [(0, 0, r.text.strip(" '\"“”"), None, False)]
                if works and not found and re.fullmatch(r"(?:the |a |original )?(?:novels?|books?|films?|characters?.*|comics?|stories|concept.*|works?|short stories)", works[0][2], re.I): works = [(0, 0, None, None, False)]
                if not any(x[3] for x in works) and CREDIT.match(r.text): continue
                for x in works:
                    if x[2] and norm(x[2]) in me["names"] and x[3] is None and not by and not re.search(MEDIA, r.text, re.I): continue
                    med = re.search(MEDIA, r.text[:x[0]] + " " + r.text[x[1]:], re.I) if x[1] else None
                    out.append(dict(kind=kind, title=x[2], link=x[3], by=by or None, target_type=med[1].lower() if med else None, stated=r.text.strip() + (" by " + ", ".join(by) if by else ""), where="infobox", field=field, sourced=sourced))
        if not used:
            for piece in items(v):
                r = rich(piece); cutoff = re.search(r"\bby\b", r.text); lim = cutoff.start() if cutoff else len(r.text)
                found = [x for x in title_spans(r) if x[0] < max(lim, 1) and not is_self(x[2], x[3], me) and not (x[3] and GENERIC.match(x[3].split("#")[0].strip()))]
                works = [x for x in found if x[4]] or found[:1]
                if not works and CREDIT.match(r.text): continue
                who = r.text[cutoff.end():].strip(" .") if cutoff else None
                if not works:
                    if cutoff and cutoff.start() < 3: continue
                    t = r.text[:lim].strip(" '\"“”,")
                    if not t or re.fullmatch(r"(?:the |a )?(?:novels?|books?|films?|true story|characters?.*|comics?|original (?:series|concept|format).*|an? .*)", t, re.I): continue
                    works = [(0, 0, t, None, False)]
                for x in works:
                    med = re.search(MEDIA, r.text[:x[0]] + " " + r.text[x[1]:], re.I) if x[1] else None
                    out.append(dict(kind=kind, title=x[2], link=x[3], by=[who] if who else None, target_type=med[1].lower() if med else None, stated=r.text.strip(), where="infobox", field=field, sourced=sourced))
    for field in ("preceded_by", "related", "followed_by"):
        for piece in items(strip_refs(box.get(field, ""))):
            r = rich(piece); spans = title_spans(r)
            works = [x for x in spans if x[4]] or [x for x in spans if not GENERIC.match((x[3] or "").split("#")[0].strip())]
            if not works and r.text.strip() and len(r.text) < 90: works = [(0, 0, re.sub(r"\s*\([^)]*\)$", "", r.text.strip()), None, False)]
            for x in works:
                if is_self(x[2], x[3], me): continue
                note = " ".join(re.findall(r"\(([^)]*)\)", r.text)) or None
                d = dict(title=x[2], link=x[3], stated=r.text.strip(), where="infobox", field=field)
                if field == "preceded_by": out.append(dict(kind="preceded_by", target_type=None, by=None, sourced=False, **d))
                else: rel.append(dict(note=note, **d))
    return out, rel
