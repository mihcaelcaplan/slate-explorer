"""Add IMDb to the audience score of one built copy, for personal use:  python3 scripts/scores/private.py dist-N
IMDb's ratings may not be republished, so this changes only the build folder (git ignores it), never public/data."""
import json, os, sys
from pages import ROOT
HERE = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(sys.argv[1], "data/map-layers.json")
if os.path.realpath(F).startswith(os.path.realpath(f"{ROOT}/public")): sys.exit("not into public/: that folder is in git")
D = json.load(open(F)); a = D["layers"]["audience"]; I = json.load(open(f"{HERE}/.cache/imdb.json")); ids = [s["id"] for s in json.load(open(f"{ROOT}/public/data/pool-shows.json"))["shows"]]
imdb, maze = [I.get(u) for u in ids], a["parts"]["TVmaze"]; both = [[v for v in x if v is not None] for x in zip(imdb, maze)]
a["values"] = [round(sum(v) / len(v), 1) if v else None for v in both]; a["have"] = sum(map(bool, both)); a["parts"] = {"IMDb": imdb, "TVmaze": maze}
a["note"] = "viewers’ ratings on IMDb and TVmaze, times ten, averaged"; a["evidence"] = dict(tag="calculated", method="IMDb’s non-commercial files (personal use only) and TVmaze, scripts/scores/private.py.")
json.dump(D, open(F, "w"), ensure_ascii=False, separators=(",", ":")); print("audience", a["have"], "of", len(ids))
