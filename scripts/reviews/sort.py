"""Sorts every sentence: what it is about (6 topics) and whether it judges. Trained on data/reviews/labels.json.

Text used by the sorter: the sentence with names masked, so it cannot learn shows. Performers are added as a yes/no mark.
"""
import glob, json, os, re, sys
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import find as F, text
sys.path.insert(0, os.path.join(F.ROOT, "scripts", "clusters"))
import mask, vectors
MODELS = os.path.join(F.ROOT, "scripts", "embed", ".models")
vectors.HERE = F.HERE            # our own cache of vectors
TOPICS = ["S", "P", "E", "C", "B", "V", "J"]
CUES = {
    "P": r"\b(perform\w*|cast\w*|actors?|actress\w*|plays?|played|playing|portray\w*|role|star(?:s|red|ring)?|chemistry|ensemble|comedic|charisma\w*|accent|line readings?|deliver(?:s|y))\b",
    "E": r"\b(feels?|feeling|tone|tense|tension|funny|hilarious|laugh\w*|scar(?:y|ed)|cry\w*|heartbreak\w*|moving|thrill\w*|bleak|warm\w*|unsettling|eerie|haunting|exhausting|boring|gripping|engross\w*|mood|atmosphere|watching|you|dread|joy\w*|uncanny|emotional\w*)\b",
    "C": r"\b(script\w*|writ(?:ing|ers?|ten)|direct\w*|pac(?:e|ing)|plot\w*|narrative|episodes?|season|structure|visual\w*|cinematograph\w*|camera\w*|score|music|design|themes?|storyline\w*|dialogue|jokes?|series|show|storytelling|characters)\b",
    "B": r"\b(HBO|Apple|Netflix|based on|novel|books?|created by|creators?|showrunner|premieres?|review|critics|streaming|network|previous|years? ago|19\d\d|20\d\d)\b",
    "V": r"\b(best|worst|worth|must-see|recommend\w*|winner|triumph|masterpiece|disappoint\w*|stands? out|one of the|great show|good show|skip|watch(?:able)?)\b",
    "+": r"\b(best|better|worst|worse|great|good|bad|brilliant\w*|excellent\w*|superb\w*|wonderful\w*|perfect\w*|fine|strong\w*|weak\w*|fail\w*|succeed\w*|compelling\w*|dull|flat|thin|rich\w*|smart\w*|clever\w*|impressive\w*|delight\w*|charming\w*|engaging|hollow|shallow|messy|uneven|terrific|stunning\w*|beautiful\w*|remarkable|memorable|too|not enough|never quite|unfortunately|fortunately|problem|issue|struggles?|steals?|shines?|excels?|effective\w*|convincing\w*|satisf\w*|frustrat\w*|entertaining|lacks?|works?)\b",
}


TITLES = {json.load(open(f))["title"].title() for f in glob.glob(os.path.join(F.ROOT, "data/shows/*.json"))}


def performers():
    """{show: surnames and full names of actors} from the pages' cast sections and 'Character (Actor Name)' in the reviews."""
    out, billed = {}, {}
    store = json.load(open(os.path.join(F.CACHE, "pages.json"))); shows = json.load(open(os.path.join(F.CACHE, "found.json")))
    for sid in shows:
        if not os.path.exists(os.path.join(F.ROOT, f"data/shows/{sid}.json")): out[sid], billed[sid] = set(), set(); continue      # extra.json: names come from the reviews alone
        d = json.load(open(os.path.join(F.ROOT, f"data/shows/{sid}.json"))); page = d["evidence"]["title"]["source"].split("/wiki/")[1].replace("_", " ")
        base = re.sub(r" \((?:.*TV series|miniseries)\)$", "", page); names, sure = set(), set()
        for k in (page, base + " season 1"):
            t = (store.get(k) or {}).get("text", "")
            names |= {F.plain(b or re.sub(r" \(.*?\)$", "", a)) for a, b in re.findall(r"(?:^|\n)\s*[*;|]\s*(?:'')?\[\[([^\]|#:]+)(?:\|([^\]]+))?\]\]\s*(?:as\b|\n\s*\||,|\()", t)}
            sure |= {F.plain(b or re.sub(r" \(.*?\)$", "", a)) for a, b in re.findall(r"\n\s*[*;]\s*(?:'')?\[\[([^\]|#:]+)(?:\|([^\]]+))?\]\]\s*as\b", t)}
            box = re.search(r"\|\s*starring\s*=(.*?)\n\s*\|\s*\w+\s*=", t, re.S)
            sure |= {F.plain(b or re.sub(r" \(.*?\)$", "", a)) for a, b in re.findall(r"\[\[([^\]|#:]+)(?:\|([^\]]+))?\]\]", box[1])} if box else set()
        out[sid] = {n for n in names | sure if 1 < len(n.split()) < 5}; billed[sid] = sure
    return out, billed


