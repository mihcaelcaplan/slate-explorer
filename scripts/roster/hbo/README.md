# HBO roster: one light record per scripted original

`build.py` writes `data/roster/hbo/<id>.json` from two Wikipedia lists (HBO, HBO Max) and each show's own page.
It uses the polite, cached client in `scripts/corpus/wiki.py`, with its own `.cache/` (never committed).

- **No text is written here.** `premise_text` is the Premise, Synopsis or Plot section, or else the lead sentences that say
  what the show is about. Whole sentences, wording unchanged, or `null`. `premise_from` says which, `premise_words` how long.
- `choices.py` holds the few human choices (which lead sentence, which world, how a show ended). Each quotes words
  on the page, and the build stops if they are gone.
- `excluded.json` lists every row left out, with the reason. Rows dated before `--since` are not listed.
- `status_kind` is `judged`. "ended" also covers shows whose page does not say whether they were cancelled; see its reason.
- `non_english` and `animated` are there so a test can leave those shows out. Many non-English ones have no English page,
  so no premise. `first_release` is the first broadcast anywhere, so a co-production may show its UK month.
