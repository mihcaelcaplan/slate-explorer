"""Shows looked for against scripts found -> data/pilots/coverage.json. Counts by studio and by how the show ended.

  python3 scripts/pilots/coverage.py [--hbo-roster DIR]     DIR defaults to data/roster/hbo
"""
import argparse, collections, glob, json, os
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "..", "..", "data"); O = os.path.join(D, "pilots")
C = collections.Counter
load = lambda p: [json.load(open(f)) for f in sorted(glob.glob(os.path.join(p, "*.json")))]
a = argparse.ArgumentParser(); a.add_argument("--hbo-roster", default=os.path.join(D, "roster", "hbo")); a = a.parse_args()
found = json.load(open(os.path.join(O, "sources.json")))["scripts"]; seen = json.load(open(os.path.join(HERE, "seen_elsewhere.json")))
by = C(s["show"] for s in found); pilots = {s["show"] for s in found if s["pilot"]}; other = {x["show"]: x for x in seen["scripts"]}
core = load(os.path.join(D, "shows")); roster = [("Apple TV", r) for r in load(os.path.join(D, "roster", "apple"))] + [("HBO + HBO Max", r) for r in load(a.hbo_roster)]
studio = lambda p: "Apple TV" if p.startswith("Apple") else "HBO + HBO Max"
def table(pairs):
    t = {}
    for s, r in pairs:
        x = t.setdefault(s, {}).setdefault(r["status_kind"], C()); x["shows"] += 1; x["with_script"] += r["id"] in by; x["with_pilot"] += r["id"] in pilots; x["seen_on_a_site_closed_to_us"] += r["id"] in other and r["id"] not in by
    return {s: {k: dict(v) for k, v in sorted(u.items())} for s, u in t.items()}
out = dict(note="'Seen' means that a search engine lists a page offering the script on a site whose robots.txt excludes Claude, so nothing was read there. Only shows searched for by name can be marked as seen: the 24 were, most of the roster was not.",
           core=[dict(show=s["id"], studio=studio(s["platform"]), status_kind=s["status_kind"], scripts=by[s["id"]], seen_elsewhere=other.get(s["id"])) for s in core],
           core_counts=table((studio(s["platform"]), s) for s in core), roster_counts=table(roster), scripts_found=dict(by),
           evidence={k: {"tag": "calculated", "method": "scripts/pilots/coverage.py from data/pilots/sources.json, scripts/pilots/seen_elsewhere.json and the rosters"} for k in ("core", "core_counts", "roster_counts", "scripts_found")})
json.dump(out, open(os.path.join(O, "coverage.json"), "w"), indent=2, ensure_ascii=False)
for k in ("core_counts", "roster_counts"):
    print(k)
    for s, u in out[k].items(): print("  ", s, u)
