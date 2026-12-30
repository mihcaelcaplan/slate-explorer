# Myths: a third kind of parent, and a layer on the Meaning map

663 stories from 40 traditions, each summarised in a writer's own words from one Wikipedia page (bulk dump, 1 December 2026) or one
public-domain book, and restated as the opening situation of a series, with names and masked. Everything written is `judged`: writers and
readers here are language models of one family, and their agreement is not agreement with people.

## The comparative backbone (second pass, 30 December 2026)
| File | What is in it |
|---|---|
| `motifs.json` | 68 motif families: name, description, traditions, and their stories, each `stated` (a page says so, linked) or `inferred` |
| `links.json` | pairs of stories from different traditions: 122 `stated` by a page, 131 `inferred` by us. `show` is false where a story is `ask_first` |
| `lenses.json` | 12 scholars' schemes: who, what it says, the main objection. Four were read into the stories in this pass (Campbell, Raglan, Propp, Dumézil), Booker in the first |
| `regions.json` | 12 regions, drawn from shared motifs and from what the stories are about, named from their summaries. `regions-1.json` holds the first eight |
| `map.json` | **for the map**: families, regions, and every story with its regions (soft), motifs, lens readings, five layer texts |
| `motif-shows.json` | for each family its 24 nearest shows; for each show up to three families. Positions follow `public/data/pool-shows.json`: **rebuild when that changes** |

- **1,140 memberships**, 272 of them stated by a page. 52 families span five traditions or more. 110 stories have no family, which is allowed.
- **334 of the first 506 stories changed region.** The number of regions and the weights (0.4 on motifs) were chosen by looking, and the borders are soft.
- **A stated link** means the page makes the comparison. Often it is one scholar's suggestion, not agreed fact. The 45 sentences behind "same story" and ten others drawn at random were read back against the claim and held.
- **A lens is one scholar's reading.** For Müller, Lévi-Strauss, Eliade and Witzel the pages read gave no clear objection to the theory, and the file says so.
- **Shows and motifs are matched by closeness in words** on engine, question and theme. It is not a claim that a show comes from a story, and nothing
  in this pass was tested. Families about how the world came to be are kept off show cards. 174 of 3,746 shows have none close.
- **Read:** 153 comparative pages, the stories' own pages, and five books from Project Gutenberg (West African, South African and Jamaican
  tales, two Jataka books). Collectors of colonial times wrote four of the five; each record's `care` says so. Tales over 1,500 words were read without their middle.
