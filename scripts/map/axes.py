"""Names for the ends of the map's PCA axes. The shows furthest out at each end give the words; other shows from the outer tenth at each end test them.
  axes.py ask DIR    writes DIR/name-N.txt (for a model to name) and keeps DIR/key.json
  axes.py test DIR   reads DIR/names-N.json, writes DIR/sort-N.txt: the held-back shows, mixed, to be put at one end or the other by a model that has not seen the lists
  axes.py mark DIR   reads DIR/sorted-N.json, writes data/layers/axis-names.json. An axis counts as clear when at least RIGHT of its held-back shows were put at their own end.
Then run build.py. Reads positions from public/data/map-<layer>.json. UMAP axes are never named."""
import collections, json, os, random, re, sys
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); load = lambda f: json.load(open(os.path.join(ROOT, f)))
SPACES = ["whole", "hook", "genre", "engine", "character_question", "theme", "story"]; FAR, GIVE, HOLD, RIGHT, PARTS = 48, 9, 6, 0.75, 2


def texts():
    import glob
    out, p = {}, load("public/data/pool-shows.json")["shows"]; by = {x["slug"]: x["id"] for x in p if x.get("slug")}
    for f in sorted(glob.glob(os.path.join(ROOT, "data/layers/*.json"))):
        d = json.load(open(f))
        if "shows" in d and "evidence" in d and isinstance(d["shows"], dict): out |= {u: t for u, t in d["shows"].items() if isinstance(t, dict) and (u not in out or sum(map(bool, t.values())) > sum(map(bool, out[u].values())))}
    for i in load("public/data/layouts.json")["shows"]: out[by[i]] = load(f"data/shows/{i}.json")["layer_texts"]
    return p, out


def said(t, space, n=24):
    cut = lambda x, n: " ".join(re.sub(r"^(The story starts when|Each episode|The main characters? (are|is)|It is an?|The question is|Trouble comes from) ", "", x.strip()).split()[:n])
    return " / ".join(cut(t[l], m) for l, m in (dict(whole=[("hook", 14), ("theme", 12)], story=[("engine", 13), ("character_question", 13)]).get(space) or [(space, n)]) if t[l].strip())


def ask(d):
    os.makedirs(d, exist_ok=True); p, T = texts(); rank = load("public/data/map.json")["rank"]; key, sheets, rnd = {}, [], random.Random(7)
    for s in SPACES:
        m = load(f"public/data/map-{s}.json"); gone = set(m["without"]); rows = [i for i in range(len(p)) if i not in gone]
        W = {i: {w for w in re.findall(r"[a-z]{4,}", (T[p[i]["id"]][s] if s in T[p[i]["id"]] else " ".join(T[p[i]["id"]].values())).lower())} | {g.lower() for g in p[i].get("genres") or []} for i in rows}
        for pic in ("refit3", "fixed3", "fixed2"):
            D = int(pic[-1]); P = np.array(m[pic]).reshape(-1, D)
            for k in range(D):
                o = sorted(rows, key=lambda i: P[i, k]); ends = dict(low=o[:FAR], high=o[-FAR:]); wide = dict(low=o[:150], high=o[-150:]); c = {e: collections.Counter(w for i in r for w in W[i]) for e, r in wide.items()}; name = f"{s}/{pic}/{k}"; key[name] = {}; out = [f"## {name}"]
                for e, other in (("low", "high"), ("high", "low")):
                    give = sorted(ends[e], key=lambda i: rank[i])[:GIVE]; tenth = o[:len(o) // 10] if e == "low" else o[-(len(o) // 10):]; hold = rnd.sample([i for i in tenth if i not in give], HOLD); key[name][e] = dict(shows=[p[i]["id"] for i in give], hold=[p[i]["id"] for i in hold])
                    words = sorted(c[e], key=lambda w: -(c[e][w] - c[other][w]))[:14]; out += [f"{e.upper()} END, words more common here: " + ", ".join(f"{w} {c[e][w]} v {c[other][w]}" for w in words)] + [f"- {p[i]['title']}: {said(T[p[i]['id']], s)}" for i in give]
                sheets.append("\n".join(out))
    json.dump(key, open(f"{d}/key.json", "w")); n = -(-len(sheets) // PARTS)
    for j in range(PARTS): open(f"{d}/name-{j + 1}.txt", "w").write("\n\n".join(sheets[j * n:(j + 1) * n]))
    print(len(sheets), "axes")


def names(d): return {k: v for j in range(PARTS) for k, v in json.load(open(f"{d}/names-{j + 1}.json")).items()}


def test(d):
    _, T = texts(); key = json.load(open(f"{d}/key.json")); N = names(d); assert set(N) == set(key), set(key) ^ set(N); rnd, sheets, order = random.Random(11), [], {}
    for a, w in N.items():
        if not (w["low"] and w["high"]): continue
        mixed = [(e, u) for e in ("low", "high") for u in key[a][e]["hold"]]; rnd.shuffle(mixed); order[a] = [e for e, _ in mixed]
        turn = rnd.random() < .5; one, two = (w["high"], w["low"]) if turn else (w["low"], w["high"]); order[a] = [("B" if e == "low" else "A") if turn else ("A" if e == "low" else "B") for e in order[a]]
        sheets.append(f"## {a}\nA = {one}   B = {two}\n" + "\n".join(f"{n + 1}. {said(T[u], a.split('/')[0])}" for n, (_, u) in enumerate(mixed)))
    json.dump(order, open(d.rstrip("/") + "-answers.json", "w")); n = -(-len(sheets) // PARTS)
    for j in range(PARTS): open(f"{d}/sort-{j + 1}.txt", "w").write("\n\n".join(sheets[j * n:(j + 1) * n]))
    print(len(sheets), "to sort")


def mark(d):
    key, N, order = json.load(open(f"{d}/key.json")), names(d), json.load(open(d.rstrip("/") + "-answers.json")); got = {k: v for j in range(PARTS) for k, v in json.load(open(f"{d}/sorted-{j + 1}.json")).items()}; out = {}
    for a, w in N.items():
        g = list(got.get(a, "")); right = sum(x == y for x, y in zip(g, order.get(a, []))) if a in order else None; assert a not in order or len(g) == len(order[a]), a
        out[a] = dict(clear=a in order and right / len(order[a]) >= RIGHT, right=right, of=len(order[a]) if a in order else None, **{e: dict(word=w[e] or None, shows=key[a][e]["shows"]) for e in ("low", "high")})
    ev = dict(tag="judged", by="Claude Sonnet", reason=f"Words proposed from the {GIVE} best-known of the {FAR} shows furthest out at each end and the words more common there than at the other end. Tested by a second model that saw only the words and {2 * HOLD} other shows drawn at random from the outer tenth at each end, mixed and without titles: right counts how many it put at their own end. Clear means at least {RIGHT:.0%}.")
    json.dump(dict(evidence=ev, axes=out), open(os.path.join(ROOT, "data/layers/axis-names.json"), "w"), ensure_ascii=False, indent=1)
    for a, x in out.items(): print(a, "|", x["low"]["word"], "-", x["high"]["word"], "|", x["right"], "" if x["clear"] else "NOT CLEAR")


if __name__ == "__main__": dict(ask=ask, test=test, mark=mark)[sys.argv[1]](sys.argv[2])
