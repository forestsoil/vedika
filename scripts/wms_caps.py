#!/usr/bin/env python3
"""Harvest a WMS (or WFS) layer list into the VEDIKA index format. Stdlib only.
  python scripts/wms_caps.py https://bhoomigeoportal-nbsslup.in/geoserver/wms --source nbss --index data/nbss_index.csv
  python scripts/wms_caps.py https://bhuvanmaps.nrsc.gov.in/vec1wms/wms --source bhuvan --index data/bhuvan_vec1_index.csv
Options: --wfs (list feature types), --insecure (skip TLS verification), --csv raw.csv (raw per-service dump)
Handles WMS 1.1.1 and 1.3.0 (bbox is always written as 'west east south north', WGS84).
A GeoWebCache URL (/gwc/service/wms) lists only cached layers; the script also tries the server's /wms and /ows."""
import sys, csv, ssl, argparse, urllib.request, xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("url")
ap.add_argument("--source", default="", help="short server key stored in the index (e.g. bhuvan, nbss)")
ap.add_argument("--index", help="write/merge VEDIKA index CSV (name,workspace,title,bbox_wgs84,in_gwc,in_wms,source)")
ap.add_argument("--csv", help="raw dump of every service tried")
ap.add_argument("--ua", default="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36", help="User-Agent (some servers return 403 to unknown clients)")
ap.add_argument("--referer", help="send this Referer (e.g. the portal home page)")
ap.add_argument("--file", help="parse a saved GetCapabilities XML instead of fetching (save it from your browser)")
ap.add_argument("--wfs", action="store_true"); ap.add_argument("--insecure", action="store_true")
a = ap.parse_args()
ctx = ssl._create_unverified_context() if a.insecure else None
loc = lambda t: t.split("}")[-1]
def get(u):
    u += ("&" if "?" in u else "?") + ("service=WFS&request=GetCapabilities" if a.wfs else "service=WMS&request=GetCapabilities")
    if a.file: return ET.parse(a.file).getroot()
    h = {"User-Agent": a.ua, "Accept": "application/xml,text/xml,*/*"}
    if a.referer: h["Referer"] = a.referer; h["Origin"] = "/".join(a.referer.split("/")[:3])
    r = urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=60, context=ctx)
    return ET.fromstring(r.read())
def bbox(l):
    for c in l.iter():
        t = loc(c.tag)
        if t == "EX_GeographicBoundingBox" or t == "WGS84BoundingBox":
            v = [(k.text or "").split() for k in c]
            try:
                if t == "WGS84BoundingBox":   # WFS: LowerCorner "lon lat", UpperCorner "lon lat"
                    return f"{v[0][0]} {v[1][0]} {v[0][1]} {v[1][1]}"
                return " ".join(x[0] for x in v[:4])      # west east south north
            except Exception: return ""
        if t == "LatLonBoundingBox" and c.attrib:
            d = c.attrib; return f"{d['minx']} {d['maxx']} {d['miny']} {d['maxy']}"
    return ""
base = a.url.split("?")[0]
cands = [base] if not a.file else [base or "file"]
if "/gwc/service/wms" in base: cands += [base.replace("/gwc/service/wms", "/wms"), base.replace("/gwc/service/wms", "/ows")]
if a.wfs: cands = [c.replace("/gwc/service/wms", "/wfs").replace("/wms", "/wfs") for c in cands]
tag = "FeatureType" if a.wfs else "Layer"
found, raw = {}, []
for u in cands:
    try: root = get(u)
    except Exception as e: print(f"# {u}: {e}", file=sys.stderr); continue
    n0 = len(found)
    for l in root.iter():
        if loc(l.tag) != tag: continue
        kid = lambda n: next((c.text for c in l if loc(c.tag) == n), "") or ""
        name = kid("Name")
        if not name: continue
        title, bb = kid("Title"), bbox(l)
        raw.append((u, name, title, bb))
        e = found.setdefault(name, dict(name=name, workspace=name.split(":")[0] if ":" in name else "", title=title or name,
                                        bbox_wgs84="", in_gwc=False, in_wms=False, source=a.source))
        if "/gwc/" in u: e["in_gwc"] = True
        else:
            e["in_wms"] = True
            if bb: e["bbox_wgs84"] = bb
        if title and e["title"] == name: e["title"] = title
        if bb and not e["bbox_wgs84"]: e["bbox_wgs84"] = bb
    print(f"# {u}: {len(found) - n0} new layers ({len(found)} total)", file=sys.stderr)
if not found: sys.exit("no layers found")
for e in found.values(): print(f"{e['name']}\t{e['title']}\t{e['bbox_wgs84']}")
if a.csv: csv.writer(open(a.csv, "w", newline="", encoding="utf-8")).writerows([("service_url", "name", "title", "bbox")] + raw)
if a.index:
    F = ["name", "workspace", "title", "bbox_wgs84", "in_gwc", "in_wms", "source"]
    w = csv.DictWriter(open(a.index, "w", newline="", encoding="utf-8"), fieldnames=F); w.writeheader()
    w.writerows(sorted(found.values(), key=lambda e: (e["workspace"], e["name"])))
    print(f"# wrote {len(found)} layers to {a.index}", file=sys.stderr)
