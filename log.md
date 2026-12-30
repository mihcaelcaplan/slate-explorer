# Log

## Round one, 30 December 2026

Built by four parallel cloud sessions (two data lanes, app, maps) against `CONTRACT.md`, merged and checked by the
orchestrator. Everything judged in the data is a first draft by one model and **has not been reviewed by a person yet**.
That review is the first thing owed before round two.

### What exists
- **Data:** 24 shows (12 Apple TV, 11 HBO, 1 HBO Max), every season dated, feelings for all 24 (10 split by season),
  characters and ties for 6 shows (36 characters, 38 ties), 3 worlds, 102 makers, 57 relations, 56 claims.
  1,717 evidence tags: 862 fact, 769 judged, 62 said, 24 calculated. Validator: 0 errors, 0 warnings.
- **Tabs:** Roster, Meaning, Time (4D), Feeling, People. One selection, one five-line tooltip, address holds the view,
  notes button, flat twin for both 3D views.
- **Checked by the orchestrator:** the merged app in a browser at desktop and phone size, one show followed through all
  five tabs, no console errors. Fourteen facts compared with the two Wikipedia list pages: none contradicted, several
  only partly visible there (season dates sit on the per-show pages).

### Sanity checks

| Check | Result |
|---|---|
| For All Mankind and Star City are one world | Yes: one world file, and each is the other's nearest neighbour |
| House of the Dragon and A Knight of the Seven Kingdoms: one world, different sizes | Yes: Westeros, size 5 against 3, 8 to 10 episodes against 6. On the map they are nearest only on genre |
| Shrinking and Ted Lasso share a maker | Yes: Bill Lawrence and Brett Goldstein |
| Severance's gap is plain in Time | Yes: February 2022 to January 2025; the dot fades between. No Calendar tab this round |
| Grief high in Shrinking season 1 | Yes: 3, tagged `said` (Lawrence, Collider, March 2023) |
| Succession's strongest ties run through one parent | Yes: the three strongest all run through Logan |

### Discovery questions: first answers, all tentative
- **Do Apple and HBO differ in what they make, or how they arrange it?** Not in what they make, as far as this map can
  see. Neighbours share a platform about as often as chance on every layer; only "character question" is borderline
  (p = 0.047, one of seven tests, so probably noise). No group of shows holds on the whole concept. If there is a
  difference it is in arrangement, which round one has no tab for.
- **Feelings.** Apple's lead feelings are warmth and dread (5 periods each) then longing; HBO's is tension (5 of 17).
  Apple scores higher on hope (1.6 against 1.1) and warmth, HBO on tension and anger. That fits the executives'
  "humanity" line, but the two slates were scored by two different sessions, so the gap may be the scorer.
- **Do executives' words match the roster?** Apple says it has no genre target: the map agrees, in the weak sense
  that Apple's shows do not cluster by genre any more than HBO's.
- **Cancelled shows.** Seven. They score lower on repeatable (2.3 against 3.2) and a little higher on strange
  (3.0 against 2.4), and about the same on size. Three of the seven (Constellation, Sunny, The Idol) were bets on a star. Small sample.
- **Where do the experiments sit?** Unanswered: no show meets the experiment rule (strange 4+, size 1 to 2). The
  strange shows are all mid-sized or large (size 3 to 5). Either the rule is wrong or neither slate runs cheap experiments.
- **Which show would each slate miss most?** Not answerable yet. There is no Remove-one view, and "no role" for
  Severance in 2026 shows the role rules cannot carry this question.

### What did not work
- **Roles.** Severance has no role in 2026, The Last of Us none, Silo none until 2026, Sunny and Constellation never.
  No rule mentions the slate, so a show gets the same role in every slate, against the guide. Nothing is ever an
  experiment. House of the Dragon is not an extender because Game of Thrones is outside the 24.
- **Tie shapes.** All 38 are worded differently, so "the same shape under different genres" finds nothing yet.
- **The 3D picture.** It keeps only 51 to 74% of true neighbours side by side. The neighbour list under the map is
  the useful part; the cloud mostly is not. Seed stability alone proved little: shuffled data also gives stable groups.
