"""Pages of every parent and child in a stated show-to-show link -> .cache/facts.json (run, years, makers), then
data/lineage/pairs.json (ids, kinds and numbers only).

  scripts/embed/.venv/bin/python scripts/lineage/collect.py

Links come from two places: `lineage` in the pools, and Wikipedia's own list pages of remakes and spin-offs (lists.py).
A parent that no pool holds is read from its own page in the same dump, with the pools' own infobox parser."""
import json, os, re, sys
from shows import CACHE, OUT, LIMITED, UNSCRIPTED, eligible, links, load, year
import dump, lists
import parse_a as P
MAKERS = ("creator", "developer", "showrunner", "writer", "executive_producer", "producer")
title_of = lambda u: __import__("urllib.parse").parse.unquote(u.split("/wiki/")[1]).replace("_", " ")
url_of = lambda t: "https://en.wikipedia.org/wiki/" + t.replace(" ", "_")


def facts(p):
    """What the infobox of a page says about the show's run and its makers."""
    b = P.infobox(p["text"])
    if not b: return dict(url=url_of(p["title"]), box=False)
    f = lambda *k: next((b[x] for x in k if b.get(x, "").strip()), ""); first = [d for d in P.dates(f("first_aired", "released")) if d != "present"]; every = [d for i in ("", "1", "2", "3", "4", "5") for d in P.dates(b.get("last_aired" + i, ""))]
    lead = P.text_of(re.split(r"(?m)^==[^=]", P.strip_refs(P.no_comments(p["text"])), maxsplit=1)[0])[:1500]; sd = (re.search(r"\{\{\s*short description\s*\|([^{}|]*)", p["text"], re.I) or [0, ""])[1]
    words = " ".join([sd, P.text_of(b.get("genre", "")), lead[:400]]); clean = lambda s: re.sub(r"\s*\(.*?\)", "", s).strip().lower()
    return dict(url=url_of(p["title"]), box=True, title=P.text_of(b.get("name") or b.get("show_name") or p["title"]), networks=P.plain_items(f("network", "channel")), country=P.plain_items(b.get("country", "")), seasons=P.number(f("num_seasons", "num_series")), episodes=P.number(b.get("num_episodes", "")),
                start=min(map(year, first)) if first else None, end=None if "present" in every else max(map(year, every), default=None), running="present" in every, limited=bool(re.search(LIMITED, words, re.I)), unscripted=bool(re.search(UNSCRIPTED, words, re.I)),
                lead_makers=sorted({clean(x) for k in ("creator", "developer", "showrunner") for x in P.plain_items(b.get(k, "")) if len(x) < 60}), all_makers=sorted({clean(x) for k in MAKERS for x in P.plain_items(b.get(k, "")) if len(x) < 60}))


def main():
    S, T = load(); L = {(l["child"], l["parent"]): dict(l, source="pool") for l in links(S, T)}
    for c, p, kind, page in lists.found():
        c, p = url_of(c), url_of(p)
        if (c, p) not in L and (p, c) not in L and c != p: L[c, p] = dict(child=c, parent=p, kind=kind, source=page)
    path = os.path.join(CACHE, "facts.json"); os.makedirs(CACHE, exist_ok=True); F = json.load(open(path)) if os.path.exists(path) else {}
    # A listed child matters only when its run can be tested, that is when a pool holds it.
    # Lists often use an old page name, so a child is also read when its plain title is that of a pool show; its page then decides.
    plain = lambda s: re.sub(r"[^a-z0-9]", "", re.sub(r"\s*\(.*?\)", "", s).lower()); names = {plain(x["title"]) for x in S.values()} | {plain(title_of(u)) for u in S}
    L = {k: l for k, l in L.items() if l["source"] == "pool" or l["child"] in S or plain(title_of(l["child"])) in names}
    want = sorted({title_of(u) for k in L for u in k} - set(F)); print(len(L), "links,", len(want), "pages to read", flush=True)
    for i in range(0, len(want), 40):
        for t, p in dump.pages(want[i:i + 40]).items(): F[t] = facts(p) if p else None
        json.dump(F, open(path, "w"), ensure_ascii=False); print(i + 40, end=" ", flush=True)
    out = {}
    for (c, p), l in L.items():
        fc, fp = F.get(title_of(c)) or {}, F.get(title_of(p)) or {}; pu = fp.get("url") or p; ch = S.get(c) or S.get(fc.get("url")); pa = S.get(pu)
        if not ch or ch["url"] == pu: continue
        run = dict(seasons=(pa or {}).get("seasons") or fp.get("seasons"), episodes=(pa or {}).get("episodes") or fp.get("episodes"), start=(pa or {}).get("start") or fp.get("start"), end=(pa or {}).get("end") or fp.get("end"), running=bool((pa or fp).get("running")), limited=bool((pa or fp).get("limited")), unscripted=bool((pa or fp).get("unscripted")))
        share = lambda k: len(set(fc.get(k) or []) & set(fp.get(k) or [])) if fc.get(k) and fp.get(k) else None
        out.setdefault((ch["key"], pa["key"] if pa else pu), dict(child=ch["key"], parent=pa["key"] if pa else pu, kind=l["kind"], source=l["source"], parent_run=run, same_network=bool({n.lower() for n in ch["networks"]} & {n.lower() for n in (pa or fp).get("networks") or []}),
                   child_country=fc.get("country") or [], parent_country=fp.get("country") or [], shared_lead_makers=share("lead_makers"), shared_makers=share("all_makers")))
    os.makedirs(OUT, exist_ok=True); json.dump(dict(note="Ids, kinds and numbers. A parent without a pool id is named by its Wikipedia address.", evidence={"pairs": {"tag": "fact", "source": "https://dumps.wikimedia.org/enwiki/20261201/", "reason": "Each show's own page, or the list page in `source`; pool records carry the sentence that states the link."}}, pairs=sorted(out.values(), key=lambda x: (x["child"], x["parent"]))), open(os.path.join(OUT, "pairs.json"), "w"), indent=1, ensure_ascii=False)
    print("\n", len(out), "pairs written")


if __name__ == "__main__": main()
