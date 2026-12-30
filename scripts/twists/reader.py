"""The blind parent reader for any child and any list of candidates (shows, myths, anything written like a premise).

  npm run twists -- reader ask items.json out-folder      -> out-folder/reader-01.md ... and out-folder/key.json
  (give each .md file to a fresh language model that sees nothing else; save its JSON as out-folder/reader-01.json ...)
  npm run twists -- reader keep out-folder [--by "which model"]   -> out-folder/read.json

items.json: [ { "id": "x", "text": "...", "candidates": [ { "id": "y", "text": "...", "kind"?: "myth" }, ... ] } ], 2 to 20 candidates each.
Child and candidates get the same treatment as every show here: names, brands and production facts out, cast lists out, first 35
words. `--as-is` leaves texts alone if they are masked already; then make sure both kinds look alike, or the reader sorts by style.
Candidates are shuffled, never in the order given. To shortlist shows for a new text first: npm run -s twist -- (`parents`, `nearest`).
Report how often the right kind would be picked by chance (`by_kind_chance` in read.json): a longer kind list wins more often.
"""
import collections, json, os, sys
import numpy as np
import pick, pool
from pool import roster


def clean(texts, ids):
    return [roster.opening(pool.telling(m), pool.WORDS) for m in roster.masked(texts, ids)]


def ask(src, out, asis=False, per=60):
    X = json.load(open(src)); os.makedirs(out, exist_ok=True); flat = {}
    for x in X:
        if not 2 <= len(x["candidates"]) <= 20: sys.exit(f"{x['id']}: 2 to 20 candidates, please")
        for q in (x, *x["candidates"]): flat.setdefault((q["id"], q["text"]), None)
    keys = list(flat); done = [k[1] for k in keys] if asis else clean([k[1] for k in keys], [k[0] for k in keys]); T = dict(zip(keys, done)); key = {}; rng = np.random.default_rng(17); short = [k[0] for k, t in T.items() if len(t.split()) < roster.SHORT]
    order = [X[i] for i in rng.permutation(len(X))]
    for b, part in enumerate(np.array_split(np.arange(len(X)), max(1, round(len(X) / per)))):
        name, t = f"reader-{b + 1:02d}", []
        for j, i in enumerate(part):
            x = order[i]; L = [x["candidates"][q] for q in rng.permutation(len(x["candidates"]))]; s = f"s{j + 1:03d}"
            t.append(f"{s}\nB: {T[(x['id'], x['text'])]}\n" + "\n".join(f"{q + 1}. {T[(p['id'], p['text'])]}" for q, p in enumerate(L)) + "\n"); key.setdefault(name, []).append(dict(show=s, child=x["id"], list=[dict(id=p["id"], kind=p.get("kind")) for p in L]))
        k = {len(r["list"]) for r in key[name]}; body = pick.PROMPT.format(n=len(part), k=k.pop() if len(k) == 1 else "several", shows="\n".join(t))
        body = body.replace("each with several earlier shows (1 to several)", "each with several earlier ones, numbered from 1").replace("television shows (B)", "television shows (B)")
        open(os.path.join(out, name + ".md"), "w").write(body)
    json.dump(key, open(os.path.join(out, "key.json"), "w"), indent=1); print(len(X), "children in", len(key), "files;", len(short), "texts too short after masking to judge:", short[:10])


def keep(out, by):
    got, bad = [], []
    for name, rows in json.load(open(os.path.join(out, "key.json"))).items():
        f = os.path.join(out, name + ".json")
        if not os.path.exists(f): bad.append(name + ": no answer"); continue
        A = {x["show"]: x for x in json.load(open(f))}
        for r in rows:
            x, n = A.get(r["show"]), len(r["list"])
            if not x or not all(isinstance(x.get(q), int) and 1 <= x[q] <= n for q in ("best", "second")): bad.append(name + " " + r["show"]); continue
            c = collections.Counter(p["kind"] for p in r["list"]); got.append(dict(child=r["child"], best=r["list"][x["best"] - 1], second=r["list"][x["second"] - 1], fit=x.get("fit"), by_kind_chance={str(k): round(v / n, 3) for k, v in c.items()}))
    json.dump(dict(evidence=dict(tag="judged", by=by, reason="Chosen from shuffled, masked texts alone."), read=got), open(os.path.join(out, "read.json"), "w"), indent=1, ensure_ascii=False); print(len(got), "read; problems", bad[:8])


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "--as-is"]; by = "a language model"
    if "--by" in a: i = a.index("--by"); by = a[i + 1]; a = a[:i] + a[i + 2:]
    ask(a[1], a[2], "--as-is" in sys.argv) if a and a[0] == "ask" and len(a) == 3 else keep(a[1], by) if a and a[0] == "keep" and len(a) == 2 else sys.exit(__doc__)
