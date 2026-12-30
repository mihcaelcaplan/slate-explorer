"""Pilots the open copy lacks, one each, through the official OpenSubtitles API -> data/pilots/subtitles_api.json (counts only)

  python3 scripts/pilots/opensubtitles.py --hbo-roster DIR [--downloads 19]

The environment adds the Api-Key and Authorization headers on the way out; this script never holds them. The daily
allowance is read from the API and never exceeded. Order: the 24 core shows, then the roster, cancelled shows first and
the two studios in turn. Anything already in the cache costs nothing.
"""
import argparse, glob, hashlib, itertools, json, os, re, time, urllib.error, urllib.parse, urllib.request
from subtitles import C, D, O, clean, matched
API = "https://api.opensubtitles.com/api/v1/"; UA = {"User-Agent": "slate-explorer v0.1", "Accept": "application/json"}; RAW = os.path.join(C, "subtitles_api")


def call(path, body=None):
    time.sleep(1.1)
    r = urllib.request.Request(API + path, headers={**UA, **({"Content-Type": "application/json"} if body else {})}, data=json.dumps(body).encode() if body else None)
    return json.load(urllib.request.urlopen(r, timeout=40))


def srt(t):
    out = []
    for b in re.split(r"\n\s*\n", t.replace("\r", "").lstrip("\ufeff")):
        m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)[^\n]*\n(.*)", b, re.S)
        if not m: continue
        x = clean(m[9].replace("\n", " ")); s = lambda i: int(m[i]) * 3600 + int(m[i + 1]) * 60 + int(m[i + 2])
        if x: out.append((s(1), s(5), x))
    return out


def main():
    a = argparse.ArgumentParser(); a.add_argument("--hbo-roster", default=os.path.join(D, "roster", "hbo")); a.add_argument("--downloads", type=int, default=999); a = a.parse_args(); os.makedirs(RAW, exist_ok=True)
    S, series, _, _ = matched(a.hbo_roster); imdb = {v: k for k, v in series.items()}; have = {x["show"] for x in json.load(open(os.path.join(O, "subtitles.json")))["episodes"] if x["pilot"] and x["usable"]}
    core = {os.path.basename(f)[:-5] for f in glob.glob(os.path.join(D, "shows", "*.json"))}; todo = [i for i in S if i not in have and i in imdb]
    rank = {"cancelled": 0, "ended": 1, "running": 2, "limited": 3}; rest = [sorted((i for i in todo if i not in core and not S[i]["non_english"] and S[i]["studio"].startswith(s)), key=lambda i: (rank[S[i]["status_kind"]], -S[i]["year"], i)) for s in ("Apple", "HBO")]
    order = sorted(i for i in todo if i in core) + [i for p in itertools.zip_longest(*rest) for i in p if i]
    none = []
    try: left = min(a.downloads, call("infos/user")["data"]["remaining_downloads"])
    except urllib.error.HTTPError as e:
        if e.code != 401: raise
        left = min(a.downloads, 1); print("no user token: one download first, then the allowance the API reports")   # the key's own allowance is only given in the reply; print("downloads left today:", left)
    used = 0
    for i in order:
        p = os.path.join(RAW, i + "-01.json")
        if os.path.exists(p): continue
        if left <= 0: break
        try:
            q = urllib.parse.urlencode(sorted(dict(parent_imdb_id=int(imdb[i][2:]), season_number=1, episode_number=1, languages="en").items())); F = [x["attributes"] for x in call("subtitles?" + q)["data"]]
            F = [f for f in F if not (f.get("machine_translated") or f.get("ai_translated") or f.get("foreign_parts_only")) and len(f["files"]) == 1]
            if not F: none.append(i); continue
            f = max(F, key=lambda f: f["download_count"]); d = call("download", {"file_id": f["files"][0]["file_id"]}); used += 1; left = min(d["remaining"], a.downloads - used)
            text = urllib.request.urlopen(urllib.request.Request(d["link"], headers=UA), timeout=60).read().decode("utf8", "replace")
            json.dump(dict(file_id=f["files"][0]["file_id"], offered=len(F), srt=text), open(p, "w")); print(" ", i, "ok,", left, "left")
        except urllib.error.HTTPError as e:
            print("refused:", i, e.code, e.read()[:150]); break
    out = []
    for p in sorted(glob.glob(os.path.join(RAW, "*.json"))):
        id = os.path.basename(p)[:-5]; i = id[:-3]; r = json.load(open(p)); L = srt(r["srt"]); w = sum(len(x[2].split()) for x in L); mins = (L[-1][1] - L[0][0]) / 60 if L else 0; ok = w >= 1000 and 15 <= mins <= 130
        json.dump(dict(id=id, lines=[x[2] for x in L]), open(os.path.join(C, "subtitles", id + ".json"), "w"), ensure_ascii=False)
        out.append(dict(id=id, show=i, studio=S[i]["studio"], status_kind=S[i]["status_kind"], year=S[i]["year"], non_english=S[i]["non_english"], season=1, episode=1, pilot=True, text_from="subtitles", imdb=imdb[i], opensubtitles_file=r["file_id"], sha256=hashlib.sha256(r["srt"].encode()).hexdigest(), versions=r["offered"], words=w, lines=len(L), minutes=round(mins, 1), words_per_minute=round(w / mins, 1) if mins else None, usable=ok))
    json.dump(dict(note="Subtitle text is not in this repository. Source: the OpenSubtitles API, https://www.opensubtitles.com/ .", evidence={k: {"tag": "calculated", "method": "scripts/pilots/opensubtitles.py"} for k in ("episodes", "searched_and_not_found")}, searched_and_not_found=none, episodes=out), open(os.path.join(O, "subtitles_api.json"), "w"), indent=1, ensure_ascii=False)
    print(len(out), "pilots,", sum(x["usable"] for x in out), "usable; none found:", none); [print("  ", x["id"], x["words"], "words", x["minutes"], "min", x["status_kind"], x["usable"]) for x in out]


if __name__ == "__main__": main()
