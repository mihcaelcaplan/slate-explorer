"""Authorised scripts -> scripts/pilots/.cache/pdf (never committed). Reads sources.json and nothing else.

  python3 scripts/pilots/fetch.py

A host is used only if its robots.txt allows everyone AND names no Claude crawler, because Claude built and runs this.
A person may put a PDF they obtained lawfully in scripts/pilots/manual/<id>.pdf and list it in sources.json with
"manual": true and the same rights fields; it is then parsed like the rest and never leaves the machine.
"""
import hashlib, json, os, subprocess, sys, time, urllib.parse, urllib.request, urllib.robotparser
HERE = os.path.dirname(os.path.abspath(__file__)); PDF = os.path.join(HERE, ".cache", "pdf"); LOG = os.path.join(HERE, "..", "..", "data", "pilots", "sources.json")
AGENT = "slate-explorer/0.1 (small non-commercial research script; cached)"
NAMES = ["*", "slate-explorer", "ClaudeBot", "Claude-Web", "Claude-User", "Claude-SearchBot", "anthropic-ai"]
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": AGENT}), timeout=60)
_robots = {}


def allowed(url):
    host = urllib.parse.urlsplit(url).netloc
    if host not in _robots:
        p = urllib.robotparser.RobotFileParser()
        p.parse(get(f"https://{host}/robots.txt").read().decode("utf8", "replace").splitlines()); _robots[host] = p
    return [n for n in NAMES if not _robots[host].can_fetch(n, url)]


def main():
    os.makedirs(PDF, exist_ok=True); os.makedirs(os.path.dirname(LOG), exist_ok=True)
    old = {s["id"]: s for s in json.load(open(LOG))["scripts"]} if os.path.exists(LOG) else {}; out = []
    for s in json.load(open(os.path.join(HERE, "sources.json")))["scripts"]:
        path = os.path.join(HERE, "manual", s["id"] + ".pdf") if s.get("manual") else os.path.join(PDF, s["id"] + ".pdf")
        if not s.get("manual") and not os.path.exists(path):
            no = allowed(s["url"])
            if no: print("excluded by robots.txt for", no, s["url"]); continue
            data = get(s["url"]).read()
            if not data.startswith(b"%PDF"): print("not a PDF:", s["url"]); continue
            open(path, "wb").write(data); time.sleep(5)
        if not os.path.exists(path): print("missing:", path); continue
        h = hashlib.sha256(open(path, "rb").read()).hexdigest(); was = old.get(s["id"], {})
        if was.get("sha256") not in (None, h): print("CHANGED since it was last recorded:", s["id"])
        info = subprocess.run(["pdfinfo", path], capture_output=True, text=True).stdout
        pages = int(next(l.split(":")[1] for l in info.splitlines() if l.startswith("Pages")))
        out.append({**s, "retrieved": time.strftime("%Y-%m-%d", time.gmtime(os.path.getmtime(path))), "sha256": h, "bytes": os.path.getsize(path), "pages": pages,
                    "evidence": {"url": {"tag": "fact", "source": s["url"]}, "rights": {"tag": "fact", "source": s["rights_url"]}}})
    json.dump({"note": "Where each script came from and why the copy is authorised. The text itself is not in this repository.", "scripts": out}, open(LOG, "w"), indent=2, ensure_ascii=False)
    print(len(out), "scripts,", sum(x["pages"] for x in out), "pages")


if __name__ == "__main__": main()
