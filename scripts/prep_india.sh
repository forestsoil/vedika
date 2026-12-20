#!/bin/bash
# Run from the repo root (conda env with geopandas+pyogrio; mapshaper on PATH):
#   bash scripts/prep_india.sh            # all states except wb (wb already built)
#   bash scripts/prep_india.sh ap gj      # chosen states only;  FORCE=1 to rebuild
# Env: SRC=village_boundary_geojson  WORK=$HOME/Desktop/indiavill  MS="mapshaper-xl 8gb"
# Writes: data/<st>_d.geojson, data/<st>_b.geojson, data/<st>_index.json, data/vill/<st>/<district code>.json
set -euo pipefail
SRC=${SRC:-village_boundary_geojson}; WORK=${WORK:-$HOME/Desktop/indiavill}
MS=${MS:-"mapshaper-xl 8gb"}; command -v ${MS%% *} >/dev/null || MS=mapshaper
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$WORK" data/vill
if [ $# -gt 0 ]; then STATES="$*"
else STATES=$(ls "$SRC"/vb_soi_*_geojson.zip | sed 's#.*/vb_soi_##;s#_geojson\.zip##' | grep -vx wb); fi
for st in $STATES; do
  z="$SRC/vb_soi_${st}_geojson.zip"; [ -f "$z" ] || { echo "[MISSING] $z"; continue; }
  if [ -f "data/${st}_b.geojson" ] && [ -z "${FORCE:-}" ]; then echo "[SKIP] $st"; continue; fi
  echo "== $st"
  python3 "$HERE/prep_india_norm.py" "$z" "$WORK/${st}_v.geojson" "data/${st}_index.json"
  $MS "$WORK/${st}_v.geojson" -simplify 15% keep-shapes -o "$WORK/${st}_vs.geojson" precision=0.00001 force
  $MS "$WORK/${st}_vs.geojson" -dissolve d copy-fields=District -o "data/${st}_d.geojson" precision=0.00001 force
  $MS "$WORK/${st}_vs.geojson" -dissolve b copy-fields=d,District,Sub_dist -o "data/${st}_b.geojson" precision=0.00001 force
  mkdir -p "data/vill/$st"
  $MS "$WORK/${st}_vs.geojson" -split d -o "data/vill/$st/" format=geojson precision=0.00001 force
  rm -f "$WORK/${st}_v.geojson"
  du -sh "data/vill/$st" "data/${st}_d.geojson" "data/${st}_b.geojson"
done
echo; du -sh data/vill
