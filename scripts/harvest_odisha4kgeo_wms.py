#!/usr/bin/env python3
"""Harvest GeoServer WMS capabilities (Odisha 4K GEO, 'lulc' workspace = 336 layers seen 2026-12-20; global /geoserver/wms times out).
Usage: python3 -I harvest_odisha4kgeo_wms.py [wms_url] [out.csv]. Handles WMS 1.1.1/1.3.0, namespace-agnostic."""
import sys,csv,urllib.request,xml.etree.ElementTree as ET
u=sys.argv[1] if len(sys.argv)>1 else 'https://mapserver.odisha4kgeo.in/geoserver/lulc/wms'
out=sys.argv[2] if len(sys.argv)>2 else 'index_odisha4kgeo_lulc.csv'
t=urllib.request.urlopen(urllib.request.Request(u+'?service=WMS&request=GetCapabilities&version=1.1.1',headers={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) vedika-harvest'}),timeout=120).read().decode('utf8','replace')
import re;t=re.sub(r'<!DOCTYPE[^>]*>','',t);root=ET.fromstring(t)
ln=lambda e:e.tag.split('}')[-1]
rows=[]
def walk(e,path):
    for c in e:
        if ln(c)!='Layer':continue
        k={ln(x):x for x in c if ln(x) in('Name','Title','EX_GeographicBoundingBox','LatLonBoundingBox')};ch=[x for x in c if ln(x)=='Layer']
        ti=k['Title'].text if 'Title' in k else ''
        if 'Name' in k and not ch:
            bb='';g=k.get('EX_GeographicBoundingBox');l=k.get('LatLonBoundingBox')
            if g is not None:d={ln(x):x.text for x in g};bb=' '.join(d.get(n,'') for n in('westBoundLongitude','eastBoundLongitude','southBoundLatitude','northBoundLatitude'))
            elif l is not None:bb=' '.join(l.get(n) for n in('minx','maxx','miny','maxy'))
            nm=k['Name'].text;rows.append([nm,nm.split(':')[0] if ':' in nm else '',' / '.join(path+[ti]),bb,'','Y','odisha4kgeo'])
        walk(c,path+([ti] if ti else []))
cap=[x for x in root if ln(x)=='Capability'];walk(cap[0] if cap else root,[])
w=csv.writer(open(out,'w',newline=''));w.writerow('name,workspace,title,bbox_wgs84,in_gwc,in_wms,source'.split(','));w.writerows(rows);print(len(rows))