- **Layer texts** share phrasing within a lane, and some matches are wording (A Knight of the Seven Kingdoms and
  Shrinking on engine).
- **Spoilers** are hidden in People but not in Feeling or the tooltip. Every tie is hidden by default because a tie
  has one spoiler season for all its lines.
- **Rebuilding the map on this Mac** fails (no onnxruntime build for its Python). The committed `layouts.json` came
  from the cloud session and was built after the last change to layer texts and feelings.

### Ontology: changes made and proposed
Made by the lanes: bets `premise`, `book`, `property`; a `runtime` field; `hands_over_to` calculated from the calendar
only (13 pairs), kept apart from any claim that viewers move.

Proposed, not done:
1. Roles take the slate as an input, and worlds count titles outside the dataset.
2. A fixed short list of tie shapes plus free text; a `self` bond; bonds that change over time; a spoiler season per line.
3. Lead feeling may be a tie. Consider splitting tension into pace and threat.
4. Split "engine" into how a season is built and where new trouble comes from.
5. Fold `book` into `property`.

### Verdict per tab

| Tab | Decision | Why |
|---|---|---|
| Roster | keep | Baseline. Showed the role gaps at a glance |
| Meaning | change | Keep the neighbour list with the shared layer; demote the cloud |
| Time (4D) | change | The year slider and on-air lists teach more than the moving cloud; no drift beyond chance |
| Feeling | keep | The only tab that said something the roster could not, pending a second scorer |
| People | keep | Works; waits on tie shapes to pay off |

### Two directions for round two
**A. Arrangement.** The round's one finding is that the slates do not differ in content, so look at how they are
arranged. Questions: what carries the months between big shows; what does a show do for its slate; what holds the slate
together. Tabs: Calendar, Remove one, Relations. Needs roles rewritten per slate first.

**B. Trust the judgements.** Half the values are judged by one model. Questions: which judgements survive a second
scorer; do relationship shapes repeat across genres; do the feeling differences between slates survive. Work: a second
independent pass on layers, feelings and ties, a fixed list of tie shapes, then a tab that shows only where the two
passes disagree. No new shows.

Recommendation: B first. A builds on scores and roles that have not been checked.

### One idea that is not in the guide
**Blind pairs** (from the maps session). Show two layer texts with no titles, ask a person whether they are alike and
in what way, then reveal the shows and what the map said. It tests the map against a person, and it collects the review
the data needs anyway.

### For the sources doc
- Dead: the AOL pages for Eddy Cue with Ben Stiller, and for Channing Dungey (both 404).
- Refused: both Yahoo pages (Casey Bloys 2023; "Finding the next Succession").
- Now readable and used: the Deadline Bloys interview and the Hollywood Reporter pages listed as unread.
- The MacRumors cost piece names no speaker, so no claim was taken from it.

## After round one: unsupervised passes, 30 December 2026

Not a numbered round: the person steering redirected from hand labels to coordinates found in the data.

- **Patterns (passage clusters).** 1,125 Wikipedia episode-summary passages from 22 shows. Four groups hold, but they
  are kinds of event, not feelings, and mostly track the show: with each show's average removed, no group holds.
- **Rosters.** 118 scripted Apple TV shows; 193 HBO and HBO Max shows since 2015, plus 53 from 2005 to 2014.
  Premise text verbatim from Wikipedia.
- **Discriminator** on 235 shows, scored on unseen pairs (coin 50%). Studio: premise 68%, but year, length, genre and
  format alone 72%; 60% with those removed, 55% by a second model. Cancelled: nothing beyond plain facts. One season
  against three-plus: 73%, but the text knew the outcome (premises grow while a show runs); on the opening 35 words it
  falls to 53%. No signal to build on.
- **Axes that hold:** group or one person; case or closeness; making it or murder. Together about 18% of the
  differences between shows.
- **Generator.** 560 pitches over round 0 and five feedback rounds. The generator has one voice: its pitches read as
  Apple whatever it is told (0.72 to 0.87, against 0.61 for real Apple shows and 0.41 for real HBO shows). Neither the
  studio's name nor its real premises moved it; only the judge's verdicts did. HBO pitches went from 12% to 94% judged
  HBO by round 3 and collapsed from round 2 onto one type; some late pitches are real shows renamed.
