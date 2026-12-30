"""Prompts for the writers of the myth pool, and their answers into data/myths.

  ask.py write           one prompt per batch into the work folder (they quote Wikipedia, so they are not committed);
                         the instructions alone go to data/myths/asked/writer.md
  ask.py second          the same instructions over a fixed sample, for a second writer who never sees the first
  ask.py keep            answers (work/answers/<batch>.json) into data/myths/<tradition>/<id>.json and _dropped.json
"""
import collections, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
WORK = os.environ.get("MYTHS_WORK", os.path.join(HERE, ".cache", "work")); OUT = os.path.join(ROOT, "data", "myths")
PER, SAMPLE = 26, 60; TODAY = "2026-12-30"; DUMP = "2026-12-01"
BOOKER = ["overcoming the monster", "rags to riches", "the quest", "voyage and return", "comedy", "tragedy", "rebirth", "none of these"]
THOMPSON = dict(A="mythological (creation, gods, how things came to be)", B="animals", C="tabu", D="magic", E="the dead", F="marvels", G="ogres", H="tests", J="the wise and the foolish", K="deceptions", L="reversal of fortune",
                M="ordaining the future", N="chance and fate", P="society", Q="rewards and punishments", R="captives and fugitives", S="unnatural cruelty", T="sex, love and marriage", U="the nature of life", V="religion", W="traits of character", X="humour")

RULES = """You are writing records for a pool of myths and traditional stories. For each PAGE below you get text taken from a Wikipedia
article. Work only from that text: do not add anything you know from elsewhere, and leave out any part of a story the text does
not tell. Write everything in your own plain words; never copy a sentence, and never quote more than three words in a row.

Care. Many of these stories belong to living peoples and religions. Describe; do not judge, joke, modernise or call a belief false.
Where the text says a story is sacred, secret, restricted to certain people, or told only at certain times, say so in "care" in
one plain sentence, and leave the restricted detail out. If the text says the page's account is disputed or was made up by
outsiders, say that in "care" too. The NOTE on a page, where there is one, is the lane's own caution: follow it.

For each page decide first whether it tells a STORY: someone wants or does something and something comes of it. A page that only
describes a god, a creature, a book or a belief, with no events, is dropped: give "keep": false and a short "why". A page about a
real historical person is kept only for a legend the text tells about them. Pages marked "up to N stories" hold several: give one
record for each distinct story the text tells well enough (at most N), each with its own "story" name and a letter added to the id
(id-a, id-b). All other pages give exactly one record, with the id unchanged.

For a kept story write:
- "story": what the story is usually called, as the text has it.
- "people": the people, nation or religion whose story the text says it is (for example a named nation), or null.
- "period": when it was first written down or told, only if the text says so, in a few words; else null.
- "summary": 60 to 110 words. What happens, start to end, with the names.
- "pilot": the story turned into the opening situation of a television series, as five short plain sentences. Stay inside what
  the text tells; this is the same story seen as a set-up, not a new one, and it stays in its own world and time.
    "who": the main person or people and what they are to each other.
    "where": the place and kind of world.
    "wants": what they want.
    "obstacle": what stands in the way.
    "repeats": what could happen again and again, episode after episode, in this situation.
- "opening": 30 to 40 words, one or two sentences, the way an encyclopaedia would begin describing that series after the words
  "The series follows": start straight with the person ("Someone, a ..., who ..."). No title, no praise, no themes explained.
- "masked": the same "who", "where", "wants", "obstacle", "repeats" and "opening" again, word for word, except that every name of
  a person, god or creature becomes "someone", every named place "somewhere", every named people, nation, family or order
  "a group", and every other name or culture-specific word (a named object, a title, a word left in its own language, the name of a
  rite or a kind of spirit) becomes "something" or, better, two or three plain English words for what it is ("a river spirit",
  "a ruler"). A reader of the masked text must not be able to tell which story or which culture it is from any single word.
  Ordinary words stay: king, god, underworld, fox, spear, monastery are fine; samurai, orisha, pharaoh, Olympus are not.
- "labels": your own judgement, as labels only:
    "booker": one of: {booker}.
    "thompson": one or two letters for the chapters of Thompson's motif index that the story's main motifs fall under: {thompson}.
    "journey": "yes", "partly" or "no": does it follow a departure, an ordeal in another world and a return?

Write a JSON list to the file you were told to write, one object per record, in page order, and nothing else in the file:
[ {{ "id": "", "keep": true, "story": "", "people": null, "period": null, "care": null, "summary": "",
    "pilot": {{ "who": "", "where": "", "wants": "", "obstacle": "", "repeats": "" }}, "opening": "",
    "masked": {{ "who": "", "where": "", "wants": "", "obstacle": "", "repeats": "", "opening": "" }},
    "labels": {{ "booker": "", "thompson": ["A"], "journey": "no" }} }},
  {{ "id": "", "keep": false, "why": "" }} ]
Read the pages yourself; do not use a script to write the records.
""".format(booker="; ".join(BOOKER), thompson="; ".join(f"{k} {v}" for k, v in THOMPSON.items()))


