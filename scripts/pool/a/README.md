# Pool A: US broadcast and cable, one light record per scripted series

    bash scripts/pool/a/dump.sh          # once, about half an hour: Wikipedia's bulk dump, television pages kept in .cache (never committed)
    python3 scripts/pool/a/build.py      # about a minute: data/pool/<network>/<id>.json

**Why the dump and not the API.** The API's limit is per address, our address is shared, and in ten minutes not one request got
through. The dump is Wikimedia's own route for bulk reading. It means text is as of **1 December 2026**; each record has its revision id.

**In:** NBC, ABC, CBS, Fox, The CW, FX (with FXX), AMC, Showtime, Starz, USA, TNT, HBO before 2005, The WB, UPN,
Syfy (and Sci Fi Channel), Comedy Central, and first-run syndication (`syndication`). A show is filed under the first of these its infobox names.
Added later: Adult Swim (with Cartoon Network's adult shows only), BBC America, PBS, MTV, CBC, Pop, IFC, Sundance TV, Freeform (with ABC Family, Fox Family and The Family
Channel), Lifetime, A&E, MGM+ (with Epix), and live-action Nickelodeon and Disney Channel. They only take shows that no earlier network, pool B or the roster holds.
Folders and ids already published never change: `build.py` reads them back first. A page belongs to a network by its own
Wikipedia categories, or because it is American and its infobox names that network first. Series, miniseries, soaps, sketch and cartoons;
`childrens` and `animated` let you leave some out. On air in 1980 or later; an older show is kept only when another record names it in `lineage`, `related` or `inspired_by_unsourced` (`ended_before_1980`).
**Out:** everything in `excluded.json`, each with its reason.

**`premise_text`** The premise, plot, synopsis or overview section up to its first sub-heading; if none, the lead sentences that say what
the show is about; if none, `null`. It may describe later seasons.

**`opening_text`** The fair text. Parts are separated by a line break:
1. The lead's "X is a ..." sentence, **cut** where it starts on dates, seasons, episodes or broadcast. The cut part is a verbatim beginning, with no full stop added.
2. Up to three sentences that say what the show is about and mention nothing about its run, from the lead, else from the start of the premise section.
`opening_leaks` lists words that still give the run away ('short-lived') and could not be cut without rewriting. `opening_parts` says where each part came from and whether it was cut. `opening_about: false` means only part 1 was found: a label, not a premise.

**`lineage`** Only what the infobox or lead states, each with the words that state it (`stated`, `sentence`). Kinds: `based_on`, `inspired_by`,
`spin_off_of`, `remake_of`, `reboot_of`, `revival_of`, `sequel_to`, `prequel_to`, `preceded_by`, `parody_of`, `same_universe_as`, `part_of_franchise`.
The last two are kin, not parents. `inspired_by` is kept only with a footnote or an infobox entry. Sentences about a later show are refused; see `lineage_rejected.json`.
`related` is the infobox's own list, which gives no direction, so it is **not** ground truth. `lineage_categories` are the page's categories, a check on what was missed.
`target_is_show`: the target is itself a television series. `pool_id`: where it is, in pool A, pool B (`bbc/...`) or `roster/...`.
`parent_named_in` lists the texts that name a parent. Mask those before scoring a parent finder.
