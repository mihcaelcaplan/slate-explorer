# Myths: a third kind of parent

506 stories from 40 traditions, each summarised in a writer's own words from one Wikipedia page (bulk dump, 1 December 2026) and
restated as the opening situation of a series, once with names and once masked. Everything written is `judged`: writers and readers
here are language models of one family, and their agreement is not agreement with people.

| File | What is in it |
|---|---|
| `<tradition>/<id>.json` | the record: `summary`, `people`, `period`, `care`, `codes` (only those the page states), `labels`, `pilot.named`, `pilot.masked`, `evidence` |
| `_dropped.json` | every title tried and not kept, with the reason |
| `parents.json` | for the proposer: `shows` has the shape of `source().shows` in `scripts/propose/source.mjs`; merge it in. **Leave out entries with `myth.ask_first`** |
| `regions.json` | influence as regions of related stories in one space with the shows, with the controls. Not a list of single myths |
| `reliable.json`, `tests.json`, `answers.json` | two writers compared; the scores; the readers' raw answers |
| `asked/`, `pilot/` | what every writer and reader was shown; 24 test pitches (**fiction**) with their checks |

## Care
`standing` and `care` say whether a tradition is living and what the page says is sacred or restricted. That is this lane's caution, not a
ruling by any community. 88 stories carry `ask_first`: those of Aboriginal Australian, Navajo, Pacific Northwest, other Native North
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

**c. Labels against the 21 moves: they cut across.** 240 changes from a myth to a show, two sorters (76% agreement, 29% by chance). Booker's
plot, Thompson's chapter and the journey shape say nothing about the move (p 0.43 to 0.94), but only 82 pairs had an agreed move, so a small link could be
missed. No move fits 47% of changes from a near myth and 43% from a random one: the list was drawn from show to show and is too
narrow here. The labels do describe stories: nearest stories share one more often than chance (Booker 0.29 against 0.18). Tale types
cannot be tested: 72 records have one and 58 of those are tales of magic.

**d. Pilot.** 12 pitches from myths, 12 from shows, same writer model, moves of the same list. Not more varied (0.65 both; real shows 0.65). **Voice is no better:** 0.089 from
myths, 0.063 from shows, -0.03 for real shows, lower is better; the gap could be chance (p 0.10). Copies: none of 12 from myths, 1 of 12
from shows, and all 8 disguised real shows caught. Tone read back 11 of 12 in both. So a myth parent buys distance from existing shows,
not a looser voice. `match.md` drew twelve traditions from the regions shows gather around least.

## Blocked or missing
Not worked around: the ATU database at mftd.org (its certificate names another host), sacred-texts.com (403), the Alberta copy of Thompson's
index (404). So codes are what Wikipedia states, unchecked. Ashliman's folktexts index opens but was not used. Three of eight parent
readers were refused by the session's permission check, so two of four sheets were not read twice and are not scored.
Thin on Wikipedia: Akan and Pacific Northwest (5 each), Caribbean (6), Navajo and southern African (7).

## Run it again
Python from `scripts/embed/.venv`; `TWISTS_ROOT` at a checkout of `lane/twists` until that is merged (numbers here: dd7a61e).
`scripts/myths/fetch.py` · `ask.py write`, `second`, then `keep` · `tests.py pool`, `regions`, `pick`, `place`, `twists`, `sort`, `score`, `voice` ·
`node scripts/myths/parents.mjs file`, `match`, `prompt`, `collect`, then `scripts/propose/voice.py`. (`voice` gives 0.091 and 0.068: the twists branch masks slightly differently.)
Wikipedia's own wording stays in the ignored work folder.
