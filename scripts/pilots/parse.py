"""PDF scripts -> scenes, speakers, dialogue and action, with a quality report per script.

  python3 scripts/pilots/parse.py            writes .cache/parsed/<id>.json (full text, never committed)
                                             and data/pilots/parse.json (counts only)

Script pages put each kind of line at its own distance from the left edge, so lines are told apart by the word
positions in the PDF and not by guessing from the text. The quality figures compare the result with things the page
prints for other reasons: scene numbers in both margins, and their sequence.
"""
import collections, html, json, os, re, statistics as st, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.join(HERE, ".cache"); OUT = os.path.join(HERE, "..", "..", "data", "pilots")
HEAD = re.compile(r"^(?:INT\.?/EXT|EXT\.?/INT|I\./E|INT|EXT|I/E)[.:/ ]", re.I)
NUM = re.compile(r"^[A-Z]{0,2}\d+[A-Z]{0,3}\*?$")
FURNITURE = re.compile(r"^\(?(?:CONTINUED|MORE|CONT[’']?D)\b[:.)]*(?:\s*\(?\d*\)?)*$|^\(?\d+[A-Z]?\.?\)?$", re.I)
CUT = re.compile(r"^(?:(?:SMASH|MATCH|HARD|JUMP|TIME)?\s*CUTS? TO|DISSOLVE TO|FADE (?:IN|OUT|TO)|BACK TO|INTERCUT|END (?:OF|CREDITS)|THE END|TITLE|SUPER|CHYRON|OPENING TITLES|MAIN TITLES)\b.*$", re.I)


def lines(pdf):
    """(page, y, x of the first word, text, left margin number, right margin number) in reading order."""
    raw = subprocess.run(["pdftotext", "-bbox", pdf, "-"], capture_output=True, text=True).stdout
    for n, page in enumerate(raw.split("<page ")[1:], 1):
        words = [(float(a), float(b), float(c), html.unescape(w)) for a, b, c, w in re.findall(r'<word xMin="([\d.-]+)" yMin="([\d.-]+)" xMax="([\d.-]+)"[^>]*>(.*?)</word>', page, re.S)]
        rows = []
        for w in sorted(words, key=lambda w: (round(w[1]), w[0])):
            if rows and abs(rows[-1][0][1] - w[1]) < 4: rows[-1].append(w)
            else: rows.append([w])
        for r in rows:
            r.sort(); left = right = None
            r = [w for w in r if not re.fullmatch(r"\*+", w[3])]
            if len(r) > 1 and NUM.match(r[0][3]) and r[1][0] - r[0][2] > 8 and r[0][0] < 100: left, r = r[0][3].strip("*"), r[1:]
            if len(r) > 1 and NUM.match(r[-1][3]) and r[-1][0] > 480 and r[-1][0] - r[-2][2] > 8: right, r = r[-1][3].strip("*"), r[:-1]
            if r: yield n, r[0][1], r[0][0], " ".join(w[3] for w in r), left, right


