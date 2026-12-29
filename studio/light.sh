#!/bin/sh
# Measure the light on the hero wall again and repack it, keeping the views: ./light.sh ROOM...
cd "$(dirname "$0")"; export PYTHONUTF8=1
for r in "$@"; do
  TAIL=12 ./go.sh $r --mode light | grep -E "rror|DONE|MISSING"
  "/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe" -b --factory-startup -P pack.py -- $r none 2>&1 | grep -E "rror"
done; python index.py; echo LIGHT END