def load():
    R = [r for r in text.reviews() if not r["why"]]; (cast, billed), S = performers(), []
    for r in R:
        joined = " ".join(r["paragraphs"])
        for m in re.finditer(r"\(((?:[A-Z][\w.'’-]+ ){1,3}[A-Z][\w'’-]+)\)", joined): cast[r["show"]].add(re.sub(r"^.*['’]s ", "", m[1]))
    for sid in cast:             # makers and titles also stand in brackets; they stay only if the page bills them as cast
        f = os.path.join(F.ROOT, f"data/shows/{sid}.json"); d = json.load(open(f)) if os.path.exists(f) else dict(people=[], title=""); makers = {p["name"] for p in d["people"]} | {d["title"]}
        cast[sid] = {n for n in cast[sid] if len(n.split()) > 1 and (n in billed[sid] or n not in makers) and n.title() not in TITLES and not re.search(r"\bof\b", n, re.I)}
    for r in R:
        for p, s in text.sentences(r): S.append(dict(id=text.sid(r, s), show=r["show"], review=r["id"], outlet=r["outlet"], para=p, text=s))
    last = {k: {n.split()[-1] for n in v} - {"Jr.", "Jr"} for k, v in cast.items()}
    for x in S: x["actor"] = [n for n in cast[x["show"]] if n in x["text"]] or [w for w in last[x["show"]] if len(w) > 3 and re.search(rf"\b{re.escape(w)}\b", x["text"])]
    return R, S, cast


def masked(S):
    path = os.path.join(F.CACHE, "ner.json"); store = json.load(open(path)) if os.path.exists(path) else {}
    todo = [s["text"] for s in S if s["id"] not in store]
    if todo:
        for x, h in zip([s for s in S if s["id"] not in store], mask.ner(todo, MODELS)): store[x["id"]] = h
        json.dump(store, open(path, "w"))
    hits = [{int(k): v for k, v in store[s["id"]].items()} for s in S]
    # the list of ordinary words comes from the 24 alone, so adding shows cannot move their results
    low = mask.lower_counts([s["text"] for s in S if os.path.exists(os.path.join(F.ROOT, f"data/shows/{s['show']}.json"))])
    out = mask.mask_names([s["text"] for s in S], [s["show"] for s in S], hits, low)
    return [" ".join(t.split()[:120]) for t in out]        # a few run-on blocks are longer than the models read


def cues(S):
    return np.array([[bool(re.search(p, s["text"], re.I)) for p in CUES.values()] + [bool(s["actor"]), "(" in s["text"], s["text"].startswith(("“", '"')), len(s["text"].split()) > 30, "?" in s["text"]] for s in S], float)


def model(): 
    from sklearn.linear_model import LogisticRegression
    return LogisticRegression(C=0.5, max_iter=4000, class_weight="balanced")


if __name__ == "__main__":
    from sklearn.metrics import confusion_matrix, f1_score
    from sklearn.model_selection import GroupKFold, cross_val_predict
    R, S, cast = load(); at = {s["id"]: i for i, s in enumerate(S)}
    L = json.load(open(os.path.join(F.ROOT, "data/reviews/labels.json")))["labels"]
    gone = [l for l in L if l["id"] not in at]; print("labelled", len(L), "no longer kept as text:", len(gone), [l["topic"] for l in gone])
    L = [l for l in L if l["id"] in at]; idx = [at[l["id"]] for l in L]; sub = [S[i] for i in idx]
    M = masked(sub); V = vectors.embed("bge-small", M, MODELS, 4); X = np.hstack([V * 3, cues(sub)])
    y = np.array([l["topic"] for l in L]); g = np.array([l["judges"] for l in L]); tr = np.array([l["part"] != "test" for l in L]); shows = np.array([s["show"] for s in sub])
    three = np.array(["experience, craft or performance" if t in "ECP" else "verdict" if t == "V" else "story, background or furniture" for t in y])
    held = {}
    for name, t in (("topic", y), ("three groups", three), ("judges", g)):
        cv = cross_val_predict(model(), X[tr], t[tr], groups=shows[tr], cv=GroupKFold(8)); print(name, "inside training, other shows:", round((cv == t[tr]).mean(), 2), "macro F1", round(f1_score(t[tr], cv, average="macro"), 2), "always the commonest:", round(max((t[tr] == c).mean() for c in set(t[tr])), 2))
        if "--final" in sys.argv:
            p = model().fit(X[tr], t[tr]).predict(X[~tr]); print("  HELD OUT", round((p == t[~tr]).mean(), 2), "macro F1", round(f1_score(t[~tr], p, average="macro"), 2)); c = sorted(set(t)); print(c); print(confusion_matrix(t[~tr], p, labels=c))
            held[name] = dict(right=float((p == t[~tr]).mean()), always_commonest=float(max((t[~tr] == k).mean() for k in c)), per_kind={str(k): dict(in_sample=int((t[~tr] == k).sum()), found=int(((p == k) & (t[~tr] == k)).sum()), called=int((p == k).sum())) for k in c})
    if held: json.dump(dict(evidence=dict(tag="calculated", method=f"Trained on {int(tr.sum())} labelled sentences, scored on {int((~tr).sum())} random ones it never saw. Labels were given by a language model, not a person."), held_out=held), open(os.path.join(F.ROOT, "data/reviews/separation.json"), "w"), indent=1)
