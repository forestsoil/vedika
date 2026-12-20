#!/usr/bin/env python3
"""Harvest layer names referenced by the Bhoomi (ICAR-NBSS&LUP) viewer JS.
GetCapabilities on /geoserver/wms is 403 (nginx) to direct requests, so parse the viewer's own JS.
Usage: python3 harvest_bhoomi_nbss.py BHOOMI_Layers.min.js > index_bhoomi_nbss.csv
Fetch the JS from https://bhoomigeoportal-nbsslup.in/BHOOMI_Geoportal/Query_Library/JS_Files/BHOOMI_Layers.min.js?v=2 (browser/same-origin)."""
import re, sys, csv
t = open(sys.argv[1], encoding='utf-8', errors='replace').read()
pat = re.compile(r"url:\s*([A-Za-z_]+|'[^']+')\s*,\s*params:\s*\{[^}]*?'LAYERS'\s*:\s*'([^']+)'")
dest = re.search(r"GetDestination\s*;?\s*GetDestination\s*=\s*'([^']+)'", t) or re.search(r"GetDestination='([^']+)'", t)
dest = dest.group(1) if dest else ''
w = csv.writer(sys.stdout); w.writerow("name,workspace,title,bbox_wgs84,in_gwc,in_wms,source".split(','))
seen = set()
for u, l in pat.findall(t):
    u = dest if u == 'GetDestination' else u.strip("'")
    if (u, l) in seen: continue
    seen.add((u, l))
    ws, _, n = l.rpartition(':')
    w.writerow([n, ws, '', '', '', 'unknown', u])
