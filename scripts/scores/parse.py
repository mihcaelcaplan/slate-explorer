"""Critics' scores as a Wikipedia page states them: Rotten Tomatoes (share of good reviews, %) and Metacritic (0 to 100).
critics(wikitext) -> {"rotten_tomatoes": [..], "metacritic": [..]}, one number for each season the page gives, in page order. Only the numbers and review counts are kept."""
import re

RT, MC = r"rotten\s*tomatoes", r"metacritic"
def clean(t):
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S); t = re.sub(r"<ref[^>]*/>|<ref.*?</ref>", "", t, flags=re.S | re.I)
    t = re.sub(r"\{\{\s*'(s?)\s*\}\}", r"'\1", t); t = re.sub(r"\{\{\s*nbsp\s*\}\}|&nbsp;| ", " ", t); t = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", t); return re.sub(r"'{2,}", "", t)

FILM = r"\b(?:the|this|its|a|action|animated|feature)\s+(?:[\w-]+\s+)?(?:film|movie)\b(?!\s+(?:critic|review|and television))"
COUNT = r"(?<![/.\d])(\d[\d,]*)\s+(?:\w+\s+){0,2}(?:reviews|critics|reviewers)"
def prose(t, name, other, value, ahead):
    """Sentences that name the site: "a 93% rating on <site>", else the first number after the name, before a site is named again or the paragraph ends."""
    out = []
    for m in re.finditer(name, t, re.I):
        if t[:m.start()].rstrip().endswith("{{"): continue  # a link template
        if re.search(FILM, re.split(r"\n|[.!?][\"”’']?\s", t[max(0, m.start() - 300):m.start()])[-1], re.I): continue  # the figure is a film's, not the show's
        v = re.search(ahead, t[max(0, m.start() - 160):m.start()], re.I)
        if v and not re.search(r"audience|user|\btop \d", t[max(0, m.start() - 160):m.start()][v.start() - 8 if v.start() > 8 else 0:], re.I):
            n = re.search(COUNT, v[0] + re.split(r"\.\s", t[m.end():m.end() + 160].split("\n")[0])[0], re.I); out.append((int(v[1]), int(n[1].replace(",", "")) if n else None)); continue
        rest = t[m.end():m.end() + 420].split("\n")[0]; rest = re.split(other + "|" + name, rest, flags=re.I)[0]
        if re.search(r"audience|user score|viewers", rest[:120], re.I): continue
        v = re.search(value, rest, re.I)
        if v:
            n = re.search(COUNT, rest, re.I)
            out.append((int(next(g for g in v.groups() if g)), int(n[1].replace(",", "")) if n else None))
    return out

def templates(t, names):
    """{{Rotten Tomatoes prose|93|8.1|45}}, {{Metacritic prose|78|24}}"""
    out = []
    for m in re.finditer(r"\{\{\s*(?:" + names + r")\s*\|([^{}]*)", t, re.I):
        a = [x.strip() for x in m[1].split("|")]; pos = [x.split("=")[1].strip() for x in a if re.match(r"score\s*=", x)] or [x for x in a if "=" not in x]
        if pos and re.fullmatch(r"\d{1,3}%?", pos[0]): out.append((int(pos[0].rstrip("%")), None))
    return out

def grid(t, percent):
    """A plain table with a column for each site: 82% (11 reviews) is Rotten Tomatoes, 78 (24 reviews) Metacritic."""
    out = []
    for m in re.finditer(r"\{\|.*?\n\|\}", t, re.S):
        if re.search(RT, m[0], re.I): out += [(int(a), int(b)) for a, b in re.findall(r"\|\s*(\d{1,3})" + ("%" if percent else "") + r"\s*(?:<br ?/?>)?\s*\((\d+) (?:reviews|critics)\)", m[0])]
    return out

def table(t, key, value):
    """{{Television critical response|rotten_tomatoes1=93% (45 reviews)|metacritic1=78 (24 reviews)}}"""
    out = []
    for m in re.finditer(r"\|\s*" + key + r"\s*_?\d*\s*=([^\n|]*(?:\{\{[^{}]*\}\}[^\n|]*)*)", t, re.I):
        v = re.search(value, m[1])
        if v: n = re.search(r"(\d+)\s*(?:reviews|critics)", m[1]); out.append((int(v[1]), int(n[1]) if n else None))
    return out

def critics(text):
    t = clean(text)
    r = table(t, r"(?:rotten_?tomatoes|rt)", r"(\d{1,3})\s*(?:%|\{\{)") or grid(t, True) or templates(t, r"rotten tomatoes prose|rt prose") + prose(t, RT, MC, r"(\d{1,3})\s*(?:%|percent|per cent)", r"(\d{1,3})\s*(?:%|percent)(?![^.\n;]*%)[^.\n;]{0,110}\b(?:on|at|from|by)\s[^.\n;%]{0,60}$")
    m = table(t, r"(?:metacritic|mc)", r"^\s*(\d{1,3})\b") or grid(t, False) or templates(t, r"metacritic prose|mc prose") + prose(t, MC, RT, r"(\d{1,3})\s*(?:out of|/|of)\s*(?:a\s+(?:possible\s+)?)?100|(?:score|rating|average|metascore)\s+(?:of|was|is)?\s*(\d{2,3})(?![\d.]|\s*(?:%|reviews|critics|out|/))", r"(?<![/.\d])(\d{2,3})(?!\s*(?:%|/\s*\d\b|/\s*10\b|reviews|critics|\d|\.\d))(?:\s*(?:/|out of)\s*(?:a possible )?100)?[^.\n;\d]{0,60}\b(?:on|at|from|by)\s[^.\n;%\d]{0,60}$")
    return dict(rotten_tomatoes=[x for x in r if x[0] <= 100], metacritic=[x for x in m if 10 <= x[0] <= 100])
