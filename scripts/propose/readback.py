"""Does the parent, and the twist, come through? With the twist lane's questions and models, in three steps:

  readback.py parents            the twist lane's parent finder and nearest shows, from the pitch alone (npm run twist)
  readback.py write <folder>     sheets for a fresh writer: parent and pitch side by side, names masked: what changed?
  readback.py sort <folder> <answers of write>   sheets for a fresh sorter: which move of the vocabulary is that sentence?
  readback.py keep <answers of write> <answers of sort>          data/proposals/readback.json

Writers and sorters are not told what was asked for. The batches without a twist, and those with a twist from another cell,
go through too, in one shuffled pile: they show how often the wanted move is read when it was not asked for.
Unlike the twist lane, the writer sees up to 110 words of each text, not 35: the longer pitches reach their change later.
"""
import collections, json, os, random, subprocess, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")); OUT = os.environ.get("PROPOSALS_DIR") or os.path.join(ROOT, "data", "proposals", "wide")
sys.path[:0] = [os.path.join(ROOT, "scripts", "twists")]
read = lambda f: json.load(open(os.path.join(OUT, f))); step = sys.argv[1]; PER = 50
P = [p for p in read("pitches.json")["pitches"] if p["parent"]]
def save(f, d): json.dump(d, open(os.path.join(OUT, f), "w"), indent=1, ensure_ascii=False)
def sheets(folder, name, rows, make):
    n = max(1, round(len(rows) / PER)); size = -(-len(rows) // n)
    for k in range(n):
        t = make(rows[k * size:(k + 1) * size]); d = os.path.join(folder, f"{name}-{k + 1}"); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "task.md"), "w").write(t); open(os.path.join(OUT, "prompts", f"{name}-{k + 1}.md"), "w").write(t)
    print(n, "sheets", len(rows), "rows")
def answers(folder, name):
    k = 1
    while os.path.exists(os.path.join(folder, f"{name}-{k}", "answer.json")): yield json.load(open(os.path.join(folder, f"{name}-{k}", "answer.json"))); k += 1

if step == "parents":
    with tempfile.TemporaryDirectory() as t:
        a, b = os.path.join(t, "in.json"), os.path.join(t, "out.json"); allp = read("pitches.json")["pitches"]
        json.dump([{"id": p["id"], "text": p["text"], "genres": [p["layers"]["genre"]]} for p in allp], open(a, "w"))
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "twists", "ask.py"), a, "--out", b], check=True, cwd=os.path.join(ROOT, "scripts", "twists"))
        r = json.load(open(b)); import numpy as np
        m = np.load(os.path.join(ROOT, "scripts", "twists", "model.npz")); S = 0      # how close real shows are to their own nearest, on the same scale
        for k in ("minilm", "bge-small", "mpnet"):
            V = m["V_" + k].astype(float); V = V - V.mean(0); V /= np.linalg.norm(V, axis=1, keepdims=True); S = S + V @ V.T / 3
        np.fill_diagonal(S, -1); own = S.max(1)
        save("found.json", {"pool": r["pool"], "real_nearest": {"median": round(float(np.median(own)), 3), "p95": round(float(np.quantile(own, .95)), 3)}, "found": {x["id"]: {"parents": x["parents"], "nearest": x["nearest"]} for x in r["asked"]}})
elif step == "write":
    import pool, words
    from pool import roster
    raw = {}
    for base in ("roster", "pool"):
        for d, _, fs in os.walk(os.path.join(ROOT, "data", base)):
            for f in fs:
                if f.endswith(".json"):
                    x = json.load(open(os.path.join(d, f)))
                    if isinstance(x, dict) and x.get("premise_text"): raw.setdefault(x["id"], x)
    m = json.loads(str(__import__("numpy").load(os.path.join(ROOT, "scripts", "twists", "model.npz"))["meta"]))
    low = pool.mask.lower_counts([r["text"] for r in m["shows"]]); par = sorted({p["parent"] for p in P})
    A = dict(zip(par, roster.masked([raw[i]["premise_text"] for i in par], par, low, [raw[i]["title"] for i in par])))
    B = roster.masked([p["text"] for p in P], [p["id"] for p in P], low); cut = lambda t: " ".join(t.split()[:110])
    rows = [(p["id"], cut(A[p["parent"]]), cut(b)) for p, b in zip(P, B)]; random.Random(5).shuffle(rows)
    save("prompts/write-key.json", [r[0] for r in rows])
    sheets(sys.argv[2], "write", rows, lambda l: words.PROMPT.format(n=len(l), pairs="\n".join(f"p{i + 1:03d}\nA: {a}\nB: {b}\n" for i, (_, a, b) in enumerate(l))))
elif step == "sort":
    import coding
    got = [x for l in answers(sys.argv[3], "write") for x in l]; key = read("prompts/write-key.json"); assert len(got) == len(key), (len(got), len(key))
    v = [t for t in json.load(open(os.path.join(ROOT, "data/twists/vocabulary.json")))["twists"] if t["id"] != "unlisted"]
    book = "\n".join(f"- {t['id']}: {t['name']}. {t['description']}" for t in v)
    sheets(sys.argv[2], "sort", [x["move"] for x in got], lambda l: coding.SORT.format(n=len(l), book=book, rows="\n".join(f"{i + 1}. {m}" for i, m in enumerate(l))))
elif step == "keep":
    got = [x for l in answers(sys.argv[2], "write") for x in l]; key = read("prompts/write-key.json")
    sort = [l[str(i + 1)] for l in answers(sys.argv[3], "sort") for i in range(len(l))]; assert len(got) == len(sort) == len(key)
    out = {i: {"twist": None if s in ("none", "unlisted") else s, "move": g["move"], "sentence": g["twist"], "keeps": g["keeps"]} for i, g, s in zip(key, got, sort)}
    by = collections.defaultdict(list)
    for p in P:
        r = out[p["id"]]["twist"]; by[p["arm"]].append((r == p["twist"] if p["twist"] else None, r == p["aimed_twist"]))
    rep = {a: {"n": len(l), "read_as_given": sum(bool(x) for x, _ in l) if l[0][0] is not None else None, "read_as_the_cell": sum(y for _, y in l)} for a, l in by.items()}
    save("readback.json", {"arms": rep, "read": out, "evidence": {"tag": "judged", "by": "two fresh language models, one after the other", "reason": "One put the change from parent to pitch into words, the other sorted that sentence into the vocabulary. Neither knew what was asked for."}})
    print(json.dumps(rep, indent=1))
