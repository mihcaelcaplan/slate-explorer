# Pool B: streamers and UK broadcasters

`dump.sh` then `build.py` write `data/pool/<network>/<id>.json` for scripted series on Netflix, Amazon Prime Video, Hulu, Disney+,
Peacock, Paramount+, BBC, ITV, Channel 4 and Sky. Field names follow pool A (`scripts/pool/a`). Needs `mwparserfromhell`.

**Source.** Wikipedia's own bulk dump of 1 December 2026, not the API: the API allows about ten requests a minute per address and
several sessions share one. The dump holds every article with its revision id. `page.dump` is the date of the text, `page.fetched` the
day it was read. Anything Wikipedia changed in December 2026 is not here.

**Which shows.** Every article with a television infobox whose first network, or whose categories, belong to these networks.
Left out, with the reason, in `excluded.json`: not scripted, films and single plays, preschool, not released yet,
HBO or Apple first, US channel first (pool A), pages about a book or franchise that only contain the show.

Shows that ended before 1980 are kept as possible parents and marked `ended_before_1980`; leave them out of anything that tests outcomes.

**Text.** No text is written by hand or by a model.
- `premise_text`: the premise, plot or synopsis section up to its first sub-heading, else the lead sentences that say what the show is about.
- `opening_text`: the first sentence of the page, cut before it says how the run went, then up to three sentences on what the show is
  about, from the lead or else from the start of the premise section. `opening_parts` says where each came from and whether it was cut.
  `opening_about` is false when all there is is "X is a British sitcom".

**Parents.** `lineage` holds only what the page states, each with the words (`stated`, `sentence`), where they stood and the target.
- `title` is null when the page names only an author ("based on the novels by X"); `by` then has the author.
- `title_from` is set when the page says "the novel of the same name", so the title is the show's own.
- `target_description` is Wikipedia's short description of the target page. Links to places, professions, channels and so on are dropped by it.
- `part_of_franchise` is kin, not a parent. `related` comes without a direction and is kept outside `lineage`.
- `target_type` "life of a person" or "real events" marks a true story: a source, but not a work.
- `inspired_by_unsourced`: the lead says "inspired by" without a footnote, so it stays out of `lineage`.
- `lineage_rejected.json` lists every sentence that looked like a link and was not taken, with the reason.

`elsewhere_first` marks a show the infobox lists first on a network outside this pool. Join to pool A and `data/roster` on `wikipedia_url`.
`parse_a.py` is a snapshot of pool A's parser (commit d5554b6, its final version); `parse.py` adds what British wording needs ("series" for a season, "dramatisation").

**Shows named as parents.** `pool_id` on a link points at this pool, pool A (read from its branch at each build), `data/roster`, or
`_targets/`: a thin stub, written when a page names a television show that no pool holds. `target_is_show` marks those links; they are what
a parent finder can be scored on. Credits such as "an original idea by X" or "created by X" are not parents and are dropped.

**Evidence.** `evidence.page` is the source of every field tagged `fact`; the other entries carry only the tag and, where there is
something to say, a reason or method.

**Any article by title.** `lookup.py` reads any Wikipedia article from the same dump without the API: `python3 scripts/pool/b/lookup.py
"Idris Elba"`, or `from lookup import pages`. The first run downloads the dump's index (about 270 MB).

**On the eve of the premiere.** `premiere.py` reads, from the live API, each sampled page as it stood just before the first release (or
within a week after), and writes `data/pool/_premiere/` with the same extraction. `page_then` says whether there was an article. The
sample list has 558 shows in random matched pairs; the first 150 were fetched, then it was stopped to save time.
