#!/usr/bin/env python3
"""Normalise one state's village zip to the WB-compatible schema (EPSG:4326).
   python scripts/prep_india_norm.py ZIP OUT.geojson INDEX.json
Output fields: d (district code), b (d|Sub_dist), District, Sub_dist, Vill_name, Vill_Cat, Vill_LGD.
Sub_dist = block name, or sub-district name where the block is blank. Needs: geopandas, pyogrio."""
import sys, os, re, json, zipfile
import pyogrio, geopandas as gpd

zp, outp, idxp = sys.argv[1:4]
st = os.path.basename(zp).replace("vb_soi_", "").replace("_geojson.zip", "")
inner = [n for n in zipfile.ZipFile(zp).namelist() if n.lower().endswith((".geojson", ".json"))]
if not inner: sys.exit(f"{st}: no geojson in zip")
p = f"/vsizip/{zp}/{inner[0]}"
norm = {}
for f in pyogrio.read_info(p)["fields"]: norm.setdefault(re.sub(r"\s+", "", f).lower(), f)  # field names carry stray '\n'
def pick(*c, req=True):
    for k in c:
        if k in norm: return norm[k]
    if req: sys.exit(f"{st}: missing field {c}")
cols = dict(village=pick("village"), vlcode=pick("vlcode"), district=pick("district"), dtcode=pick("dtcode"),
            sub=pick("subdistrict", "subdistric"), block=pick("block", req=False),
            cat=pick("total_urban_rural", req=False), sname=pick("state_name", req=False))
g = pyogrio.read_dataframe(p, columns=[v for v in cols.values() if v])
if g.crs is None: sys.exit(f"{st}: no CRS")
g = g.rename(columns={v: k for k, v in cols.items() if v})
clean = lambda s: s.fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
for c in [k for k in cols if k in g.columns]: g[c] = clean(g[c])
blk = g["block"] if "block" in g else ""
sub = g["sub"].where(g["sub"] != "", "")
sd = (blk if isinstance(blk, str) else blk.where(blk != "", sub))
d = g["dtcode"]
vl = g["vlcode"].astype(object).where(~g["vlcode"].isin(["", "999999"]), None)
cat = g["cat"] if "cat" in g else ""
o = gpd.GeoDataFrame({"d": d, "b": d + "|" + sd, "District": g["district"], "Sub_dist": sd, "Vill_name": g["village"],
                      "Vill_Cat": cat, "Vill_LGD": vl}, geometry=g.geometry, crs=g.crs)
o = o[~(o.geometry.isna() | o.geometry.is_empty)]
if (o["d"] == "").any(): sys.exit(f"{st}: {(o['d'] == '').sum()} rows with blank district code")
o = o.to_crs(4326)
w, s, e, n = o.total_bounds
if not (66 < w < 99 and e < 99 and 5 < s and n < 38): sys.exit(f"{st}: bounds {o.total_bounds} not in India - wrong CRS?")
o.to_file(outp, driver="GeoJSON", COORDINATE_PRECISION=5)
gd = o.groupby("d")
meta = dict(st=st, state=(g["sname"].mode().iat[0] if "sname" in g else st), n=len(o),
            bounds=[round(float(x), 4) for x in o.total_bounds],
            districts=[dict(d=k, name=v["District"].mode().iat[0], n=len(v)) for k, v in gd])
json.dump(meta, open(idxp, "w"), separators=(",", ":"))
multi = gd["District"].nunique(); multi = multi[multi > 1]
print(f"{st}: {len(o)} villages, {len(meta['districts'])} districts, {o['b'].nunique()} blocks, "
      f"block blank (sub-district used) {int((g['block'] == '').sum()) if 'block' in g else 'n/a'}, "
      f"no Vill_LGD {o['Vill_LGD'].isna().sum()}; dist codes with >1 name: {len(multi)}")
print("  Vill_Cat:", o["Vill_Cat"].value_counts().to_dict())
