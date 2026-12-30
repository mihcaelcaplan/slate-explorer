"""The Wikipedia page of every show on the map, from the bulk dump, into the cache of scripts/pool/b/lookup.py. About an hour the first time."""
import json, os, re, sys, unicodedata, urllib.parse
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); sys.path.insert(0, os.path.join(ROOT, "scripts/pool/b"))
from lookup import pages
norm = lambda s: re.sub(r"^the ", "", re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", re.sub("['’]", "", s.lower().replace("&", "and"))).encode("ascii", "ignore").decode()).strip())
title = lambda u: urllib.parse.unquote(u.split("/wiki/")[1]).replace("_", " ")
if __name__ == "__main__":
    t = [title(s["id"]) for s in json.load(open(os.path.join(ROOT, "public/data/pool-shows.json")))["shows"]]
    for i in range(0, len(t), 200): print(i, sum(v is not None for v in pages(t[i:i + 200]).values()), flush=True)