def parse(pdf):
    L = list(lines(pdf)); pages = max(l[0] for l in L)
    shape = lambda t: re.sub(r"\d+", "#", t)
    seen = collections.Counter(s for s in {(l[0], shape(l[3])) for l in L} for s in [s[1]]); top = {}
    for l in L: top[l[0]] = min(top.get(l[0], 1e9), l[1])
    body, furniture = [], 0
    for l in L:                                                         # page headers repeat; so do CONTINUED and page numbers
        if (l[1] - top[l[0]] < 6 and seen[shape(l[3])] > max(2, pages * .15)) or FURNITURE.match(l[3].strip()): furniture += 1
        else: body.append(l)
    dotted = collections.Counter(l[0] for l in L if re.search(r"\.{6}", l[3]))
    lists = {n for n, k in dotted.items() if k > 4} | {l[0] for l in L if re.search(r"^(?:Location List|Set List|Cast List|Day/Night Breakdown|Interior Locations|Exterior Locations)", l[3])}   # pages of lists before the script
    lists = {n for n in lists if n < pages * .2}; fm0 = sum(l[0] in lists for l in body); body = [l for l in body if l[0] not in lists]
    heads = [i for i, l in enumerate(body) if HEAD.match(l[3])]
    # The script starts at the first heading that is followed by ordinary text and not by another heading (location lists).
    start = next(i for i, j in zip(heads, heads[1:] + [len(body)]) if j - i > 3 and sum(len(x[3].split()) for x in body[i + 1:j]) > 20 and not re.search(r"\.{6}", body[i + 1][3]))
    fm = body[:start]; body = body[start:]
    x_action = collections.Counter(round(l[2]) for l in body if HEAD.match(l[3]) and l[2] < 160).most_common(1)[0][0]
    # Dialogue is the most used column clearly to the right of the action column.
    cols = collections.Counter(round(l[2] / 3) * 3 for l in body if l[2] > x_action + 40)
    x_dia = min(c for c, n in cols.most_common(4) if n > .1 * sum(cols.values()))
    scenes, mode, speaker, lastx = [], None, None, None
    kinds = collections.Counter(); off = 0; odd = []; both = 0; both_heading = 0
    for page, y, x, t, left, right in body:
        n = len(t.split()); t = t.strip()
        if left and right and left == right:
            both += 1; h = bool(HEAD.match(t)) or "OMIT" in t.upper(); both_heading += h; None
        if re.fullmatch(r"(?:\d+\w*\s*[-–]?\s*)*OMIT(?:TED)?\.?", t, re.I): mode = None; scenes and scenes[-1].setdefault("omitted_after", []).append(left); continue
        # A number printed in both margins marks a scene too, also when the line has no INT or EXT ("BACKSTAGE").
        if (HEAD.match(t) and x < x_action + 25 and t[:12].upper() == t[:12]) or (left and left == right and x < x_action + 25):
            if scenes and re.search(r"\bCONT(?:INUED|[’']?D)?\b", t) and left and left == scenes[-1]["number"]: continue
            scenes.append(dict(number=left or right, heading=t, page=page, blocks=[])); mode = None; kinds["heading"] += n; continue
        if not scenes: continue
        B = scenes[-1]["blocks"]
        near = lambda a, tol=9: abs(x - a) <= tol
        if x > x_dia + 45 and t.upper() == t and re.search(r"[A-Z]", t) and not CUT.match(t) and x < 430 and n <= 7:
            speaker = re.sub(r"\s+", " ", re.sub(r"\(.*?\)?$|\(.*?\)", "", t)).strip(" :"); mode = "cue"; kinds["cue"] += n; continue
        if CUT.match(t) and (x > x_dia + 100 or t.upper() == t) and mode != "dialogue": kinds["transition"] += n; mode = None; continue
        if mode in ("cue", "dialogue", "paren") and x > x_action + 40:
            if t.startswith("(") or (mode == "paren" and x > x_dia + 15): kinds["parenthetical"] += n; mode = "dialogue" if t.endswith(")") else "paren"; continue
            if B and B[-1]["kind"] == "dialogue" and B[-1]["who"] == speaker and mode != "cue": B[-1]["text"] += " " + t
            else: B.append(dict(kind="dialogue", who=speaker, text=t))
            mode = "dialogue"; kinds["dialogue"] += n; off += not near(x_dia, 12) and n; continue
        if x < x_action + 40:
            kinds["action"] += n; off += (not near(x_action, 12)) and n
            if B and B[-1]["kind"] == "action" and mode == "action" and lastx[0] == page and y - lastx[1] < 16: B[-1]["text"] += " " + t
            else: B.append(dict(kind="action", text=t))
            mode, lastx = "action", (page, y); continue
        kinds["unplaced"] += n; odd.append((page, round(x), t[:60])); mode = None
    # Quality
    base = lambda s: int(re.search(r"\d+", s)[0]) if s and re.search(r"\d+", s) else None
    ns = [base(s["number"]) for s in scenes]; have = [n for n in ns if n is not None]
    backwards = sum(b < a for a, b in zip(have, have[1:]))
    cues = collections.Counter(b["who"] for s in scenes for b in s["blocks"] if b["kind"] == "dialogue"); spoken = sum(cues.values())
    total = sum(kinds.values())
    q = dict(words_placed=round(1 - kinds["unplaced"] / total, 4), words_in_expected_column=round(1 - off / max(1, kinds["dialogue"] + kinds["action"]), 4),
             headings_with_number=round(len(have) / len(scenes), 3), number_pairs_on_page=both, numbered_scenes_without_int_ext=both - both_heading,
             numbers_out_of_order=backwards, speeches_by_speakers_heard_once=round(sum(1 for c in cues.values() if c == 1) / spoken, 3),
             scenes_without_text=sum(not s["blocks"] for s in scenes), page_furniture_lines_dropped=furniture, front_matter_lines_dropped=len(fm) + fm0)
    return scenes, kinds, q, odd, dict(x_action=x_action, x_dialogue=x_dia)


def main():
    os.makedirs(os.path.join(CACHE, "parsed"), exist_ok=True); out = []
    for s in json.load(open(os.path.join(OUT, "sources.json")))["scripts"]:
        pdf = os.path.join(HERE, "manual" if s.get("manual") else os.path.join(".cache", "pdf"), s["id"] + ".pdf")
        scenes, kinds, q, odd, cols = parse(pdf)
        json.dump(dict(id=s["id"], scenes=scenes), open(os.path.join(CACHE, "parsed", s["id"] + ".json"), "w"), ensure_ascii=False)
        size = [sum(len(b["text"].split()) for b in x["blocks"]) for x in scenes]
        who = collections.Counter()
        for x in scenes:
            for b in x["blocks"]:
                if b["kind"] == "dialogue": who[b["who"]] += len(b["text"].split())
        d = sum(who.values())
        ok = q["words_placed"] > .97 and q["words_in_expected_column"] > .95 and q["speeches_by_speakers_heard_once"] < .1
        out.append(dict(id=s["id"], show=s["show"], episode=s["episode"], pilot=s["pilot"], pages=s["pages"], scenes=len(scenes), words=sum(size), scene_words=dict(median=st.median(size), longest=max(size), shortest=min(size)),
                        dialogue_share=round(kinds["dialogue"] / (kinds["dialogue"] + kinds["action"]), 3), speakers=len(who), speaker_share={k: round(v / d, 3) for k, v in who.most_common(8)},
                        words_by_kind=dict(kinds), quality={**q, "passed": ok}))
        print(f"{s['id']:20} {len(scenes):3} scenes {sum(size):6} words dia {out[-1]['dialogue_share']:.2f} spk {len(who):3} | ok={ok} {q}"); odd and print("     unplaced:", odd[:4])
    json.dump(dict(note="Counts only; the text is not in this repository. Shares of dialogue are by words.", evidence={"scripts": {"tag": "calculated", "method": "scripts/pilots/parse.py on the files in data/pilots/sources.json"}}, scripts=out), open(os.path.join(OUT, "parse.json"), "w"), indent=2, ensure_ascii=False)


if __name__ == "__main__": main()
