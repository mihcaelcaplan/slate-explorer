"""Reads one file of the English Wikipedia dump from standard input and keeps two things:

  <out>.tv.jsonl     every article with a television infobox, whole: title, page id, revision id, revision time, wikitext
  <out>.names.tsv    every article title with what it redirects to and its short description, to resolve links

The dump is Wikipedia's own bulk download, so nothing here touches the rate-limited API. See dump.sh."""
import html, json, re, sys

BOX = re.compile(rb"nfobox[ _]+(?:[Tt]elevision|TV|[Tt]v)[ _]*(?:series|show|program|programme)?\s*(?:[|\n}<]|&lt;)")
SD = re.compile(rb"\{\{\s*[Ss]hort description\s*\|\s*(?:1=)?([^{}|]+)")


def main(out):
    tv, names = open(out + ".tv.jsonl.part", "w"), open(out + ".names.tsv.part", "w")
    buf, n, k = b"", 0, 0
    while True:
        chunk = sys.stdin.buffer.read(1 << 22)
        buf += chunk
        pages = buf.split(b"</page>"); buf = pages.pop()
        for p in pages:
            if b"<ns>0</ns>" not in p: continue
            n += 1
            title = html.unescape(re.search(rb"<title>(.*?)</title>", p)[1].decode())
            r = re.search(rb'<redirect title="(.*?)" />', p)
            if r: names.write(f"{title}\t{html.unescape(r[1].decode())}\t\n"); continue
            i = p.find(b"<text"); s = SD.search(p, i, i + 3000)
            names.write(f"{title}\t\t{html.unescape(html.unescape(s[1].decode('utf8', 'replace'))).strip() if s else ''}".replace("\n", " ") + "\n")
            if BOX.search(p, i):
                k += 1; body = p[p.index(b">", i) + 1:]
                rev = p[p.index(b"<revision>"):]
                tv.write(json.dumps(dict(title=title, pageid=int(re.search(rb"<id>(\d+)", p)[1]), revid=int(re.search(rb"<id>(\d+)", rev)[1]),
                    timestamp=re.search(rb"<timestamp>(.*?)<", rev)[1].decode(), text=html.unescape(body[:body.rindex(b"</text>")].decode())), ensure_ascii=False) + "\n")
        if not chunk: break
    tv.close(); names.close()
    if b"</mediawiki>" not in buf: sys.exit("the file was cut short")
    print(n, "articles", k, "with a television infobox")


if __name__ == "__main__": main(sys.argv[1])
