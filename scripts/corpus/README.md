# Corpus: text we did not write

`python3 scripts/corpus/fetch.py` (needs `mwparserfromhell`; `npm run clusters -- --fetch` does both steps) writes
`data/corpus/<source>/<show>.json`. The only source so far is `wikipedia`: episode plot summaries.

```json
{ "show": "severance", "source": "wikipedia", "kind": "plot summary", "licence": "", "changes": "",
  "pages": [ { "title": "", "url": "permalink to the revision", "revid": 0, "revised": "", "fetched": "" } ],
  "coverage": { "1": { "episodes": 9, "with_text": 9, "words": 1570, "passages": 20 } },
  "passages": [ { "id": "severance/1/4/2", "season": 1, "episode": 4, "title": "", "page": 0, "text": "" } ],
  "evidence": {} }
```

- **A second source** (reviews are next) goes in its own folder with the same shape, so passages keep their source.
  `season` and `episode` may be `null` for text about a whole show. Give each its own licence line. Check that the
  licence allows storing the text at all: Wikipedia's does, most reviews' does not. Then keep only vectors and links.
- Wikipedia text is CC BY-SA 4.0. The files name the page and revision, and say what was changed. Keep both.
- Fetching is batched (40 pages a request), one at a time, 8 seconds apart, cached in `.cache/`, and waits when told to.
- Coverage is recorded, never filled in by hand.
