#!/usr/bin/env python3
"""Record the WMS layers a web viewer requests while YOU use it, then merge them into a VEDIKA index CSV.
  python scripts/record_layers.py https://bhoomigeoportal-nbsslup.in/ --source nbss --index data/nbss_index.csv
A browser window opens. Switch layers on/off and pan the map; press Enter in this terminal when done.
Needs: pip install playwright && playwright install chromium"""
import sys, csv, os, argparse
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright
ap = argparse.ArgumentParser(); ap.add_argument("url"); ap.add_argument("--source", required=True); ap.add_argument("--index", required=True)
a = ap.parse_args()
seen, other = {}, set()
def on_req(r):
    u = r.url; q = {k.lower(): v for k, v in parse_qs(urlparse(u).query).items()}
    if "layers" in q and q.get("request", [""])[0].lower() in ("getmap", "gettile", "getfeatureinfo"):
        for n in q["layers"][0].split(","):
            seen.setdefault(n, urlparse(u)._replace(query="").geturl())
    elif r.resource_type in ("xhr", "fetch") and any(k in u.lower() for k in ("layer", "capabilit", "catalog", "config")):
        other.add(u)
with sync_playwright() as p:
    b = p.chromium.launch(headless=False); pg = b.new_page(); pg.on("request", on_req)
    pg.goto(a.url); input("Use the viewer; press Enter here when finished... ")
    b.close()
print(f"{len(seen)} layers seen"); [print(" ", n, "<-", s) for n, s in seen.items()]
if other: print("Possible layer-list requests (look at these in DevTools):"); [print(" ", u) for u in sorted(other)[:15]]
F = ["name", "workspace", "title", "bbox_wgs84", "in_gwc", "in_wms", "source"]
rows = {}
if os.path.exists(a.index): rows = {r["name"]: r for r in csv.DictReader(open(a.index, encoding="utf-8"))}
new = 0
for n in seen:
    if n not in rows:
        rows[n] = dict(name=n, workspace=n.split(":")[0] if ":" in n else "", title=n.split(":")[-1], bbox_wgs84="68 98 6 38", in_gwc="False", in_wms="True", source=a.source); new += 1
w = csv.DictWriter(open(a.index, "w", newline="", encoding="utf-8"), fieldnames=F); w.writeheader(); w.writerows(rows.values())
print(f"added {new} new layers to {a.index} (placeholder extent 68 98 6 38 - edit if you know the real one)")
