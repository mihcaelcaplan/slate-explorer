"""What the writer of the layer texts is shown: a show's Wikipedia opening and premise, without its title and its credits.
The writer never sees who made a show, so two shows by one maker cannot be written alike for that reason. Nothing here is committed output."""
import collections, glob, json, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
NAME = r"[A-Z][\w'’-]+(?: (?:[A-Z]\.|de|van|von|of|[A-Z][\w'’-]+)){1,3}"
CREDIT = re.compile(r"\b(?:created|written|co-created|devised|developed)(?:(?:,? and|,) (?:written|directed|produced|co-written|executive produced|developed|created))* by ((?:" + NAME + r")(?:(?:, and |, | and )" + NAME + r"){0,3})")
# A sentence about making, showing or judging the show says nothing about its story.
MAKING = re.compile(r"\b(created by|written by|developed by|devised by|directed by|produced by|executive produc|co-created|showrunner|starring|stars |premiered|aired|broadcast|streaming|renewed|cancell?ed|season[s]? (?:was|were|has|have|premiere)|nominat|award|emmy|bafta|golden globe|critic|acclaim|ratings|viewers|filmed|portrayed by|played by|network|spin-off|sequel to|remake of|reboot of|soundtrack|dvd|blu-ray|theme (?:song|music))\b", re.I)


def records():
    out = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "data/roster/*/*.json"))) + sorted(glob.glob(os.path.join(ROOT, "data/pool/*/*.json")), key=lambda f: ("/_" in f, f)):
        d = json.load(open(f))
        if isinstance(d, dict) and d.get("wikipedia_url") and d["wikipedia_url"] not in out: out[d["wikipedia_url"]] = d | {"_net": os.path.basename(os.path.dirname(f))}
    return out


def makers(R):
    M = collections.defaultdict(set)
    for u, d in R.items():
        for m in CREDIT.finditer(f"{d.get('opening_text') or ''} {d.get('premise_text') or ''}"):
            for n in re.split(r", and |, | and ", m[1]): M[n].add(u)
    return M


def kin(R):
    K = collections.defaultdict(set)
    for u, d in R.items():
        for x in [x for k in ("related", "lineage") if isinstance(d.get(k), list) for x in d[k]]:  # the rosters keep a word there
            v = x.get("wikipedia_url")
            if v in R and v != u: K[u].add(v); K[v].add(u)
    return K


LIST = NAME + r"(?:(?:, and |, | and |, with )" + NAME + r")*"
WHO = re.compile(r"\b(?:(?:created|written|developed|devised|directed|produced|played|portrayed)(?:(?:,? and|,) \w+)* by|starring|stars) (?:an ensemble cast (?:of|including) )?" + LIST + r"|\((?:" + LIST + r")\)")


def shown(d, most=260):
    """The story text a writer sees, at most `most` words, whole sentences. If dropping every sentence with a credit leaves little,
    those sentences stay and only the names go."""
    t = _shown(d, most, MAKING); return t if len(t.split()) >= 45 else max(t, _shown(d, most, None), key=lambda x: len(x.split()))


def _shown(d, most, drop):
    bare = re.sub(r"\s*\(.*?\)$", "", d.get("title") or ""); seen, out, n = set(), [], 0
    for s in re.split(r"(?<=[.!?])[\"”']?\s+", f"{d.get('premise_text') or ''}\n{d.get('opening_text') or ''}"):
        s = s.strip(); k = re.sub(r"\W+", "", s.lower())[:60]
        if not k or k in seen or (drop and drop.search(s)): continue
        if not drop: s = WHO.sub("", s)
        seen.add(k); s = re.sub(r"(?<!\w)" + re.escape(bare) + r"(?!\w)", "The show", s) if len(bare) > 3 else s
        n += len(s.split())
        if n > most and out: break
        out.append(s)
    return " ".join(out)
