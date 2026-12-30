"""Motif families and lenses for every story.   tags.py lenses | ask | keep
lenses.json: the schemes, who proposed them, and the main objection the page read gives. A lens is one scholar's reading, not a fact."""
import collections, glob, hashlib, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fetch, layers
WORK, OUT = fetch.WORK, layers.OUT; load = lambda f: json.load(open(f)); PER = 56
STAGES = ["call", "refusal", "supernatural aid", "first threshold", "belly of the whale", "road of trials", "meeting with the goddess", "temptation", "atonement", "apotheosis", "boon", "refusal of the return", "magic flight", "rescue from without", "return threshold", "master of two worlds", "freedom to live"]
INDO = {"greek", "roman", "norse", "anatolian-levantine", "hindu", "celtic", "arthurian", "european-medieval", "slavic", "persian", "finnic-baltic-uralic", "caucasian"}     # where Dumézil's scheme claims to apply; Finnic, Hungarian, Hurrian, Ugaritic and Georgian stories inside these are for the reader to leave out


def lenses():
    P = load(os.path.join(WORK, "comparative.json")); t = P["Rank–Raglan mythotype"]["text"]; g = [re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", re.sub(r"<ref.*?(?:/>|</ref>)", "", l[1:])).strip() for l in t.split("===Raglan===")[1].split("\n") if l.startswith("#")][:22]
    assert len(g) == 22, g; pr = [m for m in re.findall(r"\n ?([A-Z][A-Za-z,' /-]{3,40}?) [–-] ", fetch.clean(fetch.mw.parse(P["Vladimir Propp"]["text"])))][:31]; assert pr[0] == "Absentation" and pr[-1] == "Wedding", pr
    s = lambda k: f"https://en.wikipedia.org/w/index.php?oldid={P[k]['revid']}"
    L = [dict(id="monomyth", name="The hero's journey", who="Joseph Campbell, 1949", used="scored", says="Stories of heroes share one path: called away, tried in another world, home again changed.", objection="Folklorists dismiss it as unscholarly: the examples were picked to fit.", source=s("Hero's journey"), parts=STAGES),
         dict(id="raglan", name="The hero pattern", who="Otto Rank, 1909; Lord Raglan, 1936", used="scored", says="Heroes' lives in many traditions tick the same list, from a royal birth in danger to a lonely death.", objection="It favours royal men, its items are vague and overlap, and it was built on Freud and on theories of ritual that are themselves disputed.", source=s("Rank–Raglan mythotype"), parts=g),
         dict(id="propp", name="Functions of the tale", who="Vladimir Propp, 1928", used="scored", says="Russian wonder tales are built from 31 actions that always come in the same order.", objection="Criticised as too formal: it leaves out what a tale means and who tells it. It was made for Russian wonder tales only.", source=s("Vladimir Propp"), parts=pr),
         dict(id="dumezil", name="Three functions", who="Georges Dumézil", used="scored for stories from Indo-European-speaking traditions only", says="Indo-European myth sorts gods and heroes by sovereignty, force and fertility.", objection="Critics say he blurred the three, and that such divisions occur outside Indo-European societies too.", source=s("Trifunctional hypothesis"), parts=["sovereignty", "force", "fertility and plenty"]),
         dict(id="booker", name="Seven basic plots", who="Christopher Booker, 2004", used="scored in the first pass (labels.booker)", says="All stories follow seven plots.", objection="Reviewers found him too rigid in fitting works to the types.", source=s("The Seven Basic Plots"), parts=["overcoming the monster", "rags to riches", "the quest", "voyage and return", "comedy", "tragedy", "rebirth"]),
         dict(id="atu", name="Tale types", who="Antti Aarne, 1910; Stith Thompson, 1928 and 1961; Hans-Jörg Uther, 2004", used="only where a page states the number", says="Folk tales can be filed under numbered types.", objection="It covers Europe and its neighbours far better than the rest of the world, and leaves things out as obscene.", source=s("Aarne–Thompson–Uther Index"), parts=None),
         dict(id="frazer", name="The dying king", who="James George Frazer, 1890", used="not scored", says="Behind many myths lies a sacred king killed so that the land may live.", objection="Now largely rejected by scholars; called Victorian guesswork.", source=s("The Golden Bough"), parts=None),
         dict(id="mueller", name="Solar mythology", who="Max Müller, 19th century", used="not scored", says="Myths began as words for the sun and the sky that were later misunderstood.", objection="The page read gives no objection to this theory in so many words; it is recorded here as not checked.", source=s("Max Müller"), parts=None),
         dict(id="levi-strauss", name="Structure of myth", who="Claude Lévi-Strauss, 1955", used="not scored", says="Myths think in opposites (raw and cooked, life and death) and try to bridge them.", objection="Not checked: the page read holds no short statement of the objection.", source=s("Claude Lévi-Strauss"), parts=None),
         dict(id="eliade", name="Eternal return", who="Mircea Eliade, 1949", used="not scored", says="Telling a myth takes people back to the time when the world was made.", objection="Not checked for the theory itself; the page read dwells on his far-right past.", source=s("Mircea Eliade"), parts=None),
         dict(id="witzel", name="Laurasian mythology", who="Michael Witzel, 2012", used="not scored", says="Myths from Eurasia and the Americas share one old storyline, from creation to the end of the world.", objection="Received both high praise and scholarly criticism; the page read does not say what the criticism is.", source=s("Michael Witzel"), parts=None),
         dict(id="ritual", name="Myth and ritual", who="the Cambridge Ritualists, early 20th century", used="not scored", says="Myths are the words that went with rites.", objection="Disputed: many scholars hold that neither came from the other.", source=s("Myth and ritual"), parts=None)]
    json.dump(dict(evidence=dict(tag="fact", reason="Who, what and the objection are from the page linked, in our own words. Which story shows which part is judged, by a model."), lenses=L), open(os.path.join(OUT, "lenses.json"), "w"), indent=1, ensure_ascii=False); print(len(L), "lenses")


ASK = """You are indexing old stories from many traditions, for comparison. You get {n} short retellings. Read each one and judge only from its text; do
not add what you know of the story from elsewhere. Do not use a script to choose.

For each story give:
- "families": the motif families below that the story really has, as {{ "id": strength }}: 2 if the story is built on it, 1 if it has it as one clear
  part. Usually 1 to 3 families, at most 5. None is a good answer: do not stretch. Read the descriptions, not only the names.
- "monomyth": the numbers of Campbell's stages that the text plainly shows, only if someone leaves home and is tested; else [].
- "raglan": the numbers of Lord Raglan's traits that the text plainly states of the main person; [] if it does not tell a life.
- "propp": the numbers of Propp's functions that the text plainly shows, only for tales of the wonder-tale kind (a lack or a villain, a helper or a
  test, an outcome); else [].
- "dumezil": for stories of Indo-European-speaking peoples only: 1 if the story turns on sovereignty, law or the sacred, 2 on force and war, 3 on
  fertility, wealth and plenty; else null.
- "gist": at most 9 plain words for what the story is about, with no names ("a wife outwits the death god").

MOTIF FAMILIES
{fam}

CAMPBELL'S STAGES: {st}
RAGLAN'S TRAITS: {ra}
PROPP'S FUNCTIONS: {pr}

Write a JSON list with exactly {n} objects, in order, to the file you were told to write, compact, one object per line:
[ {{ "n": 1, "families": {{ "trickster": 2 }}, "monomyth": [1, 4, 6], "raglan": [], "propp": [8, 14], "dumezil": null, "gist": "" }} ]

STORIES
{body}
"""
num = lambda l: "; ".join(f"{i + 1} {x}" for i, x in enumerate(l))


def ask():
    F = load(os.path.join(HERE, "families.json"))["families"]; S = load(os.path.join(WORK, "stated.json"))["families"]; L = {l["id"]: l for l in load(os.path.join(OUT, "lenses.json"))["lenses"]}; M = sorted(layers.myths(), key=lambda m: hashlib.sha1(("tag" + m["id"]).encode()).hexdigest()); n = max(1, round(len(M) / PER)); K = {}
    fam = "\n".join(f"- {i}: {name}. {S[i]['description']}" for i, name, _ in F)
    for b in range(n):
        p = M[b::n]; k = f"tags-{b + 1}"; K[k] = [m["id"] for m in p]; t = ASK.format(n=len(p), fam=fam, st=num(STAGES), ra=num(L["raglan"]["parts"]), pr=num(L["propp"]["parts"]), body="\n".join(f"{j + 1}. ({m['tradition_name']}) {m['summary']}" for j, m in enumerate(p))); open(os.path.join(OUT, "asked", k + ".md"), "w").write(t); print(k, len(p), len(t.split()))
    json.dump(K, open(os.path.join(OUT, "asked", "tags-key.json"), "w"), indent=0)


def keep():
    K = load(os.path.join(OUT, "asked", "tags-key.json")); F = {f[0] for f in load(os.path.join(HERE, "families.json"))["families"]}; M = {m["id"]: m for m in layers.myths()}; out, bad = {}, []; ok = lambda l, n: sorted({x for x in l or [] if isinstance(x, int) and 1 <= x <= n})
    for k, ids in K.items():
        A = {x["n"]: x for x in load(os.path.join(WORK, "answers", k + ".json"))}
        for j, i in enumerate(ids):
            x = A.get(j + 1)
            if not x: bad.append((k, i)); continue
            bad += [(i, f) for f in x["families"] if f not in F]; out[i] = dict(families={f: min(2, max(1, int(v))) for f, v in x["families"].items() if f in F}, monomyth=ok(x["monomyth"], 17), raglan=ok(x["raglan"], 22), propp=ok(x["propp"], 31), dumezil=x["dumezil"] if x["dumezil"] in (1, 2, 3) and M[i]["tradition"] in INDO else None, gist=x["gist"].strip())
    json.dump(dict(evidence=dict(tag="judged", by="Claude Sonnet", reason="Read from this lane's own summary of each story; prompts in asked/tags-*.md. The lenses are scholars' disputed schemes, see lenses.json."), myths=dict(sorted(out.items()))), open(os.path.join(OUT, "tags.json"), "w"), indent=0, ensure_ascii=False)
    c = collections.Counter(f for x in out.values() for f in x["families"]); print(len(out), "stories; problems", bad[:8], len(bad)); print("none:", sum(not x["families"] for x in out.values())); print(c.most_common()); print("empty families", sorted(F - set(c)))


if __name__ == "__main__": dict(lenses=lenses, ask=ask, keep=keep)[sys.argv[1]]()
