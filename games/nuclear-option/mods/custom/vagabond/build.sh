#!/bin/sh
# WIRE=1 draws quick line drawings instead of full renders.
# Rebuild the FS-53 Vagabond from a local Nuclear Option install: ./build.sh ["/path/to/Nuclear Option"]
set -e
cd "$(dirname "$0")"
GAME="${1:-$HOME/.local/share/Steam/steamapps/common/Nuclear Option}"
[ -d .venv ] || { python3 -m venv .venv; .venv/bin/pip install -q -r requirements.txt; }
if [ ! -f stock/rack_outer.pkl ] || [ ! -f stock/brawler.pkl ]; then .venv/bin/python -I tools/extract.py "$GAME/NuclearOption_Data"; fi
mkdir -p out
rm -f out/*.png out/*.svg
blender -b --factory-startup --python-exit-code 1 --python src/build.py > out/build.log 2>&1 || { tail -20 out/build.log; exit 1; }
grep -E '^(CLIP|MESH|GEAR|STORE)' out/build.log
[ ! -f out/wire.svg ] || magick out/wire.svg out/wire.png
STAMP="FS-53 Vagabond v$(cat VERSION)  $(date '+%Y-%m-%d %H:%M')"
for f in out/*.png; do magick "$f" -gravity southeast -pointsize 22 -fill black -undercolor '#ffffffcc' -annotate +12+10 " $STAMP " "$f"; done
echo "$STAMP"
