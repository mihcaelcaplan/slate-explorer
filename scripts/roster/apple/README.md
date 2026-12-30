# The full Apple TV scripted roster, one light record per show

`python3 scripts/roster/apple/fetch.py` writes `data/roster/apple/<id>.json`. Needs `mwparserfromhell`.
It reads Wikipedia through `.cache/` (never committed), one request at a time, and waits when told to.

**In:** released scripted series for adults on *List of Apple TV original programming*: drama, comedy, non-English
scripted, co-productions (with `partner`), adult animation, running or ended.
**Out:** kids and family, unscripted, sports, specials, continuations, and anything not released yet. Every title left
out is in `excluded.json` with the section it stood in.

**`premise_text` is Wikipedia's wording, never ours.** One rule for every page:
1. The Premise, Plot, Synopsis, Overview, Story or Summary section, up to its first sub-heading. `premise_from` is `section: <heading>`.
2. If there is none, the sentences of the lead that say what the show is about, picked by a fixed word rule. `premise_from` is `lead`.
3. If there is neither, or no page, it is `null`.

Fields shared with `data/roster/hbo` have the same names and shapes: `first_release` (YYYY-MM), `premise_from`,
`premise_words`, `animated`, `non_english`. `premiere` keeps the exact day.

**`lead_premise_text`** applies rule 2 to every page. Use it when all texts should come from the same place: sections
run from one sentence to several hundred words, so length and level of detail differ between shows.

**`leaks`** lists words in `premise_text` that name the platform or say that this is a TV show. The text is left as it
is: mask at the classifier, in the same way for both slates. `cast_names` does the same for actors, whom some premises
name in brackets.

**`world`** is set when two shows on this roster name each other as related, or when the lead calls the show part of a
franchise. `related` keeps what the infobox says, including shows from elsewhere.

`status_kind`: `limited` when the list says miniseries (or gives no season count), `running` when listed as current,
`cancelled` only when the show's own page has a sentence saying so (quoted in the evidence), else `ended`. The list
also counts a show as ended after a year without renewal news, so `ended` does not mean that its makers chose to stop.
