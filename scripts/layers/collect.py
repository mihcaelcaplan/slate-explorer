"""Checks what a writer sent back and files it.  python scripts/layers/collect.py rows.json texts.json[,texts.json...] out.json "by whom"
Stops on a missing layer or a text over 60 words. A layer that names the title, a maker, a performer or a character is
emptied by hand or rewritten: this lists every capitalised word in the text that is not a place, a time or a people."""
import collections, json, re, sys
import source
LAYERS = ["hook", "genre", "engine", "character_question", "theme"]


def names_in(t, d):
    """names the story text holds that turned up in a layer text"""
    title = re.sub(r"\W+", " ", re.sub(r"\(.*?\)", "", d["title"])).strip(); hits = []
    if len(title.split()) > 1 and re.search(r"\b" + re.escape(title) + r"\b", re.sub(r"\W+", " ", t)): hits.append(title)
    for s in re.split(r"(?<=[.!?])\s+", t): hits += re.findall(r"(?<=[a-z,;:’'] )[A-Z][\w’'-]+(?: [A-Z][\w’'-]+)*", s)
    return hits


def main():
    rows, texts, out, by = json.load(open(sys.argv[1])), {x["n"]: x for f in sys.argv[2].split(",") for x in json.load(open(f))}, sys.argv[3], sys.argv[4]; R = source.records(); seen, shows, empty = collections.defaultdict(list), {}, collections.Counter()
    for r in (r for r in rows if r["n"] in texts):
        x = {l: re.sub(r"\s+", " ", texts[r["n"]][l]).strip() for l in LAYERS}; long = [l for l in LAYERS if len(x[l].split()) > 60]; assert not long, f"{r['n']} {long} over 60 words"
        for l in LAYERS:
            empty[l] += not x[l]
            for w in names_in(x[l], R[r["u"]]): seen[w].append(r["n"])
        shows[r["u"]] = x
    json.dump(dict(evidence=dict(tag="judged", by=by, reason="Written from the Wikipedia opening and premise and the genre labels only, title and credits withheld, by scripts/layers/BRIEF.md. Tone and theme are the writer's judgement. A layer the text says nothing about is empty."), shows=dict(sorted(shows.items()))), open(out, "w"), indent=1, ensure_ascii=False)
    print(len(shows), "shows; empty layers", dict(empty)); print("capitalised words to look over:", "; ".join(f"{w} {n}" for w, n in sorted(seen.items())))


if __name__ == "__main__": main()
