"""Words for the ends of axes 4 to 12 of each layer (1 to 3 have theirs from scripts/map/axes.py, whose way of asking and testing this follows).
  names.py ask DIR    writes DIR/name-N.txt for a model to name, and DIR/key.json
  names.py test DIR   reads DIR/names-N.json, writes DIR/sort-N.txt (held-back shows, mixed, for a second model) and DIR-answers.json beside it
  names.py mark DIR   reads DIR/sorted-N.json, writes data/space/axis-names.json and axis-marks.json (run it on the same directions that ask used). Then run build.sh."""
import collections, json, os, random, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "map")]
import axes as A, directions as D
FAR, GIVE, HOLD, PARTS, WORDS = 48, 6, 6, 3, 8


def ask(d):
    os.makedirs(d, exist_ok=True); p, T = A.texts(); rank = D.load("map.json")["rank"]; key, sheets, rnd = {}, [], random.Random(7); have = D.load("space.json")["layers"]; at = 0; raw = np.fromfile(os.path.join(D.D, "space-directions.bin"), "<i2")
    for s in D.LAYERS:
        dims = have[s]["dims"]; U = raw[at:at + D.K * dims].reshape(D.K, dims) / 32767; at += D.K * dims; Z = D.vectors(s, len(p)) @ U.T; gone = set(D.load(f"map-{s}.json")["without"]); rows = [i for i in range(len(p)) if i not in gone]
        own = lambda i: T[p[i]["id"]][s] if s in T[p[i]["id"]] else " ".join(T[p[i]["id"]].values()); W = {i: {w for w in re.findall(r"[a-z]{4,}", own(i).lower())} | {g.lower() for g in p[i].get("genres") or []} for i in rows}
        for k in range(3, D.K):
            o = sorted(rows, key=lambda i: Z[i, k]); ends = dict(low=o[:FAR], high=o[-FAR:]); c = {e: collections.Counter(w for i in r for w in W[i]) for e, r in dict(low=o[:150], high=o[-150:]).items()}; name = f"{s}/{k}"; key[name] = {}; out = [f"## {name}"]
            for e, other in (("low", "high"), ("high", "low")):
                give = sorted(ends[e], key=lambda i: rank[i])[:GIVE]; tenth = o[:len(o) // 10] if e == "low" else o[-(len(o) // 10):]; hold = rnd.sample([i for i in tenth if i not in give], HOLD); key[name][e] = dict(shows=[p[i]["id"] for i in give], hold=[p[i]["id"] for i in hold])
                out += [f"{e.upper()} END, words more common here: " + ", ".join(f"{w} {c[e][w]} v {c[other][w]}" for w in sorted(c[e], key=lambda w: -(c[e][w] - c[other][w]))[:WORDS])] + [f"- {p[i]['title']}: {A.said(T[p[i]['id']], s, 16)}" for i in give]
            sheets.append("\n".join(out))
    json.dump(key, open(f"{d}/key.json", "w")); n = -(-len(sheets) // PARTS)
    for j in range(PARTS): open(f"{d}/name-{j + 1}.txt", "w").write("\n\n".join(sheets[j * n:(j + 1) * n]))
    print(len(sheets), "axes")


def mark(d):
    out = {}; key, N, order = json.load(open(f"{d}/key.json")), A.names(d), json.load(open(d.rstrip("/") + "-answers.json")); got = {k: v for j in range(PARTS) for k, v in json.load(open(f"{d}/sorted-{j + 1}.json")).items()}
    for a, w in N.items():
        want = order.get(a); g = list(got.get(a, "")); assert not want or len(g) == len(want), a; right = sum(x == y for x, y in zip(g, want)) if want else None
        out[a] = dict(clear=bool(want) and right / len(want) >= A.RIGHT, right=right, of=len(want) if want else None, **{e: dict(word=w[e] or None, shows=key[a][e]["shows"]) for e in ("low", "high")})
    p = D.load("pool-shows.json")["shows"]; pick = sorted(random.Random(5).sample(range(len(p)), 400)); raw = np.fromfile(os.path.join(D.D, "space-directions.bin"), "<i2"); start = 0; marks = {}      # where 400 shows lie on each named axis, to know it again
    for l, x in D.load("space.json")["layers"].items():
        U = raw[start:start + D.K * x["dims"]].reshape(D.K, -1) / 32767; start += D.K * x["dims"]; Z = D.vectors(l, len(p))[pick] @ U.T; gone = set(D.load(f"map-{l}.json")["without"]); marks |= {f"{l}/{k}": [None if i in gone else round(1000 * float(z)) for i, z in zip(pick, Z[:, k])] for k in range(3, D.K) if out.get(f"{l}/{k}", {}).get("clear")}
    os.makedirs(os.path.join(D.ROOT, "data/space"), exist_ok=True); json.dump(dict(note="Where 400 shows lay (thousandths) on each axis when its words were tested. directions.py gives an axis its words back only where these agree.", shows=[p[i]["id"] for i in pick], at=marks), open(os.path.join(D.ROOT, "data/space/axis-marks.json"), "w"), separators=(",", ":"))
    ev = dict(tag="judged", by="Claude Sonnet", reason=f"Words proposed from {GIVE} well-known shows far out at each end and the words more common there. Tested by a second model that saw only the words and {2 * HOLD} other shows from the outer tenths, mixed and without titles. Kept when it put at least {A.RIGHT:.0%} at their own end; guessing gives half.")
    os.makedirs(os.path.join(D.ROOT, "data/space"), exist_ok=True); json.dump(dict(evidence=ev, axes=out), open(os.path.join(D.ROOT, "data/space/axis-names.json"), "w"), ensure_ascii=False, indent=1); print(sum(x["clear"] for x in out.values()), "clear of", len(out))


A.PARTS = PARTS; A.HOLD = HOLD
if __name__ == "__main__": dict(ask=ask, test=A.test, mark=mark)[sys.argv[1]](sys.argv[2])
