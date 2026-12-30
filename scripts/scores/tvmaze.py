"""TVmaze's whole list of shows (CC BY-SA), page by page, about five minutes. -> .cache/tvmaze.json"""
import json, os, time, urllib.error, urllib.request
out, n = [], 0
while True:
    try: d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://api.tvmaze.com/shows?page={n}", headers={"User-Agent": "slate-explorer/0.1"}), timeout=60))
    except urllib.error.HTTPError as e:
        if e.code == 404: break
        if e.code == 429: time.sleep(10); continue
        raise
    out += [dict(id=s["id"], name=s["name"], premiered=s["premiered"], rating=(s["rating"] or {}).get("average"), imdb=(s["externals"] or {}).get("imdb")) for s in d]; n += 1; time.sleep(.55)
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache/tvmaze.json"), "w")); print(len(out), "shows")
