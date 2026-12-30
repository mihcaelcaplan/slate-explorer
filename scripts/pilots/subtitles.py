"""Subtitles of pilots, from the published research copy -> .cache/subtitles (text, never committed) and data/pilots/subtitles.json (counts).

  python3 scripts/pilots/subtitles.py --hbo-roster DIR

Source: OpenSubtitles v2024 in OPUS (University of Helsinki), English, raw. Its card says ODC-BY for the collection, says the
authors do not own the subtitle texts, and offers takedown. OPUS asks for a link to http://www.opensubtitles.org/ .
The archive is 36 GB; the server allows byte ranges, so only its table of contents and the wanted files are read.
Shows are matched by title and year (within one) to IMDb's non-commercial dataset files, which give the episode number.
A title that fits two series equally well is left out and listed. Files are parsed as text and nothing else.
"""
import argparse, collections, glob, gzip, hashlib, html, json, os, re, statistics as st, struct, time, unicodedata, urllib.request, zlib
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "..", "..", "data"); C = os.path.join(HERE, ".cache"); O = os.path.join(D, "pilots")
ZIP = "https://object.pouta.csc.fi/OPUS-OpenSubtitles/v2024/raw/en.zip"; IMDB = "https://datasets.imdbws.com/"
AGENT = "slate-explorer/0.1 (small non-commercial research script; cached)"
WHOLE = {"chernobyl", "station-eleven"}          # every episode of season 1, to compare with the scripts we have
load = lambda p: [json.load(open(f)) for f in sorted(glob.glob(os.path.join(p, "*.json")))]
norm = lambda t: re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", t.lower().replace("&", "and")).encode("ascii", "ignore").decode())
get = lambda u, r=None: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": AGENT, **({"Range": f"bytes={r[0]}-{r[1]}"} if r else {})}), timeout=120).read()


def cached(name, make):
    p = os.path.join(C, name); os.makedirs(os.path.dirname(p), exist_ok=True)
    if not os.path.exists(p): b = make(); open(p, "wb").write(b)
    return p


def contents():
    n = int(urllib.request.urlopen(urllib.request.Request(ZIP, method="HEAD", headers={"User-Agent": AGENT})).headers["Content-Length"])
    t = get(ZIP, (n - 65600, n - 1)); j = t.rfind(b"PK\x06\x06"); _, size, off = struct.unpack("<QQQ", t[j + 32:j + 56]); return get(ZIP, (off, off + size - 1))


