#!/usr/bin/env python3
"""Generic WMS (1.1.1/1.3.0) GetCapabilities harvester -> index CSV.
Usage: python3 harvest_vedas_nrsc_wms.py <key> <wms_url> [out_dir]
Examples (run from a machine that can reach the hosts; they are blocked in the research sandbox):
  harvest_vedas_nrsc_wms.py vedas_gis       https://vedas.sac.gov.in/geoserver/vedas_gis/wms        # 508 named layers
  harvest_vedas_nrsc_wms.py vedas_ren       https://vedas.sac.gov.in/geoserver/vedas_ren/wms        # 788
  harvest_vedas_nrsc_wms.py vedas_polar     https://vedas.sac.gov.in/geoserver/vedas_polar/wms      # 1908
  harvest_vedas_nrsc_wms.py vedas_leangeo   https://vedas.sac.gov.in/leangeo_mapserver/LeanGeo/wms  # 6183
  harvest_vedas_nrsc_wms.py vedas_ws_vedas  https://vedas.sac.gov.in/geoserver/vedas/wms            # 126
  harvest_vedas_nrsc_wms.py vedas_spatial   https://vedas.sac.gov.in/geoserver/vedas_spatial/wms    # 174
  harvest_vedas_nrsc_wms.py vedas_gs2       https://vedas.sac.gov.in/geoserver2/vedas/wms           # 64
  harvest_vedas_nrsc_wms.py bhuvan_vec2     https://bhuvanmaps.nrsc.gov.in/vec2wms/wms              # 4495 named, 108 workspaces, CORS *
  harvest_vedas_nrsc_wms.py bhuvan_mapcache "https://bhuvan.nrsc.gov.in/ras2mapcache?service=WMS&version=1.1.1" # 598 (WMS 1.1.1 MapCache)
Columns: name,workspace,title,bbox_wgs84,in_gwc,in_wms,source  (in_gwc left blank; fetch the GWC caps separately)
"""
import sys, csv, os, urllib.request, urllib.parse
import xml.etree.ElementTree as ET

def ln(t): return t.rsplit('}', 1)[-1]

def fetch(url):
    if 'request=' not in url.lower():
        url += ('&' if '?' in url else '?') + 'service=WMS&request=GetCapabilities'
    req = urllib.request.Request(url, headers={'User-Agent': 'vedika-harvest/1.0'})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()

def child(e, name):
    for c in e:
        if ln(c.tag) == name: return c
    return None

def bbox(e):
    b = child(e, 'EX_GeographicBoundingBox')           # 1.3.0
    if b is not None:
        v = {ln(c.tag): (c.text or '').strip() for c in b}
        try: return f"{v['westBoundLongitude']} {v['eastBoundLongitude']} {v['southBoundLatitude']} {v['northBoundLatitude']}"
        except KeyError: return ''
    b = child(e, 'LatLonBoundingBox')                  # 1.1.1
    if b is not None:
        return f"{b.get('minx')} {b.get('maxx')} {b.get('miny')} {b.get('maxy')}"
    return ''

def walk(e, path, rows):
    for c in e:
        if ln(c.tag) != 'Layer': continue
        n, t = child(c, 'Name'), child(c, 'Title')
        title = (t.text or '').strip() if t is not None else ''
        if n is not None and (n.text or '').strip():
            name = n.text.strip(); ws, _, short = name.partition(':')
            if not _: ws, short = '', name
            rows.append([short, ws, ' / '.join(path + [title]) if path else title, bbox(c), '', 'Y'])
        walk(c, path + ([title] if title else []), rows)

def main():
    key, url = sys.argv[1], sys.argv[2]
    out = sys.argv[3] if len(sys.argv) > 3 else '.'
    raw = fetch(url)
    rows = []
    try:
        root = ET.fromstring(raw)
        cap = child(root, 'Capability')
        walk(cap, [], rows)
    except ET.ParseError:
        import re, html
        s = raw.decode('utf-8', 'replace')
        print('XML malformed; using regex fallback (layer groups with a Name are included)', file=sys.stderr)
        for ch in s.split('<Layer')[1:]:
            m = re.match(r'[^>]*>\s*<Name>(.*?)</Name>', ch, re.S)
            if not m: continue
            name = html.unescape(m.group(1)).strip()
            tm = re.search(r'<Title>(.*?)</Title>', ch, re.S)
            title = html.unescape(re.sub(r'<!\[CDATA\[|\]\]>', '', tm.group(1))).strip() if tm else ''
            bb = ''
            g = re.search(r'<westBoundLongitude>(.*?)</westBoundLongitude>\s*<eastBoundLongitude>(.*?)</eastBoundLongitude>\s*<southBoundLatitude>(.*?)</southBoundLatitude>\s*<northBoundLatitude>(.*?)</northBoundLatitude>', ch, re.S)
            if g: bb = ' '.join(x.strip() for x in g.groups())
            else:
                l = re.search(r'<LatLonBoundingBox\s+([^>]*)>', ch)
                if l:
                    a = dict(re.findall(r'(\w+)="([^"]*)"', l.group(1)))
                    bb = ' '.join(a.get(k, '') for k in ('minx', 'maxx', 'miny', 'maxy'))
            ws, _, short = name.partition(':')
            if not _: ws, short = '', name
            rows.append([short, ws, title, bb, '', 'Y'])
    with open(os.path.join(out, f'index_{key}.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow('name,workspace,title,bbox_wgs84,in_gwc,in_wms,source'.split(','))
        for r in rows: w.writerow(r + [key])
    print(key, 'named layers:', len(rows), 'workspaces:', len({r[1] for r in rows}))
main()
