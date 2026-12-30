# Parents and twists

**Rebuilt on the wide pool.** Snapshot: `snapshot.json` (pool-a c93d697, pool-b c4351dd) and the roster: 7,299 shows, 5,544 with
enough story text. 1,000 of them have a worded twist: the usable roster, every show with a stated parent, an even draw of the rest
since 1990. The WB, UPN and Syfy came later and are not in.

| File | What is in it |
|---|---|
| `vocabulary.json` | 33 moves: `id`, `name`, `description`, `axis`, `kind` (`story` or `format`), `needs` (what the parent must have), `drawn_up_by`, `holds`, `tests`, `examples`. The last entry, `unlisted`, is the twists no move fits |
| `shows.json` | the 1,000 shows: `parents[]` with `how` (`stated`, `read`, `found`), `twist` (`id`, `clear`, `sentence`, `move`, `keeps`), `plain_changes` (format, language, decade, genre), `tone_change` |
| `graph.json` | a parent for 5,511 shows, keyed on Wikipedia address, with the reader's `confidence` 0 to 3. **Take examples of "parent plus twist" from 2 and 3** |
| `grid.json` | parent kind by move: `shows`, `both_readers`, `expected`, `p`, `needs`, `state`. Read `empty_cells_against_luck` first |
| `studios.json` | each network's moves and parent kinds against the same years in the pool |
| `parents.json`, `picks-score.json`, `critics.json` | how often the right parent is found, on three answer keys |
| `reliable.json`, `tests.json`, `tone.json`, `outcome.json` | the tests behind the statements below |
| `statements*.json`, `books.json`, `codes.json`, `picks.json`, `asked/` | the raw judged material and the exact prompts. In `books.json`, `M` is the list in use; `A1`, `B1`, `M1` are the roster's |

**For a new pitch:** `npm run -s twist -- pitches.json [--out file]` with `[{ "id", "text", "genres"?, "parent"?, "move"?, "twist_id"? }]`.
Without `move` you get `to_write` (ask a fresh model, keep its `move`); with it you get `to_sort` (ask a fresh model, keep the id as
`twist_id`). The quick guess given meanwhile is right about 1 time in 4. If the pitch was built from a parent and a move, pass both ids.
**The blind parent reader on any list** (shows, myths): `npm run twists -- reader`, usage in `scripts/twists/reader.py`.

## What holds
- **The reader beats the finder.** Right parent first, on 310 shows with a stated one: reader 27%, finder 15%, same genre and nearest
  year 6%, random 0%. When the reader says "looks like a remake or spin-off" it is right 81% of the time, "that show with a change" 42%,
  "loose likeness" 7%. It calls three shows in four a loose likeness.
- **Moves can be told apart.** When two sorters both name a move they agree 84% of the time (4% by chance). 24 of 33 hold: the sorters
  agree at least 6 times in 10, five or more different parents, no genre has half of it.
- **A move belongs to no genre or decade.** Genre, year and format of child and parent name it no better than chance (10% against 10%).
- **Real parents call for another mix of moves than random ones** (p < 0.001): less "ordinary turns dangerous" and "the impossible goes".

## What does not
- **Subtracting vectors.** Against the real parent the differences cluster worse than against a random show, on both passes.
- **Clustering the worded moves.** Real and random parents cluster alike (0.41 and 0.37 on the second model).
- **Writers do not agree more about a real parent than a random one** (48% and 51% same move). An earlier version said they did; that
  came from the shorter roster list and is withdrawn.
- **Studios do not differ in the moves they buy** (p = 0.59, 12 networks). They differ in the kinds of parent, and that is the genre
  of their shows: with the child's genre held fixed it goes (p = 0.77).
- **The parent's run** predicts nothing once the child's own text is known. No move goes with longer or shorter runs (352 shows).
- **Does the opening text predict the run?** Weakly on today's pages: 0.60 alone, 0.64 with network, period and genre, against 0.61 for
  those facts alone (2,461 shows, 0.5 is a coin). Tense and status words are not the cause: without them it is the same. On pages as
  they stood before the premiere (`premiere.json`, 88 usable of 150 fetched) it scores 0.52 to 0.53, and today's text of the same 88
  shows 0.54 to 0.55. All four ranges run from about 0.42 to 0.65, so this **neither confirms the signal nor kills it**. Text adds
  nothing over the plain facts there. Do not build on it.
- **Tone** forms no twists of its own.
- **Critics' parents are not found.** Of 26 shows, the finder puts a critic's parent first for 1. It finds like premises, not what a
  show feels like to watch.
  Same picture on the complete pools (`critics-complete-pools.json`, 7,989 usable shows, 30 children): the finder puts none first. The
  stated test there covers 554 shows: finder first 13%, same genre and nearest year 5%.
- **A "feel" finder does not find them either** (`feel.json`: tone, genre and treatment instead of premise). Right parent in its first
  fifteen: critics' 12% (premise finder 8%), stated 26% (premise finder 40%). Tone alone is close to useless. With the right parent
  put on a list of fifteen, a reader asked about feel picks a critic's parent 5 times in 26 and one asked about premise 6 in 26 (chance:
  under 2). So there is no basis yet for a second, "feel" parent: 35 words of plot do not carry how a show feels.

## The empty cells
Three: science fiction told another way (parody, interviews), a crime parent whose ordinary troubles turn dangerous, a drama parent
whose drifting lead takes charge. Luck alone would leave about one (p = 0.06). **Treat them as leads, not gaps in the market.** The crime
one makes little sense, since a crime parent rarely starts from ordinary life: check `needs`. Four comedy cells are `thin` and
rest on more shows: parent comedies rarely become personal (3 against 11 expected), single-plot (4 against 10), told from the side (2
against 7) or told from the beginning (2 against 7).

## What cannot be trusted
- Everything judged comes from language models of one family. Their agreement is not agreement with people, and nobody has checked it.
- Most parents are neighbours, not ancestors. Only a stated parent, or confidence 3 and partly 2, points at descent.
- Texts are 35 masked words from pages written after the fact.
- Sorters differ on when to say "no move fits" (43% and 14% of real twists; both, 13%).
- A cell usually holds under ten shows.