- **Lesson.** Position in an embedding of descriptions finds the show, plain facts and Wikipedia's editing history.
  The literature (Toubia et al. 2021, Reagan et al. 2016) measures the shape of the full text over time instead.
- **In progress:** pilot full text (authorised scripts, subtitles as second source) and premiere-time reviews with
  casting facts. No script, subtitle or review text is committed: hashes, counts and derived numbers only.

## Parent plus twist: direction set 30 December 2026, about 02:40 UTC

The person steering set the goal: a machine that proposes the show. Approach: each show is its parents (earlier shows it
descends from) plus a twist (what changed); learn the twists across a wide pool; propose into the empty cells.

Finished and merged before the swarm had data (main 4fe943c):
- **Shapes (maps).** On episode summaries, seasons run 2 to 3% calmer than the same episodes shuffled (53 seasons, three
  models), one effect, gone two episodes apart. No link to studio, cancellation or run length. Arcs and relationships
  are too thin to measure on summaries. Parked until full text and many more shows.
- **Pilots (data-apple).** Sites holding authorised pilots exclude the crawler: 15 scripts from 2 shows, none of the 24.
  Whether the OpenSubtitles secret works is still not reported.
- **Reviews (data-hbo).** 133 premiere-time reviews of the 24 shows, no text stored. After masking, the show explains
  about 9% of review passages (39% for summaries). Read against a plain sentence per feeling, reviews track the hand
  scores for amusement (0.78 to 0.80), dread (0.70 to 0.75) and wonder (0.61 to 0.70); plot text does as well or better
  on wonder, grief, longing and shame. Caution: the hand scores came from language models that may have read the reviews.

What that changed in the approach:
- A twist has two parts, story and tone. Tone becomes a tested coordinate for every show (maps, `data/tone/`).
- Format, length and decade changes are kept apart from story twists, since plain facts did most of the studio work.
- No proposal score rests on order-based shape.
- Casting enters as described profiles of leads from facts (data-hbo, `data/cast/`); never a real person on a proposal.
- Critics' own "X meets Y" comparisons are collected as a second ground truth for parents.

### 03:05 UTC: first proposer, on the roster alone
Merged twists, tone, pilots (subtitles) and the proposer. Propose is a tab; Time is folded into Meaning.
- **Twists.** Subtracting the parent's vector fails (worse than a random parent). Worded twists: two sorters agree 81%
  (chance 9%); two writers agree 69% for the found parent, 55% for a random earlier show. 21 moves in opposed pairs;
  about three in ten real twists fit none. Tone forms no twists of its own. Parent finding cannot be scored yet: four
  stated parents inside the roster. No studio differs in its twists beyond chance.
- **Proposer.** 80 proposals into empty cells. Parent and twist loosen the one voice (0.085 to 0.053, real shows -0.03),
  most of it from the parent; twist against no twist is within noise. Wanted twist read back in 36 of 64. Copy check
  found 40 of 40 disguised real shows; 2 of 80 proposals are copies, 5 too close to the parent, 27 pass every check.
  23 of 117 empty cells are empty because no parent has what the change starts from. Readers see an obstacle in 78 of 80.
- **Pilots.** 182 from the Helsinki research copy of OpenSubtitles (16 of the 24, nothing after 2023); no studio or
  outcome difference in pace, shape or mood. The OpenSubtitles secret is still refused: host must be api.opensubtitles.com.
- **Pools.** A 195, B 934 records from the 1 December 2026 dump, both still reading it. Not merged yet.

### 03:25 UTC: orchestration moved to a cloud session
The orchestrator now runs in the cloud beside the workers, so lanes can report to it directly. Merged data-apple, maps
and data-hbo; pools and twists are still filling and stay unmerged.
- **Pools.** A 643 records from 29 of 71 dump files; B 3,937 from 43 of 71 (BBC 1,204, Netflix 802, ITV 726, Amazon 296,
  Channel 4 242, Disney+ 235). In B, 34% have a stated origin and 220 links run from one show to another.
- **Parents (twists, not merged).** A blind reader finds the stated parent nearly twice as often as closeness does, on
  139 shows with a stated parent. Full pass waits for pool A to pass 1,000 records.
