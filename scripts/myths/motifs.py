"""The comparative backbone: motif families and stated parallels.

  motifs.py ask      prompts from families.json, comparative pages and mentions.json (they quote Wikipedia: work folder only)
  motifs.py keep     answers -> work/stated.json (family members and pairs a source states), checked back to the numbered sentence
"""
import collections, glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fetch, layers, mwparserfromhell as mw
WORK = fetch.WORK; OUT = layers.OUT; PR, AN = os.path.join(WORK, "prompts"), os.path.join(WORK, "answers"); load = lambda f: json.load(open(f))
COMPARE = re.compile(r"similar|parallel|compar|cognate|resembl|version|variant|equivalent|counterpart|reminiscent|correspond|analog|like the|same (?:motif|story|tale|theme)|related to|derive|echo|akin|identif|influenc|motif", re.I)

FAM = """You are helping to build a comparative index of old stories. Below are families of stories that scholars have found in many traditions.
For each family you get the opening of the encyclopaedia pages about it, and numbered sentences from those pages in which one or more of the
stories we hold is named. The ids of the stories named stand in brackets after each sentence.

For each family write:
- "description": two plain sentences, at most 45 words together: what happens in such stories, and what they turn on. No names of gods, no
  jargon, no claim that all these stories have one origin. In your own words.
- "members": the ids of the stories that a numbered sentence itself says belong to this family or have this motif, each with the number of that
  sentence. Leave out stories that are only mentioned in passing, compared for some other reason, or named with doubt or denial. If an id is
  one of several stories from one page, choose only the ones the sentence is about; you see their titles in the list at the end.
Work only from the text. Do not add members you know of from elsewhere.

Write a JSON list to the file you were told to write, one object per family, in order:
[ {{ "family": "great-flood", "description": "", "members": [ {{ "id": "", "sentence": 12 }} ] }} ]

{body}

Stories we hold that share a page: {shared}
"""
PAIR = """Each numbered line is a sentence from an encyclopaedia page about one old story or motif (named in brackets at the start, with the ids of our
stories from that page), and after the sentence the ids of other stories we hold that it names.

Find the lines where the sentence itself says that two of our stories from DIFFERENT traditions are parallels: versions of one story, sharing a plot or a
motif, derived one from the other, or the same figure. For each, write:
- "a", "b": the two ids. If a page holds several of our stories, choose the one the sentence is about; leave the line out if you cannot tell.
- "sentence": the line number.
- "says": in at most 14 plain words of your own, what they share ("a man warned to build a boat before a flood").
- "how": "same story" (called versions, variants or derived), "shared motif" (one element or scene), or "same figure" (only the persons are compared).
Leave out lines that name two stories without comparing them, that deny the likeness, or that compare names, dates, paintings, books or places.
Work only from the sentences. Write a JSON list to the file you were told to write:
[ {{ "a": "", "b": "", "sentence": 3, "says": "", "how": "shared motif" }} ]

{body}

Stories that share a page: {shared}
"""


def ask2():
    """The second round: only sentences that name a story added in the second pass, or stand on its page. All families in one sheet."""
    D = load(os.path.join(WORK, "mentions.json")); by = D["by"]; new = {x["title"] for x in load(os.path.join(WORK, "extracts-2.json")) if not x.get("book")} & set(by); M = {m["id"]: m for m in layers.myths()}; F = load(os.path.join(HERE, "families.json"))["families"]; S = load(os.path.join(WORK, "stated.json"))["families"]; tr = {m["page"]["title"]: m["tradition"] for m in M.values()}
    tag = lambda r: ", ".join(i for g in r["pages"] for i in by[g]); K = load(os.path.join(WORK, "motif-key.json")); rows, n = K["rows"], 2000; rows = {k: v for k, v in rows.items() if int(k) < 2000}; T, U = [], []; pages = {p for f in F for p in f[2]} | {p["title"] for p in load(os.path.join(WORK, "comparative.json")).values() if p}
    for r in D["rows"]:
        if not (new & set(r["pages"]) or r["page"] in new): continue
        if r["page"] in pages and not r["about"]: n += 1; rows[str(n)] = r; T.append(f"{n}. [{r['page']}] {r['text']} ({tag(r)})")
        if (r["about"] and COMPARE.search(r["text"]) and any(tr[g] != tr[r["page"]] for g in r["pages"])) or (not r["about"] and len({tr[g] for g in r["pages"]}) > 1): n += 1; rows[str(n)] = r; U.append(f"{n}. [{r['page']}{': ' + ', '.join(r['about']) if r['about'] else ''}] {r['text']} ({tag(r)})")
    shared = "; ".join(f"{i} = {M[i]['title']}" for t, ids in by.items() if len(ids) > 1 for i in ids); body = "\n".join(f"=== {i}: {name}. {S[i]['description']}" for i, name, _ in F) + "\n\nThe sentences, for all families together:\n" + "\n".join(T)
    open(os.path.join(PR, "motifs-6.md"), "w").write(FAM.format(body=body, shared=shared) + "\nThe descriptions are already written: leave \"description\" empty, and give only the families that get a member.\n"); open(os.path.join(PR, "parallels-3.md"), "w").write(PAIR.format(body="\n".join(U), shared=shared))
    K["rows"] = rows; K["batches"]["motifs-6"] = []; json.dump(K, open(os.path.join(WORK, "motif-key.json"), "w"), ensure_ascii=False); print(len(T), len(U))