- **Not filled:** Navajo and Pacific Northwest, because `ask_first` stories are never shown. Hittite, Ugaritic and their neighbours only reached 10: few such pages exist.
- **Left out:** Thomas the Rhymer (its writer's record was incomplete); two families with under three stories.

Order: `mentions.py` · `motifs.py ask`, `keep` · `extra.py fetch`, `ask`, `keep` · `mentions.py` · `motifs.py ask2`, `keep` · `tags.py lenses`, `ask`, `keep` ·
`parents.mjs file` · `backbone.py regions`, `build`.

# The first pass
The numbers below are for the first 506 stories and eight regions.

| File | What is in it |
|---|---|
| `<tradition>/<id>.json` | the record: `summary`, `people`, `period`, `care`, `codes` (only those the page states), `labels`, `pilot.named`, `pilot.masked`, `evidence` |
| `_dropped.json` | every title tried and not kept, with the reason |
| `parents.json` | for the proposer: `shows` has the shape of `source().shows` in `scripts/propose/source.mjs`; merge it in. **Leave out entries with `myth.ask_first`** |
| `regions-1.json` | influence as regions of related stories in one space with the shows, with the controls. Not a list of single myths |
| `layers.json`, `map-check.json` | the layer texts alone; whether they put myths and shows in one space |
| `reliable.json`, `tests.json`, `answers.json` | two writers compared; the scores; the readers' raw answers |
| `asked/`, `pilot/` | what every writer and reader was shown; 24 test pitches (**fiction**) with their checks |

## Care
`standing` and `care` say whether a tradition is living and what the page says is sacred or restricted. That is this lane's caution, not a
ruling by any community. 89 stories carry `ask_first`: those of Aboriginal Australian, Navajo, Pacific Northwest, other Native North
American, Māori, Hawaiian, Ainu and Ryukyuan peoples, pages that mention restriction, and one about the remembered deaths of real enslaved
people. They are here to be read and compared, not to be made into a show without asking.

## What came out (30 December 2026)
**Two writers** (60 pages, blind to each other): same view on whether there is a story 98%; Booker plot 80% (chance 16%); the second
writer's masked opening finds the first's among 506 in 96%.

**a. Do readers pick a myth as a show's parent? No.** 120 shows, two readers (two different models), 16 earlier stories each: 4 near shows, 4 random
shows, 4 near myths, 4 random myths. A myth was picked in 2% of readings (50% if picked at random), a near one 2 times and a random one 3. The readers
work: same story 76% of the time (chance 6%), and the stated parent show in 67% of 32. By kind only fantasy stands out, 9% of 17 shows,
too few to lean on. Of three shows with a stated myth or cycle, one reader found it once. *Not a fair race:* near shows are the nearest
of thousands, near myths of 506, and the myths are told in a model's register, the shows in Wikipedia's.

**b. Regions.** Eight, crossing traditions (0.03) and Booker's plots (0.04; 0 is chance, 1 the same grouping). A show's five nearest myths do
sit together (0.40, 0.14 in random groupings). Against random groups several regions stand out, but any tight group does. Against
equally tight random groups one is left: **children bound by family duty and marriage** (pull 1.38; comedy, romance and teen shows gather
there). None is clearly avoided. The two that lean away, in all three models but within that harder control, are **gifted youth of hidden birth
proves himself** and **outcast youths and unwilling brides at sea** (the most Māori stories): the places to look for the untouched.
Blind readers put a show in its measured region 38 and 44% of the time (chance 14%), mostly as a loose fit. The borders are soft: regrouping
without a fifth of the stories agrees 0.56 (dealt-out numbers 0.39), and two of the three models agree on pull only 0.33.

**c. Labels against the moves: they cut across.** On the rebuilt list of 33 moves, 240 changes from a myth to a show: Booker's plot, Thompson's
chapter and the journey shape say nothing about the move (p 0.17 to 0.87). Weak test: the two sorters agree only 32% of the time (8% by
chance), which leaves 60 pairs. The earlier 21-move list gave the same answer (p 0.43 to 0.94, 82 pairs). The sorters find no move for 12% and 37% of
changes now, against 45% and 59% on the old list. The labels do describe stories: nearest stories share one more often than chance
(Booker 0.29 against 0.18). Tale types cannot be tested: 72 records have one and 58 of those are tales of magic.

**d. Pilot** (dropped from the brief after it was written; kept as a record). 12 pitches from myths, 12 from shows, same writer model, moves of the same list. Not more varied (0.65 both; real shows 0.65). **Voice is no better:** 0.089 from
myths, 0.063 from shows, -0.03 for real shows, lower is better; the gap could be chance (p 0.10). Copies: none of 12 from myths, 1 of 12
from shows, and all 8 disguised real shows caught. Tone read back 11 of 12 in both. So a myth parent buys distance from existing shows,
not a looser voice. `match.md` drew twelve traditions from the regions shows gather around least.

## On the Meaning map, and "your taste sits near these stories"
All 506 have the five layer texts a show has, by the maps lane's brief word for word, written by Claude Sonnet.
- **Same template, still two crowds.** With all five layers 16% of a myth's ten nearest are shows (77% if kind did not matter). So the gap
  is what the stories are set among, not how they are told. Without `hook` and `genre`, which carry the setting, it is 35%, and 48% with each kind
  measured from its own middle. Use **engine, character question and theme** to compare across kinds.
- **The regions hold there**: nearest stories share one 0.41 of the time (0.13 dealt out), in all three models. Tradition counts for less (0.13).
  Regrouping from these texts would draw other borders (0.17 alike), so the regions are one reading of the space, not the only one.
- **The measure agrees with readers.** 60 shows, two blind readers: they choose the measured region 42 and 47% of the time (chance 14%, p < 0.001) and one
  of its first two 68 and 67%. They agree with each other 55%. Most fits are loose.

`scripts/embed/.venv/bin/python scripts/myths/map.py taste severance silo pluribus` prints the regions nearest to a set of liked shows, against
how usual each region is, with example stories. Trust the region, not the single story: only the region was tested, and no person's taste has been.

## Blocked or missing
Not worked around: the ATU database at mftd.org (its certificate names another host), sacred-texts.com (403), the Alberta copy of Thompson's
index (404). So codes are what Wikipedia states, unchecked. Ashliman's folktexts index opens but was not used. Three of eight parent
readers were refused by the session's permission check, so two of four sheets were not read twice and are not scored.
Thin on Wikipedia: Akan and Pacific Northwest (5 each), Caribbean (6), Navajo and southern African (7).

## Run it again
Python from `scripts/embed/.venv`; `TWISTS_ROOT` at a checkout of `lane/twists` until that is merged (numbers here: dd7a61e).
`scripts/myths/fetch.py` · `ask.py write`, `second`, then `keep` · `tests.py pool`, `regions`, `pick`, `place`, `twists`, `sort`, `score`, `voice` · `layers.py ask`, `keep` ·
`node scripts/myths/parents.mjs file`, `match`, `prompt`, `collect`, then `scripts/propose/voice.py`. (`voice` gives 0.091 and 0.068: the twists branch masks slightly differently.)
Wikipedia's own wording stays in the ignored work folder.
