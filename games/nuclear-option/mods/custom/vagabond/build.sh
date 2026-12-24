#!/bin/sh
# Rebuild the Vagabond from a local Nuclear Option install: ./build.sh ["/path/to/Nuclear Option"]
set -e
cd "$(dirname "$0")"
GAME="${1:-$HOME/.local/share/Steam/steamapps/common/Nuclear Option}"
[ -d .venv ] || { python3 -m venv .venv; .venv/bin/pip install -q -r requirements.txt; }
if [ ! -f stock/smallfighter1.pkl ]; then .venv/bin/python -I tools/extract.py "$GAME/NuclearOption_Data"; fi
if [ ! -f stock/vortex_pose.pkl ]; then .venv/bin/python -I tools/vortex_pose.py "$GAME" > stock/vortex_pose.log; fi
mkdir -p out
blender -b --factory-startup --python-exit-code 1 --python src/build.py > out/build.log 2>&1 || { tail -20 out/build.log; exit 1; }
grep -E '^(CLIP|MESH)' out/build.log
