"""Which shows count: reads the two Wikipedia list pages and sorts every row into kept or excluded, with the reason."""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "corpus"))
import wiki
wiki.CACHE = os.path.join(HERE, ".cache")      # the same polite client as the corpus, with its own cache
from fetch import plain

LISTS = {"HBO": "List of HBO original programming", "HBO Max": "List of HBO Max original programming"}
MONTHS = "January February March April May June July August September October November December".split()


def cells(row):
    """Cells of one wikitable row, splitting on pipes that are not inside a link or a template."""
    out, now, depth, i = [], "", 0, 0
    while i < len(row):
        two = row[i:i + 2]
        if two in ("[[", "{{"): depth += 1; now += two; i += 2; continue
        if two in ("]]", "}}"): depth -= 1; now += two; i += 2; continue
        if depth <= 0 and (two == "||" or row[i:i + 1] == "|" and (not now.strip("\n ") or now.endswith("\n"))):
            out.append(now); now = ""; i += 2 if two == "||" else 1; continue
        now += row[i]; i += 1
    out.append(now)
    span, res = 1, []
    for c in out[1:]:
        m = re.match(r'\s*((?:\w+="[^"]*"\s*)+)\|', c)
        n = int((re.search(r'colspan="(\d+)"', m.group(1)) or [0, 1])[1]) if m else 1
        res += [(c[m.end():] if m else c).strip()] * n
    return res


def day(text):
    """First date in a cell as YYYY-MM-DD, or YYYY."""
    m = re.search(r"\{\{\s*(?:start|end|film|dts|series)[^|{}]*\|(?:[a-z]+=\w+\|)*(\d{4})\|(\d{1,2})\|(\d{1,2})", text, re.I)
    if m: return "%s-%02d-%02d" % (m[1], int(m[2]), int(m[3]))
    m = re.search(rf"({'|'.join(MONTHS)})\s+(\d{{1,2}}),\s+(\d{{4}})", text)
    if m: return "%s-%02d-%02d" % (m[3], MONTHS.index(m[1]) + 1, int(m[2]))
    m = re.search(rf"(\d{{1,2}})\s+({'|'.join(MONTHS)})\s+(\d{{4}})", text)
    if m: return "%s-%02d-%02d" % (m[3], MONTHS.index(m[2]) + 1, int(m[1]))
    m = re.search(r"\b((?:19|20)\d\d)\b", text)
    return m[1] if m else None


def strip_refs(x):
    x = re.sub(r"<!--.*?-->", "", x, flags=re.S)
    return re.sub(r"<ref\b[^>]*/>|<ref\b[^>]*>.*?</ref>", "", x, flags=re.S | re.I)


def rows():
    got = wiki.pages(LISTS.values())
    for platform, name in LISTS.items():
        page = got[name]
        heads = {}
        parts = re.split(r"^(=+)\s*(.*?)\s*=+\s*$", strip_refs(page["text"]), flags=re.M)
        for eq, head, body in zip(parts[1::3], parts[2::3], parts[3::3]):
            heads = {k: v for k, v in heads.items() if k < len(eq)}; heads[len(eq)] = head
            where = " > ".join(heads[k] for k in sorted(heads))
            for table in re.findall(r"^\{\|.*?^\|\}", body, flags=re.S | re.M):
                chunks = re.split(r"^\|-.*$", table, flags=re.M)
                cols = next((re.split(r"\n!|!!", "\n" + c[c.index("\n!") + 1:])[1:] for c in chunks if "\n!" in "\n" + c and re.search(r"\n!", c)), None)
                if not cols: continue
                cols = [re.sub(r"[^a-z]", "", re.sub(r"\{\{(?:small|abbr)\||scope=\S+|style=\"[^\"]*\"", "", c.lower())) for c in cols]
                for c in chunks:
                    if "\n|" not in c or re.search(r"\n!", c): continue
                    v = cells(re.sub(r"\n\|\}\s*$", "", c))
                    if not v or not v[0]: continue
                    yield platform, page, where, dict(zip(cols, v)), v


def title_of(cell):
    link = re.search(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", cell)
    text = plain(re.sub(r"\{\{\s*efn.*?\}\}", "", re.sub(r"\{\{sort\|[^|]*\|(.*?)\}\}(?='|\s|$|\{)", r"\1", cell, flags=re.S), flags=re.S)).strip("'\" ")
    return text, (link[1].strip() if link else None)


def judge(where, cell, row):
    """None to keep the row, or why it is left out."""
    genre = " ".join(v for k, v in row.items() if "genre" in k).lower()
    notes = " ".join(row.values())
    if "Upcoming" in where: return "not released yet"
    if re.search(r"Unscripted|Specials", where): return "unscripted or a special"
    if re.search(r"Kids", where): return "kids' and family programming"
    if "Continuations" in where: return "continuation: earlier seasons were made for another network"
    if "Regional" in where: return "regional: the list says these were commissioned or acquired, without saying which"
    if re.search(r"\(seasons? [2-9]|\(seasons 3", cell): return "continuation: earlier seasons were made for another network"
    if re.search(r"reality|docuseries|cooking|documentary", genre): return "unscripted"
    if re.search(r"\bfamily film|children's|preschool", genre): return "kids' and family programming"
    m = re.search(r"Produced by (.*?)(?: for .*?)?; branded as", plain(notes))
    if m and "HBO" not in m[1]: return f"acquired: made by {m[1]} and only branded as an HBO Original in North America"
    return None


def candidates(since="2015", before="9999"):
    """(kept rows, excluded rows). The year comes from the list; the exact date is read later from the show's page."""
    keep, out = [], []
    for platform, page, where, row, raw in rows():
        title, link = title_of(raw[0])
        first = next((day(row[k]) for k in row if "premiere" in k or "first" in k or "yearaired" in k), None)
        why = judge(where, raw[0], row)
        rec = dict(platform=platform, title=re.sub(r"\s*\(seasons? .*?\)$", "", title), link=link, first=first, section=where, row=row, raw=raw, list=page)
        if why: out.append({**rec, "why": why})
        elif not first: out.append({**rec, "why": "no date in the list"})
        elif since <= first < before: keep.append(rec)
    return keep, out