def page(x, C):
    c = C[x["tradition"]]; n = f" (up to {x['take']} stories)" if x["take"] > 1 else ""
    s = f"=== PAGE id: {x['id']}{n}\nTitle: {x['title']}\nTradition: {c['name']}\n" + (f"NOTE: {c['care']}\n" if c.get("care") else "")
    return s + (f"Short description: {x['short']}\n" if x["short"] else "") + f"Lead: {x['lead']}\n" + "".join(f"[{p['section']}] {p['text']}\n" for p in x["story"])


def load():
    return json.load(open(os.path.join(WORK, "extracts.json"))), json.load(open(os.path.join(HERE, "candidates.json")))["traditions"]


def batches(X, name, per=PER):
    # Dealt by a hash of the id, so each writer gets every tradition and no writer writes a whole tradition alone.
    X = sorted(X, key=lambda x: hashlib.sha1(("w" + x["id"]).encode()).hexdigest()); out, cur, n = [], [], 0
    for x in X:
        if n + x["take"] > per and cur: out.append(cur); cur, n = [], 0
        cur.append(x); n += x["take"]
    if cur: out.append(cur)
    return {f"{name}-{i + 1:02d}": b for i, b in enumerate(out)}


def write(second=False):
    X, C = load(); os.makedirs(os.path.join(WORK, "prompts"), exist_ok=True); os.makedirs(os.path.join(OUT, "asked"), exist_ok=True)
    if second:
        X = sorted((x for x in X if x["take"] == 1), key=lambda x: hashlib.sha1(("second" + x["id"]).encode()).hexdigest())[:SAMPLE]
    B = batches(X, "second" if second else "writer", 30 if second else PER)
    for k, b in B.items(): open(os.path.join(WORK, "prompts", k + ".md"), "w").write(RULES + "\n" + "\n".join(page(x, C) for x in b))
    open(os.path.join(OUT, "asked", "writer.md"), "w").write(RULES + "\n(The pages followed here: the lead and story sections of each Wikipedia article, cut to about 700 words. They are not kept in the repository.)\n")
    json.dump({k: [x["id"] for x in b] for k, b in B.items()}, open(os.path.join(OUT, "asked", ("second" if second else "writer") + "-key.json"), "w"), indent=0)
    print(len(B), "prompts,", sum(len(b) for b in B.values()), "pages")


MASKS = re.compile(r"\b(someone|somewhere|something|a group)\b", re.I)