- **Tone (maps).** 1,487 shows read, pool included; two in three readings are "cannot say". Parent and child: 29 pairs,
  too few for a rate (about 160 needed for wonder, 260 for dread). Most stated origins are books or films.
- **Pilots (data-apple).** OpenSubtitles works for search; downloads need the login token and count 20 a day, not 100.
  All 24 core shows now have pilot text, 200 usable pilots in all, 52 English-language shows left. Apple pilots use
  slightly more positive words than HBO's; passes on one word list, misses on the other. Retest when the 52 are in.
- **Reviews and cast (data-hbo).** Critic-named parents for 17 linked shows, 106 pairs. Casting is a partial build of
  22 shows while pages are read from the dump.

### 03:35 UTC: the parent finder works; the parent does not predict the run
Person steering: follow the one signal that beats chance (parents), be creative, add myths as parents. Main now holds
both pools (about 7,400 records; pool B complete, pool A at 59 of 71 dump files with The WB, UPN, Syfy, Comedy Central
and syndication added), casting, the critics' scoring set and the parent graph.
- **Parent finder.** 311 shows with a stated show parent, about 3,700 earlier candidates each: right parent first 15%
  (same genre and nearest year 6%, random 0%), top ten 36%. A blind reader on the finder's first 15: 27% first. The
  reader's own confidence sorts it: "remake or spin-off" 81% right, "that show with a change" 42%, "loose likeness" 7%,
  and it calls 75% of all shows a loose likeness. Most found parents are neighbours, not ancestors.
- **Outcome.** 2,461 shows 1980 to 2021, ran 3+ seasons, against network, period and genre, held out. Parent ran 3+:
  child 37% against 32% expected (score 0.61 to 0.62; random parent nothing). With the child's own opening text in
  first (0.645) the parent adds +0.001. Years between, number of earlier children: nothing. Same network as parent:
  35% against 30%, one test of several. Stated links alone: spin-offs 42% against 27% (n=53), novels 11% against 30%.
  Decision: no proposal is scored on its parent's run.
- **Open.** Whether the opening text's 0.645 is real or written after the fact: pool B fetches pages as they stood
  before premiere for about 500 shows, twists scores on those.
- **Critics' parents (data-hbo).** 113 pairs from 39 shows, 51 usable. Critics and Wikipedia mostly name different
  parents: Wikipedia states descent, critics say what a show is like to watch (tone in 20 of 30).
- **Casting.** 312 shows by kind of lead; close stories agree on "lead from film or not" 59% against 53% by chance.
  Proposals show kinds only.
