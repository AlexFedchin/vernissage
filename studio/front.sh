#!/bin/sh
# Re-render and repack only the front view of rooms: ./front.sh ROOM...
cd "$(dirname "$0")"; export PYTHONUTF8=1
for r in "$@"; do
  rm -f out/$r/front.exr; TAIL=9 ./go.sh $r --mode final --views front | grep -E "rror|DONE|MISSING"
  "/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe" -b --factory-startup -P pack.py -- $r front 2>&1 | grep -E "rror|PACKED"
done; python index.py; echo FRONT END
