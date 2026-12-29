#!/bin/sh
# Pack every rendered room that is not packed yet; waits for rooms that are still rendering.
cd "$(dirname "$0")"; export PYTHONUTF8=1
for r in ${@:-nordic gallery loft salon bedroom japandi library concrete casa lobby dining bath}; do
  until [ -f out/$r/probe.exr ] && [ -f out/$r/close.exr ] && [ -f out/$r/front.exr ] && [ -f out/$r/left.exr ] && [ -f out/$r/right.exr ]; do sleep 15; done; sleep 5
  if [ ../app/rooms/$r/right.4k.ivf -nt out/$r/right.exr ]; then continue; fi
  "/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe" -b --factory-startup -P pack.py -- $r 2>&1 | grep -E "rror|PACKED"; python index.py > /dev/null; echo "ROOM $r"
done; echo PACK END
