#!/bin/sh
# Render light fields and 4K views of every room; views that already exist are skipped.
cd "$(dirname "$0")"
for r in ${@:-nordic gallery loft salon bedroom japandi library concrete casa lobby dining bath}; do
  [ -f out/$r/probe.exr ] || TAIL=9 ./go.sh $r --mode light | grep -E "rror|DONE|MISSING"
  TAIL=9 ./go.sh $r --mode final --resume | grep -E "rror|DONE|MISSING"
done; echo BATCH END
