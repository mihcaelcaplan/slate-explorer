"""The last year of shows whose record has none, and that are not known to be running: the infobox field for the last episode, from the Wikipedia dump
of 1 December 2026. -> data/layers/last-year.json.   python3 scripts/map/last.py <folder of lookup.py>   Then run build.py.
A field that says "present" gives running: true. A page without a readable field is listed under `silent` and gets no year."""
import json, os, re, sys, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..")); sys.path[:0] = [os.path.join(ROOT, "scripts", "layers"), sys.argv[1]]
import source
from lookup import pages
R = source.records(); want = [x["id"] for x in json.load(open(os.path.join(ROOT, "public/data/pool-shows.json")))["shows"] if not R[x["id"]].get("last_release") and R[x["id"]].get("running") is not True and R[x["id"]].get("status_kind") != "running"]
title = lambda u: urllib.parse.unquote(u.split("/wiki/")[1]).replace("_", " "); got = pages([title(u) for u in want]); out, silent = {}, []
FIELD = lambda n: re.compile(r"^\s*\|\s*" + n + r"\s*=\s*(.*?)(?=^\s*\||^\}\})", re.S | re.M | re.I); year = lambda t: max(map(int, re.findall(r"\b(?:19|20)\d\d\b", re.sub(r"<ref.*?(?:/>|</ref>)|<!--.*?-->", "", t, flags=re.S))), default=None)
for u in want:
    p = got.get(title(u)); t = (p or {}).get("text") or ""; last = [m for m in FIELD(r"last_aired").findall(t)] + [m for m in FIELD(r"released").findall(t)]; first = R[u].get("first_release"); now = any(re.search(r"\bpresent\b", re.sub(r"<!--.*?-->", "", m, flags=re.S), re.I) for m in FIELD(r"last_aired").findall(t)); ys = [y for y in map(year, last) if y]
    y = max(ys) if ys else None; ok = y and (not first or y >= int(str(first)[:4]))
    if now: out[u] = dict(running=True, page=f"https://en.wikipedia.org/w/index.php?oldid={p['revid']}")
    elif ok: out[u] = dict(last=y, page=f"https://en.wikipedia.org/w/index.php?oldid={p['revid']}")
    else: silent.append(u)
json.dump(dict(evidence=dict(tag="fact", reason="The infobox field for the last episode on the page version linked with each show."), dates=out, silent=silent), open(os.path.join(ROOT, "data/layers/last-year.json"), "w"), ensure_ascii=False, indent=0)
print(len(want), "asked,", sum("last" in x for x in out.values()), "years,", sum("running" in x for x in out.values()), "still running,", len(silent), "silent"); print(silent[:12]); print(out.get("https://en.wikipedia.org/wiki/Game_of_Thrones"), out.get("https://en.wikipedia.org/wiki/Veep"))
