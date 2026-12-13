#!/usr/bin/env python3
"""Run from repo root: python scripts/prep_darjiling_v8.py
Reads the four zips in raw/, writes data/{india,india_states,wb_state,wb_districts,villages_darjiling}.geojson
Needs: geopandas"""
import re, os, sys, zipfile
import geopandas as gpd

RAW = "raw"
def rd(name):
    p = f"{RAW}/{name}"
    if not os.path.exists(p): sys.exit(f"missing {p}")
    names = zipfile.ZipFile(p).namelist()
    print(f"\n{name} contains: {names[:12]}")
    pick = [n for n in names if n.lower().endswith((".shp", ".gpkg", ".geojson", ".json", ".kml", ".gml"))]
    if not pick: sys.exit(f"{name}: no vector file inside (see list above)")
    g = gpd.read_file(f"zip://{p}!{pick[0]}")
    if g.crs is None: sys.exit(f"{name}: no CRS")
    g = fix_soi(g.to_crs(4326), name)
    print(f"\n{name}: {len(g)} rows, cols = {[c for c in g.columns if c != 'geometry']}")
    return g

# SOI legacy font codepoints -> Unicode, from scripts/soi_unicode_map.csv (built by rendering the SOI fonts' glyphs)
import csv
_here = os.path.dirname(os.path.abspath(__file__))
SOI = {ord(r["soi_char"]): r["unicode_char"] for r in csv.DictReader(open(os.path.join(_here, "soi_unicode_map.csv"), encoding="utf-8"))}
LEFT = re.compile(r"[_`~{}\[\]$%&*+=]")
def fix_soi(g, label):
    for c in g.columns:
        if c != "geometry" and g[c].dtype == object:
            g[c] = g[c].map(lambda x: x.translate(SOI) if isinstance(x, str) else x)
            bad = sorted({x for x in g[c].dropna().astype(str) if LEFT.search(x)})
            if bad: print(f"  {label}.{c}: unmapped SOI marks in {len(bad)} values, e.g. {bad[:8]}")
    return g

def col(g, pat):
    for c in g.columns:
        if c != "geometry" and re.search(pat, c, re.I): return c

def save(g, name, tol):
    g = g.copy()
    g["geometry"] = g.geometry.simplify(tol, preserve_topology=True)
    g.to_file(f"data/{name}", driver="GeoJSON")
    print("->", name, len(g), "features", round(os.path.getsize(f"data/{name}")/1e6, 2), "MB")

os.makedirs("data", exist_ok=True)

india = rd("india_outline.zip")
save(india[["geometry"]], "india.geojson", 0.02)

states = rd("india_state_outline.zip")
sc = col(states, r"state|st_nm|name")
wbs = states[states[sc].astype(str).str.contains("bengal", case=False)]
print("WB matches:", list(wbs[sc]))
if wbs.empty: sys.exit(f"no West Bengal in column {sc}")
wbs = wbs[wbs[sc].astype(str).str.strip().str.lower().isin(["west bengal", "westbengal"])] if len(wbs) > 1 else wbs
wbs = gpd.GeoDataFrame(geometry=[wbs.union_all()], crs=4326)
save(wbs.assign(state="West Bengal")[["state", "geometry"]], "wb_state.geojson", 0.005)
save(states.rename(columns={sc: "state"})[["state", "geometry"]], "india_states.geojson", 0.02)

d = rd("india_wb_districts_outline.zip")
dc = col(d, r"^dist|district|dt_?name") or ("NAME" if "NAME" in d.columns else None)
d = d.rename(columns={dc: "district"})
d = d.dissolve(by="district", as_index=False)[["district", "geometry"]]  # merges duplicate Kolkata
save(d, "wb_districts.geojson", 0.001)

v = rd("india_wb_darjiling_villages_outline.zip")
vc = "VillageNam" if "VillageNam" in v.columns else col(v, r"^vill|vil_?name|^name")
if vc and vc != "village": v = v.rename(columns={vc: "village"})
save(v, "villages_darjiling.geojson", 0.00005)
print("\nCheck: district field =", dc, "| village field =", vc, "| Darjiling must appear in districts:",
      sorted(d["district"].astype(str)))
