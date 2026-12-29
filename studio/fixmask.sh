#!/bin/sh
# Refresh only the wall masks of rooms and repack them: ./fixmask.sh ROOM...
cd "$(dirname "$0")"
for r in "$@"; do ./go.sh $r --mode mask | grep -E "rror|RELIEF|RENDERED"; rm -f ../app/rooms/$r/right.4k.ivf; ./pack_all.sh $r; done; echo MASK END
