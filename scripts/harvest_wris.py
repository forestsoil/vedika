#!/usr/bin/env python3
"""Harvest every India-WRIS ArcGIS MapServer WMS layer into data/wris_index.csv. Stdlib only. Run from repo root:
   python scripts/harvest_wris.py            then   python scripts/build_layer_tree.py
Each service is its own WMS endpoint: https://arc.indiawris.gov.in/server/services/<folder>/<service>/MapServer/WMSServer
Layer names are ArcGIS WMS indices ("0","1",...), not the REST ids. Services that return HTTP 400 (feature-download services) are skipped."""
import csv, json, sys, urllib.request, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
B = "https://arc.indiawris.gov.in/server"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/130.0", "Referer": "https://indiawris.gov.in/wris/"}
loc = lambda t: t.split("}")[-1]
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=90).read()
def services():
    root = json.loads(get(B + "/rest/services?f=json")); out = []
    for f in root["folders"]:
        j = json.loads(get(f"{B}/rest/services/{f}?f=json"))
        out += [s["name"] for s in j.get("services", []) if s["type"] == "MapServer"]
    return sorted(out)
def bbox(n):
    for c in n:
        if loc(c.tag) == "EX_GeographicBoundingBox":
            v = {loc(k.tag): float(k.text) for k in c}
            return " ".join(f"{v[k]:.4f}" for k in ("westBoundLongitude", "eastBoundLongitude", "southBoundLatitude", "northBoundLatitude"))
    return ""
def harvest(name):
    root = ET.fromstring(get(f"{B}/services/{name}/MapServer/WMSServer?service=WMS&request=GetCapabilities&version=1.3.0"))
    top = next(l for l in root.iter() if loc(l.tag) == "Layer"); rb = bbox(top); rows = []
    def walk(n, path):
        kids = [c for c in n if loc(c.tag) == "Layer"]
        nm = next((c.text for c in n if loc(c.tag) == "Name"), None); ti = next((c.text for c in n if loc(c.tag) == "Title"), None) or nm
        if n is not top and not kids and nm:
            rows.append(dict(name=nm.strip(), workspace=name, title=" / ".join(path + [ti.strip()]), bbox_wgs84=bbox(n) or rb,
                             in_gwc=False, in_wms=True, source="wris:" + name))
        for k in kids: walk(k, path + ([ti.strip()] if n is not top and ti else []))
    walk(top, []); return name, rows
def safe(n):
    try: return harvest(n)
    except Exception as e: print(f"# skip {n}: {e}", file=sys.stderr); return n, []
svc = services(); print(f"# {len(svc)} MapServers", file=sys.stderr)
with ThreadPoolExecutor(6) as ex: res = list(ex.map(safe, svc))
rows = [r for _, rs in res for r in rs]
F = ["name", "workspace", "title", "bbox_wgs84", "in_gwc", "in_wms", "source"]
w = csv.DictWriter(open("data/wris_index.csv", "w", newline="", encoding="utf-8"), fieldnames=F); w.writeheader(); w.writerows(rows)
print(f"# wrote {len(rows)} layers from {sum(1 for _, rs in res if rs)} services to data/wris_index.csv", file=sys.stderr)