- **Pilots closed** at 200 (person's decision). Apple pilots use more positive words than HBO's, 0.35 to 0.46 SD,
  borderline. Claims resting on sites that exclude the crawler stay (person's decision).
- **Started.** Myths lane (comparative myths as masked pilot premises, a third kind of parent); objection-and-rewrite
  round on the 80 proposals; film and book parents for tone; natural experiments on stated remakes and spin-offs.

### 03:50 UTC: twists rebuilt on the wide pool; the person steers toward the maps
- **Vocabulary.** 21 moves became 33, 24 hold; a move is not a genre in disguise (10% against 10%). 13% of real twists
  fit none. Only 3 usable empty cells against about 1 by luck: nothing may be sold as "nobody has done this". Moves do
  not predict run length; networks do not differ in moves. Withdrawn: writers agreeing more on a real parent.
- **Critics' parents.** Finder 1 of 26, reader 2 of 23: it finds like premises, not what a show feels like. A second
  finder for feel is being tried.
- **Tone.** 287 stated pairs: a child keeps its parent's wonder (87%) and dread (97%); a same-genre stranger agrees
  less than half as well. Opposite tone is the rare move.
- **Casting.** Shape for 252 of 312 shows. English-language live action since 2019: little-known ensemble HBO 13 of
  97, Apple 1 of 97. A lead; plan for 11 networks fixed before looking.
- **Rewrites.** Told the objection, it goes in 56 of 78 (1 of 40 untold); twist read-back falls 45 to 26. Guarding the
  twist halves that. Read-back itself loses 10 of 45 with nothing changed.
- **Person steering, after using the UI:** only Meaning and Feeling work; they see their own taste in Meaning's PCA
  and want more of the corpus there; proposals give them little; Feeling needs a better viewer. Proposal generation
  stopped. Maps puts the wide pool into Meaning; app builds taste marking and nearest-unmarked; a new lane rebuilds
  the Feeling viewer; myths become a layer on the map. A built copy of the app is kept as an artifact.
- **Running.** Pages as they stood before premiere, 558 shows at about 2 a minute, to test whether opening text
  predicts the run or was written after it.

### 05:40 UTC: the run-length question is closed; the maps are what the person uses
- **Premiere-time test.** 150 pages fetched as they stood before premiere, 88 usable. Text from before the premiere
  scores 0.52 to 0.53 (coin 0.5), today's text on the same shows 0.54 to 0.55, plain facts 0.60. The earlier 0.645 was
  text plus facts; text adds nothing to facts from either date. Too few to rule out a small effect; not worth the
  further fetch. Whether a page existed before premiere scores 0.57 (attention, not content). No proposal is scored on
  a predicted run.
- **Stated lineage (data-apple).** Spin-offs ran 3+ seasons 48% against 29% expected (n=100); remakes 21% against 32%
  (n=48, not established). Parent's run, gap in years, shared makers: nothing.
- **Feel finder (twists).** Null: 35 masked words of plot do not carry how a show feels. Critics' parents on the
  complete pools: finder 0 of 30 first.
- **Casting (data-hbo).** Across 13 networks it is Apple, not streamers: little-known ensemble 1% against 12% at other
  streamers; HBO is ordinary. About two fifths of the gap is subject (Apple makes few teen-led shows: 1 of 98 against
  42 of 438); among adult-led shows the gap is smaller and not certain. Cast shape does not predict a second season.
- **Myths.** 506 stories, 40 traditions, masked pilots. As parents: null (2% of readings). As regions: 8, one draws
  shows beyond chance ("children bound by family duty and marriage"). 88 stories marked ask_first stay out.
- **Meaning.** Pool shows come in through five layer texts written by Sonnet, not 35 masked words: nearest-20 for a
  maker's hidden shows 44% against 16% on a 151-show trial. 1,087 shows on the map, 1,500 planned, then a myths layer.
  Taste marking and a "For you" list are in; not a recommender (misses about 9 in 10 on stand-in sets).
- **Feeling.** New viewer: map of ten-petal flowers, by lead, compare, slates, table. No scores changed.
- **Pools final.** A 3,835, B 6,254. Usage limit stopped maps, pool B and myths at about 04:10; restarted 05:32.

### 17:30 UTC: one map, a Space tab, and two scores for each show
- **Direction (the person's).** Everything happens in Meaning; feeling projects onto it. Proposals are put away. Light checks only.
- **Data.** Pool A 4,745 shows after new networks (CBC, Adult Swim, PBS and others) and 908 more Netflix shows; the map holds
  4,654. Wonder and dread are read for 3,238 of them by a model. Myths: 663 stories, 574 on the map; ask_first ones stay out.
- **Meaning.** Titles by zoom like a map, borders (SVM or a small net), neighbours of a pinned show, compare with movement,
  years, slate bubbles, saved groups, right-click menus. New bar: Find, Placed by, Colour, Filters, Look, Add, Analyse, Fit.
- **Space.** A pinned show at the centre: turn twelve axes, change the layer and watch who stays, same move, between two.
  After every map rebuild run `sh scripts/space/build.sh`, then `node scripts/space/check.mjs`.
- **UI review.** Three passes in docs/ui-review.md. Not tried: a real phone, a screen reader.
- **Scores.** Two for each show, critics and audience, never blended (the person's word). Critics: Rotten Tomatoes and
  Metacritic as the show's Wikipedia page quotes them, seasons averaged first. Audience: TVmaze (CC BY-SA) in the repo;
  IMDb allows personal use and no republishing and the repo is public, so IMDb is added only to a private build by
  `scripts/scores/private.py dist-N`, and never committed. Order: `scripts/scores/fetch.sh`, `build.py`, `scripts/map/layers.py`.
