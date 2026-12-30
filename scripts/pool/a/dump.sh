#!/bin/bash
# Streams Wikipedia's bulk dump through dump.py, two downloads at a time (the server allows three per address, and another
# session may share ours). Nothing large is kept. Finished files are skipped, so it can be stopped and started again.
set -u; cd "$(dirname "$0")"; export DATE=${1:-20261201} D=.cache/dump; mkdir -p $D
export AGENT="slate-explorer/0.1 (small non-commercial research script)" BZ="$(command -v lbzip2 || echo bzip2)"
curl -sS --fail -A "$AGENT" https://dumps.wikimedia.org/enwiki/$DATE/dumpstatus.json -o $D/status.json || exit 1
one() { f=$1; o=$D/$(echo "$f" | sed 's/.*articles\([0-9]*\)\.xml-\(.*\)\.bz2/\1-\2/')
  [ -f $o.tv.jsonl.gz ] && exit 0
  set -o pipefail
  for try in 1 2 3 4; do
    if curl -sS --fail -A "$AGENT" https://dumps.wikimedia.org/enwiki/$DATE/$f | $BZ -dc | python3 dump.py $o; then
      mv $o.redir.tsv.gz.part $o.redir.tsv.gz; mv $o.tv.jsonl.gz.part $o.tv.jsonl.gz; echo "$(date +%T) $f done"; exit 0; fi
    echo "$(date +%T) $f failed, try $try"; sleep $((30 * try)); done; }
export -f one
python3 -c "
import json;f=json.load(open('$D/status.json'))['jobs']['articlesdump']['files']
print(*sorted(f,key=lambda k:f[k]['size']),sep='\n')" | xargs -P 2 -I{} bash -c 'one {}'
