#!/bin/sh
# What build.py reads, into scripts/scores/.cache (never in git): the shows' Wikipedia pages from the bulk dump, TVmaze's list, IMDb's two files.
# IMDb allows personal, non-commercial use of these files and no republishing: nothing made from them may be committed.
cd "$(dirname "$0")" && mkdir -p .cache
curl -sf -o .cache/title.ratings.tsv.gz https://datasets.imdbws.com/title.ratings.tsv.gz &
curl -sf -o .cache/title.basics.tsv.gz https://datasets.imdbws.com/title.basics.tsv.gz &
python3 tvmaze.py &
python3 pages.py
wait
