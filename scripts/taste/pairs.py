"""Pairs of shows a good map of taste should put close together, and 150 shows to try a new text on.

maker   the same person is credited in both Wikipedia openings with creating or writing the show, and neither page lists the other
kin     sequel, spin-off, remake, revival or shared world, from the pool's lineage records
critic  a published critic likened one to the other (data/reviews/parents.json), not from the same source, franchise or maker

    scripts/embed/.venv/bin/python scripts/taste/pairs.py        writes data/taste/pairs.json
No person has marked shows yet: these stand in for taste, and sharing a maker is not the same as sharing an audience.
"""
import collections, glob, json, random, re
NAME = r"[A-Z][\w'’-]+(?: (?:[A-Z]\.|de|van|von|of|[A-Z][\w'’-]+)){1,3}"
CREDIT = re.compile(r"\b(?:created|written|co-created|devised|developed)(?:(?:,? and|,) (?:written|directed|produced|co-written|executive produced|developed|created))* by ((?:" + NAME + r")(?:(?:, and |, | and )" + NAME + r"){0,3})")
KIN = {"spin_off_of", "sequel_to", "prequel_to", "revival_of", "reboot_of", "remake_of", "same_universe_as"}


def shows():
    out = {}
    for f in sorted(glob.glob("data/roster/*/*.json")) + sorted(glob.glob("data/pool/[a-z]*/*.json")):
        x = json.load(open(f))
        if isinstance(x, dict) and x.get("wikipedia_url") and x.get("title"): out.setdefault(x["wikipedia_url"], {**x, "network": x.get("network") or f.split("/")[2]})
    return out


def words(x):
    o, p = x.get("opening_text") or "", x.get("premise_text") or ""
    return o if p and p[:60] in o else (o + " " + p).strip()


def main():
    R = shows(); near = set(); kin = set()
    for u, x in R.items():
        for r in [r for k in ("lineage", "related") if isinstance(x.get(k), list) for r in x[k]]:
            v = r.get("wikipedia_url") if isinstance(r, dict) else None
            if v in R and v != u:
                near.add(frozenset((u, v)))
                if r.get("kind") in KIN: kin.add(frozenset((u, v)))
    M = collections.defaultdict(set)
    for u, x in R.items():
        for m in CREDIT.finditer((x.get("opening_text") or "") + " " + (x.get("premise_text") or "")):
            for n in re.split(r", and |, | and ", m[1]): M[n].add(u)
    groups = [sorted(s) for _, s in sorted(M.items()) if len(s) > 1]
    maker, had = [], set()
    for i, g in enumerate(groups):
        for a in range(len(g)):
            for b in range(a + 1, len(g)):
                k = frozenset((g[a], g[b]))
                if k not in near and k not in had: had.add(k); maker.append([g[a], g[b], i])
    title = collections.defaultdict(list)
    for u, x in R.items(): title[x["title"]].append(u)
    slug = {json.load(open(f))["id"]: json.load(open(f)).get("wikipedia_url") for f in glob.glob("data/roster/*/*.json") if isinstance(json.load(open(f)), dict) and "id" in json.load(open(f))}
    critic = set()
    for p in json.load(open("data/reviews/parents.json"))["pairs"]:
        a = slug.get(p["show"]) or (title.get(p["show"].replace("-", " ").title()) or [None])[0]
        for q in p["parents"]:
            b = title.get(q["title"], [])
            if a and len(b) == 1 and a != b[0] and not q["same_source_franchise_or_maker"]: critic.add((a, b[0]))

    # The trial: enough text to write from, and enough pairs inside it to measure.
    # Only shows the 35-word vectors cover, so old and new ways are scored on the same 150.
    import numpy as np
    have = {(s["title"], str(s["year"])) for s in json.loads(str(np.load("scripts/twists/model.npz")["meta"]))["shows"]}
    enough = {u for u, x in R.items() if len(words(x).split()) >= 50 and (x["title"], (x.get("first_release") or "")[:4]) in have}
    rnd = random.Random(1); trial = []
    def add(l):
        for u in l:
            if u not in trial: trial.append(u)
    for a, b in sorted(critic):
        if a in enough and b in enough and len(trial) < 36: add([a, b])
    big = [g for g in ([u for u in g if u in enough] for g in groups) if len(g) >= 3]; rnd.shuffle(big)
    for g in sorted(big, key=len, reverse=True):
        if len(trial) < 126: add(rnd.sample(g, min(4, len(g))))
    k = sorted(map(sorted, kin)); rnd.shuffle(k)
    for a, b in k:
        if a in enough and b in enough and len(trial) < 149: add([a, b])
    trial = sorted(trial[:150]); T = set(trial)
    out = dict(evidence=dict(tag="calculated", method=" ".join(__doc__.split("\n\n")[1].split())), shows=len(R),
               maker=maker, kin=sorted(map(sorted, kin)), critic=sorted(map(list, critic)), related=sorted(map(sorted, near)), trial=trial)
    with open("data/taste/pairs.json", "w") as f: json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(len(R), "shows;", {k: len(out[k]) for k in ("maker", "kin", "critic", "trial")}, "; inside the trial:", {k: sum(p[0] in T and p[1] in T for p in out[k]) for k in ("maker", "kin", "critic")},
          "makers", len({p[2] for p in maker if p[0] in T and p[1] in T}))


if __name__ == "__main__": main()