def record(x, a, c, by):
    url = "https://en.wikipedia.org/wiki/" + x["title"].replace(" ", "_"); old = f"https://en.wikipedia.org/w/index.php?oldid={x['revid']}"
    codes = []
    for q in x["atu"] + x["motifs"]:
        for code in q["codes"]:
            if not any(z["system"] == q["system"] and z["code"] == code for z in codes): codes.append(dict(system=q["system"], code=code, stated=q["stated"], where=q["where"], source=old))
    j = lambda t: dict(tag="judged", by=by, reason=t)
    return {
        "id": a["id"], "title": a.get("story") or x["title"], "tradition": x["tradition"], "tradition_name": c["name"], "region": c["region"], "people": a.get("people"), "period": a.get("period"),
        "standing": c["standing"], "care": " ".join(t for t in (c.get("care"), a.get("care")) if t) or None,
        "wikipedia_url": url, "page": dict(title=x["title"], url=old, revid=x["revid"], revised=x["revised"], fetched=TODAY, dump=DUMP),
        "licence": "Source page: CC BY-SA 4.0, by the contributors to the Wikipedia page listed. No wording of the page is kept here.",
        "summary": a["summary"], "codes": codes if x["take"] == 1 else [],
        "labels": a.get("labels") or {},
        "pilot": dict(named={**a["pilot"], "opening": a["opening"]}, masked=a["masked"]),
        "evidence": {
            "page": dict(tag="fact", source=old, date=TODAY, reason="The source of every field tagged fact."),
            "title": dict(tag="fact"), "wikipedia_url": dict(tag="fact"), "tradition": j("The lane's grouping of the page, see scripts/myths/candidates.json."), "tradition_name": j("As tradition."), "region": j("As tradition."),
            "people": j("Read off the page text by the writer; null when the text names none."), "period": j("Only when the page text states it."),
            "standing": j("The lane's note on whether the tradition is living; a caution, not a finding."), "care": j("The lane's caution for the tradition, plus what the writer found the page to say about sacred or restricted material."),
            "licence": dict(tag="fact"), "summary": j("A writer's paraphrase of the page's lead and story sections, told to add nothing from elsewhere. Prompt: data/myths/asked/writer.md."),
            "codes": dict(tag="fact", reason="Tale-type and motif numbers the page itself states, each with the words that state it. A code Wikipedia gives is Wikipedia's claim about the index, not checked against the index." if x["take"] == 1 else "Left empty: the page holds several stories and its codes cannot be tied to one of them."),
            "labels": j("The writer's own sorting into Booker's seven plots, Thompson's chapters and a journey shape. Labels only."),
            "pilot": j("The story restated as the opening situation of a series, and again with names masked, by the same writer from the same text."),
        },
    }


def keep():
    X, C = load(); at = {}; import shutil
    # Two pages can share an id (Māui is told in Aotearoa and in Hawaiʻi, Coyote by several nations). The page holding several stories
    # owns the lettered ids, the page holding one owns the plain id and gets its tradition added, so no story is credited to another people.
    twice = {i for i, n in collections.Counter(x["id"] for x in X).items() if n > 1}
    for x in X: at[x["id"] + ("/many" if x["id"] in twice and x["take"] > 1 else "")] = x
    for d in {x["tradition"] for x in X}: shutil.rmtree(os.path.join(OUT, d), ignore_errors=True)
    dropped = json.load(open(os.path.join(WORK, "dropped-at-fetch.json"))); n = collections.Counter(); bad = []; seen = set()
    for f in sorted(os.listdir(os.path.join(WORK, "answers"))):
        if not f.startswith("writer-"): continue
        for a in json.load(open(os.path.join(WORK, "answers", f))):
            base = a["id"] if a["id"] in at else re.sub(r"-[a-h]$", "", a["id"]); x = at.get(base + "/many") if base != a["id"] and base in twice else at.get(base)
            if a["id"] in twice: a["id"] += "-" + x["tradition"]
            if not x or a["id"] in seen: bad.append((f, a.get("id"))); continue
            seen.add(a["id"])
            if not a.get("keep"): dropped.append(dict(tradition=x["tradition"], title=x["title"], reason="the writer found no story told on the page: " + str(a.get("why", "")))); continue
            m = a.get("masked") or {}
            if not all(a.get(k) for k in ("summary", "opening")) or not all(m.get(k) and a.get("pilot", {}).get(k) for k in ("who", "where", "wants", "obstacle", "repeats")) or not m.get("opening"): bad.append((f, a["id"], "incomplete")); continue
            d = os.path.join(OUT, x["tradition"]); os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, a["id"] + ".json"), "w") as o: json.dump(record(x, a, C[x["tradition"]], f"a language model, writer {f[:-5]}"), o, indent=2, ensure_ascii=False); o.write("\n")
            n[x["tradition"]] += 1
    for x in X:
        if not any(s == x["id"] or s.startswith(x["id"] + "-") for s in seen): bad.append(("no answer", x["id"]))
    with open(os.path.join(OUT, "_dropped.json"), "w") as o: json.dump(dict(evidence=dict(tag="calculated", method="scripts/myths/fetch.py and ask.py: titles tried and not kept, with the reason"), dropped=dropped), o, indent=1, ensure_ascii=False); o.write("\n")
    print(sum(n.values()), "records in", len(n), "traditions;", len(dropped), "dropped; problems:", bad[:20], len(bad)); print(dict(n))


if __name__ == "__main__":
    a = sys.argv[1:]; dict(write=write, second=lambda: write(True), keep=keep)[a[0]]()
