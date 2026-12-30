"""Parent and child pairs from Wikipedia's own list pages: (child title, parent title, kind, list page)."""
import re, unicodedata
import dump
import parse_a as P
PAGES = [("List of American television shows based on foreign shows", 1, 0, "remake_of"), ("List of British television series based on American television series", 0, 1, "remake_of"),
         ("List of television series revivals", 0, 3, "revival_of"), ("List of television spinoffs", 0, 1, "spin_off_of")]


def cells(row):
    """Raw cells of a table row, keeping bars inside links and templates."""
    out, now, depth, i = [], None, 0, 0; row = "\n" + row
    while i < len(row):
        two = row[i:i + 2]
        if two in ("{{", "[["): depth += 1
        if two in ("}}", "]]"): depth -= 1
        if two in ("{{", "[[", "}}", "]]"): now = (now or "") + two if now is not None else None; i += 2; continue
        if not depth and (two in ("\n|", "\n!") or two in ("||", "!!")):
            if now is not None: out.append(now)
            now = ""; i += 2; continue
        if now is not None: now += row[i]
        i += 1
    if now is not None: out.append(now)
    return out


def grid(text):
    """Rows of every table with cells that span several rows or columns filled in."""
    text = P.strip_refs(P.no_comments(text))
    for table in re.findall(r"(?ms)^\{\|.*?^\|\}", text):
        held = {}
        for row in re.split(r"(?m)^\|-.*$", table)[1:]:
            cs = [c for c in cells(row.replace("\n|}", "")) if c.strip() or "||" in row]; out, k = {}, 0
            for c in cs:
                while held.get(k, (0,))[0] > 0: n, v = held[k]; out[k] = v; held[k] = (n - 1, v); k += 1
                m = re.match(r"([^\[{|]*?)\|(?!\|)(.*)", c, re.S); att, v = (m[1], m[2]) if m and "=" in m[1] else ("", c)
                rs = int((re.search(r"rowspan\s*=\s*\"?(\d+)", att) or [0, 1])[1]); cl = int((re.search(r"colspan\s*=\s*\"?(\d+)", att) or [0, 1])[1])
                for _ in range(cl): out[k] = v; held[k] = (rs - 1, v); k += 1
            for j in [j for j in held if j not in out and held[j][0] > 0]: n, v = held[j]; out[j] = v; held[j] = (n - 1, v)
            if out: yield out


def linked(cell):
    """Titles of the shows a cell names in italics. A link to a part of a page is not a show's own page."""
    out = []
    for m in re.finditer(r"''+\s*\[\[([^\]|]+)(?:\|[^\]]*)?\]\]", cell or ""):
        t = m[1].strip().replace("_", " ")
        if "#" not in t and not re.match(r"(?:File|Image|List of|Category):?", t): out.append(t[:1].upper() + t[1:])
    return out


def found():
    got = dump.pages([p[0] for p in PAGES])
    for name, a, b, kind in PAGES:
        for r in grid(got[name]["text"]):
            ps, cs = linked(r.get(a)), linked(r.get(b))
            if len(ps) == 1:
                for c in cs: yield c, ps[0], kind, name


if __name__ == "__main__":
    import collections; F = list(found()); print(collections.Counter(f[2:] for f in F)); print(F[::150])
