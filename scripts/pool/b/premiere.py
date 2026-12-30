"""What Wikipedia said about a show on the eve of its premiere -> data/pool/_premiere/<id>.json

  python3 scripts/pool/b/premiere.py --sample    draws the sample from both pools (needs the dump cache and origin/lane/pool-a)
  python3 scripts/pool/b/premiere.py             asks Wikipedia for each page's last revision before the first release, into .cache only
  python3 scripts/pool/b/premiere.py --offline   writes the records from whatever is in .cache

Why: the opening of a long-running show may be worded differently after the fact. These texts were written before anybody knew.
Sample: first released 2005 to 2021 with an exact date, one season (and over) or three and more; no miniseries, animation or
children's shows. Within each network and period the two halves are the same size. The order is random, so a part of it is balanced too.
The API is asked one page at a time, at most one request every 7 seconds, and waits exactly as long as it says when it says so."""
import argparse, collections, glob, io, json, os, random, re, subprocess, sys, tarfile, time, urllib.error, urllib.parse, urllib.request
from datetime import date, timedelta
import parse as P
from build import ROOT, HERE, DUMP, LICENCE, CHANGES, split_title

OUT = os.path.join(ROOT, "data", "pool", "_premiere"); SAMPLE = os.path.join(HERE, "premiere_sample.json"); CACHE = os.path.join(HERE, ".cache", "premiere")
AGENT = "slate-explorer/0.1 (small non-commercial research script; one request at a time, cached)"; GAP = 7
PERIODS = [(2005, 2009), (2010, 2013), (2014, 2017), (2018, 2021)]


def pools():
    for f in glob.glob(os.path.join(ROOT, "data", "pool", "[a-z]*", "*.json")): yield json.load(open(f))
    t = subprocess.run(["git", "-C", ROOT, "archive", "origin/lane/pool-a", "data/pool"], capture_output=True, check=True).stdout; tf = tarfile.open(fileobj=io.BytesIO(t))
    for m in tf.getmembers():
        if m.name.endswith(".json") and not m.name.split("/")[2].startswith("_"):
            r = json.load(tf.extractfile(m))
            if isinstance(r, dict) and r.get("wikipedia_url"): yield r


def sample(target):
    seen, bins = set(), collections.defaultdict(lambda: {1: [], 3: []})
    for r in pools():
        u, s, fr = r["wikipedia_url"], r["seasons"], r["first_release"] or ""
        if u in seen or not s or len(fr) != 10 or not "2005" <= fr[:4] <= "2021" or r["animated"] or r["childrens"] or not r["opening_text"]: continue
        words = " ".join([r["format"] or "", r.get("short_description") or "", *r["genres"], *r["lineage_categories"], r["page"]["title"]])
        if re.search(r"mini-?series|limited series|serial\b|\b(?:\w+)-part\b", words, re.I) or s == 1 and (r["running"] or not r["last_release"]) or s == 2: continue
        seen.add(u); y = int(fr[:4]); p = next(i for i, (a, b) in enumerate(PERIODS) if a <= y <= b)
        bins[r["network"], p][1 if s == 1 else 3].append(dict(wikipedia_url=u, page=r["page"]["title"], pool_id=f"{r['network']}/{r['id']}", network=r["network"], first_release=fr, seasons=s))
    rng = random.Random(20261230); most = {k: min(len(v[1]), len(v[3])) for k, v in bins.items()}; cap = 1
    while sum(min(cap, m) for m in most.values()) * 2 < target and cap < max(most.values()): cap += 1
    pairs = []
    for k in sorted(bins):
        n = min(cap, most[k])
        if n: pairs += list(zip(rng.sample(sorted(bins[k][1], key=lambda x: x["wikipedia_url"]), n), rng.sample(sorted(bins[k][3], key=lambda x: x["wikipedia_url"]), n)))
    rng.shuffle(pairs); rows = [x for p in pairs for x in p]; want = {x["page"]: x for x in rows}
    for f in glob.glob(os.path.join(DUMP, "*.tv.jsonl")):
        for l in open(f):
            t = json.loads(l[:l.index(', "revid"')] + "}")
            if t["title"] in want: want[t["title"]]["pageid"] = t["pageid"]
    rows = [x for x in rows if "pageid" in x]
    with open(SAMPLE, "w") as h: h.write("[\n" + ",\n".join(json.dumps(x, ensure_ascii=False) for x in rows) + "\n]\n")
    C = collections.Counter; print(len(rows), "shows, cap per network and period", cap, C(1 if x["seasons"] == 1 else 3 for x in rows), C(x["network"] for x in rows).most_common())


