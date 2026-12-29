#!/bin/sh
# ./prev.sh out view width looks room...
o=$1; v=$2; w=$3; l=$4; shift 4; F=""
for r in "$@"; do ./go.sh $r --views $v --width $w --looks $l | grep -E "rror|rooms.py|kit.py|MISSING"; F="$F preview/${r}_$v.jpg"; done
python sheet.py preview/$o.jpg ${COLS:-$#} ${CELL:-480} $F
