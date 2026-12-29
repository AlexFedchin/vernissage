#!/bin/sh
# usage: ./go.sh ROOM [render.py args]
cd "$(dirname "$0")"
"/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe" -b --factory-startup -P render.py -- "$@" 2>&1 | grep -Ev "^Fra:|^$|Saved:|HIPEW|DeprecationWarning|compositing_node_group|^\s*$|render +\|" | grep -Ei "error|Traceback|File|MISSING|BUILT|RENDERED|CAL|DONE|line|ASSET|exception|warn" | tail -${TAIL:-40}
