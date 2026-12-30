#!/bin/sh
# Run after every rebuild of the map. Needs python3 with numpy, and node.
set -e
cd "$(dirname "$0")/../.."
python3 scripts/space/directions.py
python3 scripts/space/words.py
node scripts/space/check.mjs
