"""Which pages to look at: every article under each network's "original programming" category, however deep.

One search request returns up to 500 titles, so this costs far fewer requests than walking the category tree.
Lists are cached in .cache/wiki.db (table cat). Game shows, news, talk and so on are dropped later, by build.py,
from what each page says, so that every exclusion has a reason on record."""
import json, sys, time
import wiki

# folder in data/pool -> category names. Names that do not exist are reported, never guessed around.
NETWORKS = {
    "nbc": ["NBC original programming"],
    "abc": ["American Broadcasting Company original programming"],
    "cbs": ["CBS original programming"],
    "fox": ["Fox Broadcasting Company original programming"],
    "the-cw": ["The CW original programming"],
    "fx": ["FX Networks original programming"],
    "amc": ["AMC (TV channel) original programming"],
    "showtime": ["Showtime (TV network) original programming"],
    "starz": ["Starz original programming"],
    "usa": ["USA Network original programming"],
    "tnt": ["TNT (American TV network) original programming"],
    "hbo": ["HBO original programming"],
}


def deep(name, c):
    """Titles in a category and everything below it."""
    key = "deep:" + name
    got = c.execute("select members from cat where name=?", (key,)).fetchone()
    if got: return json.loads(got[0])
    out, cont = [], {}
    while True:
        d = wiki.call({"action": "query", "list": "search", "srsearch": f'deepcat:"{name}"', "srnamespace": 0,
                       "srlimit": 500, "srprop": "", "srinfo": "totalhits", "srsort": "create_timestamp_asc", **cont})
        out += [m["title"] for m in d["query"]["search"]]
        if d.get("warnings"): print("  warning", d["warnings"])
        if "continue" not in d: break
        cont = d["continue"]
    if out:
        c.execute("insert or replace into cat values(?,?,?)", (key, time.strftime("%Y-%m-%d", time.gmtime()), json.dumps(out))); c.commit()
    return out


if __name__ == "__main__":
    c = wiki.db()
    for n, cats in NETWORKS.items():
        for k in cats: print(n, k, len(deep(k, c)), flush=True)
