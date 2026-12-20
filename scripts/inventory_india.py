#!/usr/bin/env python3
"""Inventory the state village-boundary zips. Run from repo root:
   python scripts/inventory_india.py [village_boundary_geojson]
Per zip: vector file, CRS, feature count, null-geometry count, bounds, fields, sample row,
and per-text-column counts of suspicious values ('<' '>' '#' '@' etc., '<Null>', non-ASCII).
Writes docs/inventory_vb.csv. Needs: pyogrio (comes with recent geopandas)."""
import sys, os, glob, re, csv, zipfile
import numpy as np
import pyogrio

D = sys.argv[1] if len(sys.argv) > 1 else "village_boundary_geojson"
BAD = re.compile(r"[<>#@\\|!^_`~{}\[\]$%&*+=]")
EXT = (".geojson", ".json", ".shp", ".gpkg")
rows = []
for z in sorted(glob.glob(f"{D}/*.zip")):
    st = os.path.basename(z).replace("vb_soi_", "").replace("_geojson.zip", "")
    r = dict(state=st, zip_mb=round(os.path.getsize(z) / 1e6, 1))
    try:
        names = zipfile.ZipFile(z).namelist()
        pick = [n for n in names if n.lower().endswith(EXT)]
        r["files_in_zip"] = len(names); r["vector_files"] = ";".join(pick)
        if not pick: raise RuntimeError(f"no vector file in {names[:5]}")
        p = f"/vsizip/{z}/{pick[0]}"
        info = pyogrio.read_info(p)
        r.update(crs=info["crs"], n=info["features"], fields=",".join(info["fields"]))
        b = pyogrio.read_bounds(p)[1]
        bad_geom = int(np.isnan(b).any(axis=0).sum())
        ok = b[:, ~np.isnan(b).any(axis=0)]
        r["null_geom"] = bad_geom
        r["bounds"] = [round(float(x), 3) for x in (ok[0].min(), ok[1].min(), ok[2].max(), ok[3].max())] if ok.size else ""
        df = pyogrio.read_dataframe(p, read_geometry=False)
        r["sample"] = df.head(1).to_dict("records")[0] if len(df) else {}
        flags = {}
        for c in df.columns:
            if df[c].dtype == object:
                s = df[c].dropna().astype(str)
                n_bad = int(s.str.contains(BAD).sum()); n_null = int((s == "<Null>").sum())
                n_na = int(s.map(lambda x: not x.isascii()).sum())
                if n_bad or n_na: flags[c] = f"bad={n_bad}(<Null>={n_null}) nonascii={n_na}"
        r["flags"] = flags
    except Exception as e:
        r["error"] = repr(e)
    rows.append(r)
    print(f"\n== {st}  {r.get('zip_mb')} MB  n={r.get('n')}  crs={r.get('crs')}  null_geom={r.get('null_geom')}  bounds={r.get('bounds')}")
    print("   fields:", r.get("fields")); print("   sample:", r.get("sample")); print("   flags :", r.get("flags"), r.get("error", ""))
os.makedirs("docs", exist_ok=True)
keys = ["state", "zip_mb", "files_in_zip", "vector_files", "crs", "n", "null_geom", "bounds", "fields", "flags", "sample", "error"]
w = csv.DictWriter(open("docs/inventory_vb.csv", "w", newline="", encoding="utf-8"), fieldnames=keys, extrasaction="ignore")
w.writeheader(); w.writerows(rows)
print("\nTotal features:", sum(r.get("n", 0) for r in rows), "| wrote docs/inventory_vb.csv")
