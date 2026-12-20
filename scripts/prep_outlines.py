#!/usr/bin/env python3
"""Derive data/india_states.geojson and data/india.geojson from the per-state district files (data/<st>_d.geojson,
all SOI/NWIC), so every boundary in VEDIKA comes from one source. Run from repo root, mapshaper on PATH:
   python3 scripts/prep_outlines.py
State labels (property 'state') are taken from the STATES table in index.html so the app needs no change.
The India outline is the dissolve of the states with interior sliver holes (border mismatch between separately
simplified states) filled; islands are kept. Previous 'DISPUTED (...)' strips of india_states.geojson are not reproduced."""
import json, re, subprocess, tempfile, os, sys
S = open("index.html", encoding="utf-8").read()
L = dict(re.findall(r'(\w+):\["[^"]*","([^"]*)"\]', re.search(r"const STATES=\{(.*?)\};", S, re.S).group(1)))
assert len(L) == 36, len(L)
ms = lambda *a: subprocess.run(["mapshaper", *a], check=True, capture_output=True)
with tempfile.TemporaryDirectory() as W:
    parts = []
    for k, lab in L.items():
        o = f"{W}/{k}.json"
        ms(f"data/{k}_d.geojson", "-each", f"state={json.dumps(lab)}", "-dissolve", "state", "-o", o, "format=geojson"); parts.append(o)
    ms("-i", *parts, "combine-files", "-merge-layers", "-dissolve", "state", "-simplify", "8%", "keep-shapes", "-o", f"{W}/states.json", "format=geojson", "precision=0.001")
    ms(f"{W}/states.json", "-dissolve", "-o", f"{W}/india.json", "format=geojson", "precision=0.001")
    st = json.load(open(f"{W}/states.json")); ind = json.load(open(f"{W}/india.json"))
g = ind["geometries"][0] if ind["type"] == "GeometryCollection" else ind["features"][0]["geometry"]
polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
nh = sum(len(p) - 1 for p in polys)
g = {"type": "MultiPolygon", "coordinates": [[p[0]] for p in polys]}
json.dump(st, open("data/india_states.geojson", "w"), separators=(",", ":"))
json.dump({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {}, "geometry": g}]}, open("data/india.geojson", "w"), separators=(",", ":"))
print(f"{len(st['features'])} states; India: {len(polys)} polygons, {nh} interior holes filled", file=sys.stderr)