_last = 0.0
def call(**params):
    global _last
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", "formatversion": 2, "maxlag": 5, **params})
    for n in range(60):
        time.sleep(max(0, _last + GAP - time.time())); _last = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as r: d = json.load(r)
            if (d.get("error") or {}).get("code") != "maxlag": return d
            wait = 10
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503): raise
            wait = max(3, int(e.headers.get("Retry-After") or 10)) + random.random() * 2
        except (urllib.error.URLError, TimeoutError, ConnectionError): wait = 15
        print(f"  told to wait {wait:.0f}s", flush=True); time.sleep(wait)
    raise SystemExit("Wikipedia keeps refusing. Stop here; do not work around it.")


def revision(x):
    """The last revision before the day of first release; failing that, the last within the week after it. None if the page is younger."""
    f = os.path.join(CACHE, f"{x['pageid']}.json")
    if os.path.exists(f): return json.load(open(f))
    ask = lambda start, **k: ((call(pageids=x["pageid"], prop="revisions", rvprop="ids|timestamp|content", rvslots="main", rvlimit=1, rvdir="older", rvstart=start, **k)["query"]["pages"][0]).get("revisions") or [None])[0]
    r, when = ask(x["first_release"] + "T00:00:00Z"), "before"
    if not r: r, when = ask((date.fromisoformat(x["first_release"]) + timedelta(days=7)).isoformat() + "T23:59:59Z"), "week after"
    got = dict(revid=r["revid"], timestamp=r["timestamp"], when=when, text=r["slots"]["main"].get("content", "")) if r else None
    os.makedirs(CACHE, exist_ok=True); json.dump(got, open(f, "w")); return got


def record(x, r):
    kind = "no page yet" if not r else "redirect" if re.match(r"\s*#redirect", r["text"], re.I) else "article"
    rec = dict(id=x["pool_id"].replace("/", "--"), wikipedia_url=x["wikipedia_url"], pool_id=x["pool_id"], first_release=x["first_release"], seasons=x["seasons"], page_then=kind, as_of_premiere=kind == "article",
               revision=dict(revid=r["revid"], date=r["timestamp"], when=r["when"], url=f"https://en.wikipedia.org/w/index.php?oldid={r['revid']}") if r else None)
    if kind == "article":
        text = P.no_comments(r["text"]); paras = P.lead(text); title = split_title(x["page"])[0]; sec = P.premise_section(text); lp = P.lead_premise(paras); parts, op = P.opening(paras, sec, title)
        prem, frm = ("\n\n".join(p.text for p in sec[1]), f"section: {sec[0]}") if sec[1] else (lp, "lead" if lp else None)
        rec.update(premise_text=prem, premise_from=frm, premise_words=len(prem.split()) if prem else 0, opening_text=op, opening_parts=[dict(source=p["source"], words=len(p["text"].split()), cut=p["cut"]) for p in parts],
                   opening_words=len(op.split()) if op else 0, opening_leaks=P.leaks(op), page_words=len(P.text_of(P.cut_blocks(text)).split()), licence=LICENCE, changes=CHANGES)
    rec["evidence"] = {"page": dict(tag="fact", source=rec["revision"]["url"] if r else x["wikipedia_url"], date=time.strftime("%Y-%m-%d"), reason="The text as it stood at that revision."),
                       **({"opening_text": dict(tag="fact"), "premise_text": dict(tag="fact")} if kind == "article" else {}), "seasons": dict(tag="fact", source=x["wikipedia_url"], reason="From the pool record, as the page stands in December 2026."),
                       "page_then": dict(tag="calculated", method="From the page's revision history. A page created later, or moved over from a draft, reads as 'no page yet'.")}
    return rec


def main():
    a = argparse.ArgumentParser(); a.add_argument("--sample", type=int, nargs="?", const=520); a.add_argument("--offline", action="store_true"); a = a.parse_args()
    if a.sample: return sample(a.sample)
    os.makedirs(OUT, exist_ok=True); rows = json.load(open(SAMPLE)); C = collections.Counter()
    for i, x in enumerate(rows):
        if a.offline and not os.path.exists(os.path.join(CACHE, f"{x['pageid']}.json")): continue
        r = revision(x)
        if not a.offline:
            if i % 20 == 19: print(i + 1, "of", len(rows), flush=True)
            continue
        rec = record(x, r); C[("1 season" if x["seasons"] == 1 else "3+", rec["page_then"], bool(rec.get("opening_text")))] += 1
        with open(os.path.join(OUT, rec["id"] + ".json"), "w") as h: h.write(json.dumps(rec, indent=2, ensure_ascii=False) + "\n")
    if a.offline: print("written", sum(C.values()), "of", len(rows), dict(C))


if __name__ == "__main__": main()
