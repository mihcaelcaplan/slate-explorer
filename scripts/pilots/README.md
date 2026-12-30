# Pilot scripts: full text in, numbers out

The scripts are copyrighted. **Their text is never committed**: PDFs, parsed text and vectors live in `.cache/`, which git
ignores and which is rebuilt by running the steps again. `data/pilots/` holds addresses, hashes, counts and measures.

```
python3 scripts/pilots/fetch.py                                    PDFs named in sources.json (needs pdfinfo)
python3 scripts/pilots/parse.py                                    scenes, speakers, dialogue, action (needs pdftotext)
scripts/embed/.venv/bin/python scripts/pilots/measure.py           paths and arcs, against shuffled scenes
python3 scripts/pilots/coverage.py --hbo-roster data/roster/hbo    what was looked for and what was found
```
The Python environment is the one `npm run embed` makes.

## Which scripts may be used
Only files listed in `sources.json`, each with a page that shows who allowed publication. `fetch.py` also reads the
host's robots.txt and skips a host that excludes any of Claude's crawlers by name, whatever name the script itself
sends. That rule removes Deadline, Variety, The Hollywood Reporter, IndieWire, BBC Writersroom and the Writers Guild
Foundation, which hold most of the authorised pilots. `seen_elsewhere.json` lists what a search engine shows there.

**Adding scripts by hand.** A person who has lawfully obtained a script can save it as `manual/<id>.pdf` (ignored by
git) and add a line to `sources.json` with `"manual": true` and the same rights fields. Everything after the fetch works
the same. Check the site's own terms on text analysis first; that is a person's decision.

## Parsing and its quality
Lines are told apart by their distance from the left edge in the PDF. A number printed in both margins marks a scene,
also without INT or EXT. `parse.json` gives per script: words that could be placed, words in the expected column, scene
numbers out of order (some scripts really are renumbered), scenes with a number but no INT/EXT, and speeches by names
heard once (often a misread cue). `passed` needs over 97% of words placed, over 95% in column, under 10% in the last one.
Known weakness: two people speaking side by side come out mixed or unplaced.

## Measures
Definitions and sources are at the top of `measure.py`. What to keep in mind:
- **One test, not two.** Shuffling keeps the first and last scene in place, so the shortest path is unchanged and speed and
  circuitousness rise and fall together. **Volume ignores order**, so shuffling cannot test it.
- **Slower than shuffled is a low bar.** It says that neighbouring scenes are more alike than distant ones, which shared
  places and characters bring about in any script. It is not evidence of a designed shape.
- With fewer scenes than the vectors have dimensions, the ellipsoid lives in the points' own subspace, as in the paper.
  Volumes of scripts with different scene counts then compare poorly.
- **Arcs are below their authors' minimum** (10,000 words per window; a script has about that many in all).

## First results (15 scripts, 2 shows, both HBO limited series)
- Every script moves in shorter steps than the same scenes in random order, by scene and by 250-word window, in both models.
- Among neighbouring scenes that share no speaker and no place word, 7 of 15 still do; in both models that holds for
  four of the five Chernobyl scripts and for few of Station Eleven's. Much of the first result is shared cast and setting.
- A slow emotional shape beats random order in 2 of 15 scripts with both word lists (chance: under 1), in neither pilot.
- Volume follows the number of scenes, so compare it only between scripts of like length.
- Two shows cannot say anything about studios, success or status.
