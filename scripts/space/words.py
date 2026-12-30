"""The words each show's layer texts use, so that the browser can say what a handful of shows have in common.
-> public/data/space-words.json (vocabulary, share of shows using each word, per layer) and space-words-<layer>.bin (W numbers per show, 65535 = none).
Words used by fewer than 5 shows, by more than a quarter of them, or only by the sentence templates are left out; singular and plural count as one."""
import collections, json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "map")]
import axes as A, directions as D
PLAIN = set("""comedy drama dramas television story starts when main character characters question whether season seasons episode episodes each trouble comes from about asks tone series show shows their they them that this with have into while what more than must being other others where which only after before over does doing between both keep keeps still like will can could would should
often most some many much such then there these those very also around across against along among another because become becomes been behind belong comes cost costs even ever every find finds gets give gives goes hers hold holds just know known lets long look made make makes meet mostly need needs never next once people person part real really same seem seems side sort take takes tell tells them themselves thing things through time told toward turn turns under until upon used want wants well were whose without work works wrong year years your owes thinks single told light light-hearted serious mixes mixed sharp quiet warm drawn based life lives live living first last week weekly place group small large little different usual usually several someone somebody anyone everyone themselves matter matters means mean happen happens case cases kind man men woman women young old new own name named begin begins begun half three four five hour minute minutes runs running long further losing lose loses else left cannot""".split())
root = lambda w: w[:-1] if w.endswith("s") and not w.endswith(("ss", "us", "is")) and len(w) > 4 else w


def main():
    p, T = A.texts(); n = len(p); out = {}
    parts = lambda l: ["hook", "genre", "engine", "character_question", "theme"] if l == "whole" else ["engine", "character_question", "theme"] if l == "story" else [l]
    for l in D.LAYERS:
        said = [[root(w) for x in parts(l) for w in re.findall(r"[a-z]{4,}", T[s["id"]][x].lower()) if w not in PLAIN and root(w) not in PLAIN] for s in p]
        full = collections.defaultdict(collections.Counter)
        for s in p:
            for x in parts(l):
                for w in re.findall(r"[a-z]{4,}", T[s["id"]][x].lower()): full[root(w)][w] += 1
        df = collections.Counter(w for x in said for w in set(x)); keep = sorted((w for w in df if 5 <= df[w] <= n / 4), key=lambda w: -df[w]); at = {w: i for i, w in enumerate(keep)}; W = 32 if l == "whole" else 20 if l == "story" else 12
        M = np.full((n, W), 65535, "<u2")
        for i, x in enumerate(said):
            c = sorted({at[w] for w in x if w in at})[:W]; M[i, :len(c)] = c
        M.tofile(os.path.join(D.D, f"space-words-{l}.bin")); out[l] = dict(per=W, words=[full[w].most_common(1)[0][0] for w in keep], share=[round(df[w] / n, 4) for w in keep]); print(l, len(keep), "words;", np.mean((M < 65535).sum(1)).round(1), "a show")
    json.dump(dict(order=D.prints()["order"], layers=out), open(os.path.join(D.D, "space-words.json"), "w"), separators=(",", ":"))


if __name__ == "__main__": main()