def entries(d):
    o = 0
    while d[o:o + 4] == b"PK\x01\x02":
        cs, us, nl, xl, cl = struct.unpack("<IIHHH", d[o + 20:o + 34]); off = struct.unpack("<I", d[o + 42:o + 46])[0]; v = [us, cs, off]; x = d[o + 46 + nl:o + 46 + nl + xl]; k = 0
        while k < len(x):
            h, z = struct.unpack("<HH", x[k:k + 4])
            if h == 1: q = list(struct.unpack(f"<{z // 8}Q", x[k + 4:k + 4 + z // 8 * 8])); v = [q.pop(0) if y == 0xFFFFFFFF else y for y in v]
            k += 4 + z
        yield d[o + 46:o + 46 + nl].decode("utf8", "replace"), v[1], v[2]; o += 46 + nl + xl + cl


def member(size, off):
    b = get(ZIP, (off, off + size + 700)); nl, xl = struct.unpack("<HH", b[26:30]); return zlib.decompress(b[30 + nl + xl:30 + nl + xl + size], -15)


def lines(xml):
    """(start seconds, end seconds, text) per subtitle sentence. Drops sound notes, speaker labels, song marks and adverts."""
    t = xml.decode("utf8", "replace"); out = []; sec = lambda s: sum(float(a) * b for a, b in zip(re.split("[:]", s.replace(",", ".")), (3600, 60, 1)))
    for s in re.findall(r"<s\b[^>]*>(.*?)</s>", t, re.S):
        times = [sec(x) for x in re.findall(r'value="(\d+:\d+:\d+[,.]\d+)"', s)]
        x = clean(s)
        if x: out.append((times[0] if times else None, times[-1] if times else None, x))
    return out


def clean(s):
    """Spoken words of one subtitle, or None for sound notes, song marks and adverts."""
    x = html.unescape(re.sub(r"<[^>]+>", " ", s)); x = re.sub(r"\[[^\]]*\]|\([^)]*\)|\{[^}]*\}|[♪#*]+", " ", x); x = re.sub(r"^\s*-?\s*[A-Z][A-Z .']{2,}:\s*", "", x); x = re.sub(r"\s+", " ", x).strip(" -")
    if not re.search("[A-Za-z]", x) or re.search(r"opensubtitles|subtitles? by|synced|www\.|https?:|addic7ed|sync(?:hronized)? and correct|encoded by|captioned", x, re.I): return None
    return x


def matched(hbo_roster):
    """Shows, IMDb series number -> show, titles that fit two series equally well, path of the episode list."""
    S = {}
    for studio, p in (("Apple TV", os.path.join(D, "roster", "apple")), ("HBO + HBO Max", hbo_roster)):
        for x in load(p): S.setdefault(x["id"], dict(studio=studio, title=x["title"], year=int(x["first_release"][:4]), status_kind=x["status_kind"], non_english=x["non_english"]))
    for x in load(os.path.join(D, "shows")): S.setdefault(x["id"], dict(studio="Apple TV" if "Apple" in x["platform"] else "HBO + HBO Max", title=x["title"], year=int(x["first_release"][:4]), status_kind=x["status_kind"], non_english=False))
    basics, episodes = (cached(f"imdb/title.{n}.tsv.gz", lambda n=n: get(IMDB + f"title.{n}.tsv.gz")) for n in ("basics", "episode"))
    want, cand = collections.defaultdict(list), collections.defaultdict(set)
    for i, x in S.items(): want[norm(x["title"])].append(i)
    for l in gzip.open(basics, "rt"):
        p = l.split("\t")
        if p[1] in ("tvSeries", "tvMiniSeries") and p[5].isdigit():
            for t in {norm(p[2]), norm(p[3])}:
                for i in want.get(t, []):
                    if abs(int(p[5]) - S[i]["year"]) <= 1: cand[i].add((abs(int(p[5]) - S[i]["year"]), p[0]))
    series, unclear = {}, []
    for i, c in cand.items():
        c = sorted(c)
        if len(c) > 1 and c[0][0] == c[1][0]: unclear.append(i)
        else: series[c[0][1]] = i
    return S, series, unclear, episodes


def main():
    a = argparse.ArgumentParser(); a.add_argument("--hbo-roster", default=os.path.join(D, "roster", "hbo")); a = a.parse_args()
    S, series, unclear, episodes = matched(a.hbo_roster)
    ep = {}
    for l in gzip.open(episodes, "rt"):
        p = l.rstrip().split("\t")
        if p[1] in series and p[2] == "1" and (p[3] == "1" or series[p[1]] in WHOLE) and p[3].isdigit(): ep[int(p[0][2:])] = (series[p[1]], int(p[3]))
    hits = collections.defaultdict(list)
    for name, size, off in entries(open(cached("opus-v2024-en.toc", contents), "rb").read()):
        m = re.search(r"/(\d+)(?:_(\d+)_(\d+)_(\d+))?/([^/]+)\.xml$", name)
        if not m: continue
        k = ep.get(int(m[1]))
        if not k and m[2] and m[3] == "1": s = series.get(f"tt{int(m[2]):07d}"); k = (s, int(m[4])) if s and (m[4] == "1" or s in WHOLE) else None
        if k: hits[k].append((m[5], size, off))
    out = []; os.makedirs(os.path.join(C, "subtitles"), exist_ok=True)
    for (show, e), files in sorted(hits.items()):
        id = f"{show}-{e:02d}"; got = []
        for sub, size, off in sorted(files, key=lambda f: -f[1])[:5]:          # up to five versions; the middle one by length is used
            p = os.path.join(C, "subtitles", f"{id}.{sub}.xml")
            if not os.path.exists(p):
                b = member(size, off); open(p, "wb").write(b); time.sleep(.3)
            L = lines(open(p, "rb").read()); got.append((sum(len(x[2].split()) for x in L), sub, L, hashlib.sha256(open(p, "rb").read()).hexdigest()))
        got.sort(key=lambda g: g[0]); w, sub, L, h = got[len(got) // 2]; T = [x for x in L if x[0] is not None]; mins = (T[-1][1] - T[0][0]) / 60 if T else 0
        ok = w >= 1000 and 15 <= mins <= 130 and abs(got[-1][0] - got[0][0]) <= .35 * w or (w >= 1000 and 15 <= mins <= 130 and len(got) > 2)
        json.dump(dict(id=id, lines=[x[2] for x in L]), open(os.path.join(C, "subtitles", id + ".json"), "w"), ensure_ascii=False)
        out.append(dict(id=id, show=show, studio=S[show]["studio"], status_kind=S[show]["status_kind"], year=S[show]["year"], non_english=S[show]["non_english"], season=1, episode=e, pilot=e == 1, text_from="subtitles",
                        imdb=next((k for k, v in series.items() if v == show), None), opensubtitles_id=sub, sha256=h, versions=len(files), words_by_version=[g[0] for g in got], words=w, lines=len(L), minutes=round(mins, 1), words_per_minute=round(w / mins, 1) if mins > 0 else None, usable=bool(ok)))
    P = {x["show"] for x in out if x["pilot"] and x["usable"]}; cov = {}
    for i, x in S.items(): c = cov.setdefault(x["studio"], {}).setdefault(x["status_kind"], dict(shows=0, with_pilot=0)); c["shows"] += 1; c["with_pilot"] += i in P
    json.dump(dict(note="Subtitle text is not in this repository. Collection: OpenSubtitles v2024 in OPUS, https://opus.nlpl.eu/datasets/OpenSubtitles ; texts first given to http://www.opensubtitles.org/ . Episode numbers from IMDb's non-commercial datasets.",
                   evidence={k: {"tag": "calculated", "method": "scripts/pilots/subtitles.py on " + ZIP} for k in ("coverage", "episodes", "title_unclear", "not_in_collection")},
                   coverage=cov, title_unclear=sorted(unclear), not_in_collection=sorted(i for i in S if i not in {x["show"] for x in out}), episodes=out), open(os.path.join(O, "subtitles.json"), "w"), indent=1, ensure_ascii=False)
    print(len(P), "usable pilots of", len(S)); [print(" ", s, k, c) for s, u in cov.items() for k, c in sorted(u.items())]
    print("not usable:", [(x["id"], x["words"], x["minutes"], x["words_by_version"]) for x in out if not x["usable"]])


if __name__ == "__main__": main()
