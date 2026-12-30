"""Is the Apple-HBO difference in mood more than swearing and the share of comedies? Adds "mood_check" to data/pilots/dialogue.json.

  scripts/embed/.venv/bin/python scripts/pilots/mood_check.py --hbo-roster DIR      run after dialogue.py
"""
import argparse, json, os, re
import numpy as np
import dialogue as d, measure as M
from subtitles import D, load
SWEAR = re.compile(r"^(?:mother)?f+u+c+k\w*|^s+h+i+t\w*|^bullshit\w*|^bitch\w*|^ass(?:es|hole\w*)?$|^cunt\w*|^dick\w*|^damn\w*|^goddamn\w*|^hell$|^piss\w*|^bastard\w*|^cock\w*|^crap\w*|^pussy\w*")
a = argparse.ArgumentParser(); a.add_argument("--hbo-roster", default=os.path.join(D, "roster", "hbo")); a = a.parse_args()
genre = {x["id"]: " ".join(x["genres"]).lower() for p in (os.path.join(D, "roster", "apple"), a.hbo_roster) for x in load(p)}
subs = [x for f in ("subtitles_api.json", "subtitles.json") for x in json.load(open(os.path.join(M.OUT, f)))["episodes"] if x["usable"] and x["pilot"] and not x["non_english"] and x["show"] in genre]
rows = []
for x in subs:
    w = re.findall(r"[a-z']+", " ".join(d.text("subtitles", x["id"])).lower().replace("’", "'")); s = [bool(SWEAR.match(t)) for t in w]; r = [sum(s) / len(w)]
    for k in M.PYPI:
        lex = M.lexicon(k)
        for keep in (w, [t for t, b in zip(w, s) if not b]): v = [lex[t] for t in keep if t in lex]; r.append(sum(v) / len(v))
    rows.append(r)
Y = np.array(rows); g = np.array([x["studio"] == "Apple TV" for x in subs]); base = np.array([[np.log(x["words"]), x["words_per_minute"], x["year"]] for x in subs], float)
com = np.array([bool(re.search("comedy|sitcom|satire", genre[x["show"]])) for x in subs], float)[:, None]; rng = np.random.default_rng(11); out = dict(apple=int(g.sum()), hbo=int((~g).sum()), swear_words_per_1000=dict(apple=round(1000 * Y[g, 0].mean(), 2), hbo=round(1000 * Y[~g, 0].mean(), 2)), comedy_share=dict(apple=round(float(com[g].mean()), 3), hbo=round(float(com[~g].mean()), 3)))
for j, n in enumerate(("labmt", "labmt, no swearing", "vader", "vader, no swearing"), 1):
    for lab, X in (("", base), (", same share of comedies", np.c_[base, com])): out[n + lab] = dict(zip(("difference", "p"), d.gap(Y[:, j], g, X, rng)))
p = os.path.join(M.OUT, "dialogue.json"); J = json.load(open(p)); J["mood_check"] = out; J["evidence"]["mood_check"] = {"tag": "calculated", "method": "scripts/pilots/mood_check.py"}; json.dump(J, open(p, "w"), indent=1, ensure_ascii=False)
for k, v in out.items(): print(k, v)
