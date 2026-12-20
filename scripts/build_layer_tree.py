#!/usr/bin/env python3
"""Classify WMS layer indexes into one tree. Run from repo root:
   python scripts/build_layer_tree.py   (reads data/*_index.csv, writes data/bhuvan_layer_tree.json)
Add a server: harvest it with wms_caps.py --source KEY --index data/KEY_index.csv, then add KEY to SERVERS below.
Class labels are PROVISIONAL: workspace names were mapped by name, not from Bhuvan documentation."""
import csv, json, re, collections, glob
BH = "https://bhuvanmaps.nrsc.gov.in/vec1wms"
SERVERS = {  # tile = tile requests, gwc = cached tiles (if any), single = free-bbox GetMap for the clipped fetch
 "bhuvan": {"label": "Bhuvan", "tile": BH + "/wms", "gwc": BH + "/gwc/service/wms", "single": BH + "/wms"},
 "nbss": {"label": "NBSS&LUP Bhoomi", "tile": "https://bhoomigeoportal-nbsslup.in/geoserver/wms", "gwc": "", "single": "https://bhoomigeoportal-nbsslup.in/geoserver/wms", "wms13": True},
}
SOURCE_CLASS = {"nbss": "Soil and land resources (NBSS&LUP)"}
WRIS = "https://arc.indiawris.gov.in/server/services/%s/MapServer/WMSServer"   # one WMS endpoint per ArcGIS service (data/wris_index.csv)
WRIS_CLASS = "India-WRIS (water resources)"
CLASSES = {
 "Land use / land cover": ["sisdpv2", "sisdp", "sisdp_base", "moef", "hs", "coastal"],
 "Urban (NUIS)": ["nuis"],
 "Administrative and base maps": ["basemap", "hindi", "world", "vector", "ap_mask", "up_light", "iyd"],
 "Water and hydrology": ["gw", "twris", "hydrology", "cgwb", "cleanganga", "cite", "jsa", "india_wris"],
 "Roads, rail and infrastructure": ["mmi", "tower", "towers", "postal", "cdma", "rbi", "rkvy"],
 "Land records (cadastral)": ["cadastral"],
 "Tourism, heritage and parks": ["tour", "asi", "parks"],
 "Plantation and agriculture": ["tea", "TGA"],
 "State vector data (sdv)": ["sdv"],
}
W2C = {w: c for c, ws in CLASSES.items() for w in ws}
rows = []
for f in sorted(glob.glob("data/*_index.csv")):
    for r in csv.DictReader(open(f, encoding="utf-8")):
        r["source"] = r.get("source") or "bhuvan"; rows.append(r)
for r in rows:
    if r["source"].startswith("wris:"):
        sv = r["source"][5:]; SERVERS[r["source"]] = {"label": "India-WRIS " + sv, "tile": WRIS % sv, "gwc": "", "single": WRIS % sv, "wms13": True}
tree = collections.OrderedDict((c, collections.OrderedDict()) for c in list(SOURCE_CLASS.values()) + [WRIS_CLASS] + list(CLASSES) + ["Other"])
n = nb = 0
for r in rows:
    try: w, e, s, nn = [round(float(x), 3) for x in r["bbox_wgs84"].split()]; bb = [w, s, e, nn]
    except Exception: bb = None; nb += 1
    ws = r["workspace"] or "(none)"
    wr = r["source"].startswith("wris:")
    label = r["title"] if wr else r["name"].split(":", 1)[-1]
    c = WRIS_CLASS if wr else SOURCE_CLASS.get(r["source"]) or W2C.get(r["workspace"], "Other")
    tree[c].setdefault(ws, []).append([r["name"], label, bb, 1 if r["in_gwc"] == "True" else 0, r["source"]])
    n += 1
out = [{"class": c, "groups": [{"ws": ws, "layers": sorted(l, key=lambda x: x[1].lower())} for ws, l in sorted(g.items())]} for c, g in tree.items() if g]
json.dump({"servers": SERVERS, "tree": out}, open("data/bhuvan_layer_tree.json", "w"), separators=(",", ":"))
print(n, "layers,", nb, "without extent")
for o in out: print(o["class"], sum(len(g["layers"]) for g in o["groups"]))
