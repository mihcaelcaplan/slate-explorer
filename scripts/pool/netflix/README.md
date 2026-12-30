# Netflix originals that pool B missed

    python3 scripts/pool/netflix/lists.py && python3 scripts/pool/netflix/build.py

Pool B takes Wikipedia pages with a television infobox. Many anime have none: *Pluto* is a section on the page of its manga. This compares
Wikipedia's five lists of Netflix original programming (1 December 2026 dump, no API) with every pool and the roster, and writes what is missing to
`data/pool/netflix/` in pool B's format, through pool B's own parser.

- `added_by` marks these records. Pool B's `build.py` leaves them alone when it is rebuilt.
- `shares_page_with`: the show has no page of its own. Its dates, seasons and genre come from the list; its story is copied from the page of the manga, novel or
  film it is based on, so it is the source's story. `wikipedia_url` has a `#` part to keep it apart. The source is its `based_on` parent.
- `also_on_netflix`: later versions that share the same page and story.
- Where the list files a show under a scripted section, that counts for more than pool B's word rules ("martial arts" and "sports" anime were taken for contests).
- `without_page.json`: scripted originals with no Wikipedia page of their own, or only one about a character or a toy. No story to copy, so no record.
- `skipped.json`: left out, each with its reason. Shows first released after 1 December 2026 are there; the dump does not know them yet.
