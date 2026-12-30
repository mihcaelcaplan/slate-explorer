# Twists: a show as its parent and one change

`npm run twists -- <step>`. Results and what they mean: `data/twists/README.md`.

| Step | Does |
|---|---|
| `pool` | counts; with `--move` takes the pool branches as they are now and moves `snapshot.json`. Everything else reads the frozen commits |
| `parents` | scores the finder on stated parents and our own `resembles` pairs |
| `pick ask all`, `pick keep "<who>"`, `pick score` | the blind reader chooses among the finder's first fifteen |
| `reader ask / keep` | the same reader for any child and any candidates |
| `words ask <round>`, `words keep <round> "<who>"` | the change in words, real and random parents shuffled |
| `coding book A`, `coding book B`, `coding sort s1 M`, `coding sort s2 M`, `coding keep` | the list of moves, and two blind sorters. Merging the two lists into `M` is done by hand |
| `reliable`, `tests`, `tone`, `outcome`, `critics` | the tests |
| `feel`, `feel ask`, `feel keep "<who>"` | a second finder by tone and treatment, and a reader asked about feel |
| `premiere` | does the opening text of before the premiere predict the run? Then `status`: is it only tense and status words? |
| `vocabulary`, `graph` | the files for others |
| `ask` (`npm run twist`) | a new pitch |

Steps that `ask` write prompts to `data/twists/asked/`. Each goes to a fresh language model that sees nothing else; its answer goes to
`.cache/answers/<same name>.json`, then `keep`.

**The text.** `opening_text`, or the first words of the premise where the opening leaves under 20 words of story. Names, brands, years,
production facts and cast lists out, then 35 words. Both fields find parents equally well (17% and 19% first).
**A parent is strictly earlier**; where only a year is known, an earlier year. **A random parent** is any strictly earlier show.
