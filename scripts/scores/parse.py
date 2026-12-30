"""Critics' scores as a Wikipedia page states them: Rotten Tomatoes (share of good reviews, %) and Metacritic (0 to 100).
critics(wikitext) -> {"rotten_tomatoes": [..], "metacritic": [..]}, one number for each season the page gives, in page order. Only the numbers and review counts are kept."""
import re

RT, MC = r"rotten\s*tomatoes", r"metacritic"
def clean(t):
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S); t = re.sub(r"<ref[^>]*/>|<ref.*?</ref>", "", t, flags=re.S | re.I)
    t = re.sub(r"\{\{\s*nbsp\s*\}\}|&nbsp;| ", " ", t); t = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", t); return re.sub(r"'{2,}", "", t)

def prose(t, name, other, value):
    """Sentences that name the site: the numbers after the name, before the other site is named or the paragraph ends."""
    out = []
    for m in re.finditer(name, t, re.I):
        rest = t[m.end():m.end() + 420].split("\n")[0]; rest = re.split(other + "|" + name, rest, flags=re.I)[0]
        if re.search(r"audience|user score|viewers", rest[:120], re.I): continue
        v = re.search(value, rest, re.I)
        if v:
            n = re.search(r"(\d[\d,]*)\s+(?:\w+\s+){0,2}(?:reviews|critics|reviewers)", rest, re.I)
            out.append((int(next(g for g in v.groups() if g)), int(n[1].replace(",", "")) if n else None))
    return out

def templates(t, names):
    """{{Rotten Tomatoes prose|93|8.1|45}}, {{Metacritic prose|78|24}}"""
    out = []
    for m in re.finditer(r"\{\{\s*(?:" + names + r")\s*\|([^{}]*)\}\}", t, re.I):
        a = [x.strip() for x in m[1].split("|")]; pos = [x for x in a if "=" not in x]
        if pos and re.fullmatch(r"\d{1,3}%?", pos[0]): out.append((int(pos[0].rstrip("%")), None))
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
    r = table(t, r"(?:rotten_?tomatoes|rt)", r"(\d{1,3})\s*(?:%|\{\{)") or templates(t, r"rotten tomatoes prose|rt prose") + prose(t, RT, MC, r"(\d{1,3})\s*(?:%|percent|per cent)")
    m = table(t, r"(?:metacritic|mc)", r"(\d{1,3})\b") or templates(t, r"metacritic prose|mc prose") + prose(t, MC, RT, r"(\d{1,3})\s*(?:out of|/|of)\s*(?:a\s+(?:possible\s+)?)?100|(?:score|rating|average|metascore)\s+(?:of|was|is)?\s*(\d{2,3})(?![\d.]|\s*(?:%|reviews|critics|out|/))")
    return dict(rotten_tomatoes=[x for x in r if x[0] <= 100], metacritic=[x for x in m if x[0] <= 100])
