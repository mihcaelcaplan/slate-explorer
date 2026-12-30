"""Reads one file of the English Wikipedia dump from standard input and keeps two things (after pool B's scripts/pool/b/dump.py):

  <out>.tv.jsonl.gz   every article with a television series infobox, whole: title, revision id, revision time, wikitext
  <out>.redir.tsv.gz  every article title with the page it redirects to (empty for a real article), to resolve linked titles"""
import gzip, html, json, re, sys
BOX = re.compile(rb"nfobox[ _]+(?:[Tt]elevision|TV|[Tt]v|[Ss]oap opera|[Ww]eb series|animanga/Header)[ _]*(?:series|show|program|programme)?\s*(?:[|\n}<]|&lt;)")


def main(out):
    tv, red = gzip.open(out + ".tv.jsonl.gz.part", "wt", compresslevel=3), gzip.open(out + ".redir.tsv.gz.part", "wt", compresslevel=3)
    buf, n, k = b"", 0, 0
    while True:
        chunk = sys.stdin.buffer.read(1 << 22); buf += chunk
        pages = buf.split(b"</page>"); buf = pages.pop()
        for p in pages:
            if b"<ns>0</ns>" not in p: continue
            n += 1; title = html.unescape(re.search(rb"<title>(.*?)</title>", p)[1].decode())
            r = re.search(rb'<redirect title="(.*?)" />', p)
            red.write(f"{title}\t{html.unescape(r[1].decode()) if r else ''}\n")
            if r: continue
            i = p.find(b"<text")
            if not BOX.search(p, i): continue
            k += 1; body = p[p.index(b">", i) + 1:]; rev = p[p.index(b"<revision>"):]
            tv.write(json.dumps(dict(title=title, revid=int(re.search(rb"<id>(\d+)", rev)[1]), timestamp=re.search(rb"<timestamp>(.*?)<", rev)[1].decode(),
                                     text=html.unescape(body[:body.rindex(b"</text>")].decode())), ensure_ascii=False) + "\n")
        if not chunk: break
    tv.close(); red.close()
    if b"</mediawiki>" not in buf: sys.exit("the file was cut short")
    print(n, "titles,", k, "with a television infobox")


if __name__ == "__main__": main(sys.argv[1])
