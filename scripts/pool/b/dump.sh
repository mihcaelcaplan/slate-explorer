#!/bin/bash
# Streams the English Wikipedia dump (26 GB, 71 files) through dump.py. Three downloads at a time, the most the dump server allows.
# Nothing but the television pages and the table of titles is kept. Finished files are skipped, so it can be stopped and restarted.
set -u; cd "$(dirname "$0")"; export DATE=${1:-20261201}; export D=.cache/dump; mkdir -p $D
export AGENT="slate-explorer/0.1 (small non-commercial research script)"
curl -sS -A "$AGENT" https://dumps.wikimedia.org/enwiki/$DATE/dumpstatus.json -o $D/status.json || exit 1
one() { f=$1; o=$D/$(echo "$f" | sed 's/.*articles\([0-9]*\)\.xml-\(.*\)\.bz2/\1-\2/')
  [ -f $o.tv.jsonl ] && exit 0
  for try in 1 2 3; do
    set -o pipefail
    if curl -sS --fail -A "$AGENT" https://dumps.wikimedia.org/enwiki/$DATE/$f | ${BZ:-bzip2 -dc} | python3 dump.py $o; then mv $o.names.tsv.part $o.names.tsv; mv $o.tv.jsonl.part $o.tv.jsonl; echo "$(date +%T) $f done"; exit 0; fi
    echo "$f failed, try $try"; sleep 30; done; }
export -f one
python3 -c "
import json;f=json.load(open('$D/status.json'))['jobs']['articlesdump']['files']
print(*sorted(f,key=lambda k:-f[k]['size']),sep='\n')" | xargs -P 3 -I{} bash -c 'one {}'
