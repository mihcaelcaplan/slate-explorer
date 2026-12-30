"""Netflix's own viewing figures (What We Watched, January 2023 to June 2026), matched to the shows on the map. -> data/scores/netflix.json
Give the folder of the seven spreadsheets:  python3 scripts/scores/netflix.py FOLDER   (links: about.netflix.com, "What We Watched")
Hours are added up over the reports and a show's seasons. Titles under 100,000 hours in a half year are not in the reports, so hours are a floor.
A title is matched by name, or by another name of the show (.cache/names.json, from build.py); where the map has two shows of one name, only a Netflix one is taken, and only if it is alone."""
import collections, glob, json, os, re, sys
from openpyxl import load_workbook
from pages import ROOT, norm
SEASON = re.compile(r"\s*[:\-–]\s*(?:(?:the\s+)?(?:complete\s+)?(?:limited series|miniseries|season|series|part|volume|vol\.|book|chapter|collection)\b.*)$", re.I)
hours, seen = collections.Counter(), collections.defaultdict(set)
for f in sorted(glob.glob(os.path.join(sys.argv[1], "*.xlsx"))):
    for sheet in load_workbook(f, read_only=True):
        if sheet.title in ("Film", "Movies"): continue
        for r in sheet.iter_rows(values_only=True):
            if len(r) < 5 or not isinstance(r[4], (int, float)) or not r[1]: continue
            for t in {norm(SEASON.sub("", x.strip())) for x in str(r[1]).split("//")[:1]}: hours[t] += r[4]; seen[t].add(os.path.basename(f))
P = json.load(open(os.path.join(ROOT, "public/data/pool-shows.json")))["shows"]; N = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache/names.json"); also = json.load(open(N)) if os.path.exists(N) else {}
by = collections.defaultdict(list)
for s in P:
    for n in {norm(s["title"]), *also.get(s["id"], [])}: by[n].append(s)
cand = collections.defaultdict(list); twins = []
for n, ss in by.items():
    if n not in hours or not n: continue
    q = ss if len(ss) == 1 else [s for s in ss if s["network"] == "netflix"]
    if len(q) == 1: cand[q[0]["id"]].append(n)
    else: twins.append(ss[0]["title"])
out = {}
for u, ns in cand.items(): n = max(ns, key=lambda n: hours[n]); out[u] = dict(hours=int(hours[n]), reports=len(seen[n]))  # a show under two names: the one watched more, never both, in case one is another title
if __name__ == "__main__":
    json.dump(dict(source="Netflix, What We Watched: a Netflix engagement report, seven half years from January 2023 to June 2026 (about.netflix.com). Hours viewed worldwide, all seasons and reports added up.", evidence=dict(tag="fact"), shows=out), open(f"{ROOT}/data/scores/netflix.json", "w"), separators=(",", ":"))
    n = {s["id"]: s for s in P}; print(len(out), "shows;", sum(n[u]["network"] == "netflix" for u in out), "of", sum(s["network"] == "netflix" for s in P), "Netflix's own; left out as twins:", len(twins))
    for u, x in sorted(out.items(), key=lambda t: -t[1]["hours"])[:12]: print(n[u]["title"], n[u]["network"], n[u]["year"], x)
    print("not found:", [s["title"] for s in P if s["network"] == "netflix" and s["id"] not in out][:40])