def ask():
    D = load(os.path.join(WORK, "mentions.json")); by = D["by"]; F = load(os.path.join(HERE, "families.json"))["families"]; P = {k: v for k, v in load(os.path.join(WORK, "comparative.json")).items() if v}; M = {m["id"]: m for m in layers.myths()}; import lookup
    P |= {k: v for k, v in lookup.pages([p for f in F for p in f[2] if p not in P]).items() if v}; rows, n = {}, 0; per = 14
    shared = "; ".join(f"{i} = {M[i]['title']}" for t, ids in by.items() if len(ids) > 1 for i in ids); tag = lambda r: ", ".join(i for g in r["pages"] for i in by[g]); K = {}
    lead = lambda p: fetch.cut(fetch.clean(mw.parse(re.split(r"\n==[^=]", p["text"], maxsplit=1)[0])), 130)
    for b in range(0, len(F), per):
        T = []
        for fid, name, pages in F[b:b + per]:
            T.append(f"=== {fid}: {name}"); titles = {P[p]["title"] for p in pages if p in P}
            T += [f"[{P[p]['title']}] {lead(P[p])}" for p in pages if p in P]
            for r in [r for r in D["rows"] if r["page"] in titles][:45]: n += 1; rows[n] = r; T.append(f"{n}. {r['text']} ({tag(r)})")
        k = f"motifs-{b // per + 1}"; K[k] = [f[0] for f in F[b:b + per]]; open(os.path.join(PR, k + ".md"), "w").write(FAM.format(body="\n".join(T), shared=shared)); print(k, len(" ".join(T).split()))
    tr = {m["page"]["title"]: m["tradition"] for m in M.values()}; T = []
    for r in D["rows"]:
        if (r["about"] and COMPARE.search(r["text"]) and any(tr[g] != tr[r["page"]] for g in r["pages"])) or (not r["about"] and len({tr[g] for g in r["pages"]}) > 1):
            n += 1; rows[n] = r; T.append(f"{n}. [{r['page']}{': ' + ', '.join(r['about']) if r['about'] else ''}] {r['text']} ({tag(r)})")
    h = len(T) // 2; [open(os.path.join(PR, f"parallels-{i + 1}.md"), "w").write(PAIR.format(body="\n".join(x), shared=shared)) for i, x in enumerate((T[:h], T[h:]))]; print("parallels", len(T))
    os.makedirs(os.path.join(OUT, "asked"), exist_ok=True); open(os.path.join(OUT, "asked", "motifs.md"), "w").write(FAM.format(body="(pages and numbered sentences followed here; not kept in the repository)", shared="...") + "\n\n---\n\n" + PAIR.format(body="(numbered sentences followed here)", shared="..."))
    json.dump(dict(rows=rows, batches=K), open(os.path.join(WORK, "motif-key.json"), "w"), ensure_ascii=False)


def keep():
    K = load(os.path.join(WORK, "motif-key.json")); rows, by = K["rows"], load(os.path.join(WORK, "mentions.json"))["by"]; M = {m["id"]: m for m in layers.myths()}; fam, bad = {}, []; src = lambda r: dict(page=r["page"], source=f"https://en.wikipedia.org/w/index.php?oldid={r['revid']}")
    for k in K["batches"]:
        for f in load(os.path.join(AN, k + ".json")):
            ok = {}
            for m in f["members"]:
                r = rows.get(str(m["sentence"])); named = r and m["id"] in {i for g in r["pages"] for i in by[g]}
                if named: ok.setdefault(m["id"], src(r))
                else: bad.append((f["family"], m))
            if f["family"] in fam: fam[f["family"]]["members"] |= {i: v for i, v in ok.items() if i not in fam[f["family"]]["members"]}
            elif f["description"]: fam[f["family"]] = dict(description=f["description"], members=ok)
    pairs, seen = [], {}
    for n in [n for n in (1, 2, 3) if os.path.exists(os.path.join(AN, f"parallels-{n}.json"))]:
        for x in load(os.path.join(AN, f"parallels-{n}.json")):
            r = rows.get(str(x["sentence"])); have = r and {i for g in r["pages"] for i in by[g]} | set(r["about"] or [])
            if not r or x["a"] not in have or x["b"] not in have or x["a"] == x["b"] or M[x["a"]]["tradition"] == M[x["b"]]["tradition"]: bad.append(("pair", x)); continue
            if re.search(r"\b(?:both|each|all) (?:are |is |were )?(?:listed|given|named|cited|examples?|classed|counted)\b|listed as|as examples", x["says"]): bad.append(("only listed together", x)); continue
            key = tuple(sorted((x["a"], x["b"])))
            if key in seen:
                if x["how"] == "same story" != seen[key]["how"]: seen[key].update(how=x["how"], says=x["says"])       # the strongest thing any sentence says
                if src(r) not in seen[key]["sources"]: seen[key]["sources"].append(src(r))
                continue
            seen[key] = dict(a=key[0], b=key[1], says=x["says"], how=x["how"], sources=[src(r)]); pairs.append(seen[key])
    json.dump(dict(families=fam, pairs=pairs), open(os.path.join(WORK, "stated.json"), "w"), ensure_ascii=False, indent=1)
    print(len(fam), "families;", sum(len(f["members"]) for f in fam.values()), "stated members;", len(pairs), "pairs", collections.Counter(p["how"] for p in pairs), "; refused", len(bad), bad[:4]); print("no stated member:", [k for k, f in fam.items() if not f["members"]])
    for p in pairs[:14]: print(p["a"], "~", p["b"], "|", p["says"], "|", p["how"])


if __name__ == "__main__": dict(ask=ask, ask2=ask2, keep=keep)[sys.argv[1]]()
