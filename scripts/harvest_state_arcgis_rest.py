#!/usr/bin/env python3
"""Stdlib-only harvester for ArcGIS REST directories (Karnataka K-GIS, MRSAC, NIC mapservice).
Usage: python3 -I harvest_state_arcgis_rest.py <rest_root> [out.csv] [max_requests]
 e.g. https://kgis.ksrsac.in/kgismaps3/rest/services  | https://gmdc2.mrsac.org.in/server/rest/services
Walks folders -> services -> layers (f=json), ~1 req/s, capped. Writes name,workspace,title,bbox_wgs84,in_gwc,in_wms,source.
NOTE: run from a network that can reach the host (the research sandbox could not; data was read via browser pane)."""
import sys,json,csv,time,urllib.request
root=sys.argv[1].rstrip('/');out=sys.argv[2] if len(sys.argv)>2 else 'harvest_out.csv';cap=int(sys.argv[3]) if len(sys.argv)>3 else 150
n=0
def get(u):
    global n
    if n>=cap: raise SystemExit('request cap reached')
    n+=1;time.sleep(1)
    with urllib.request.urlopen(urllib.request.Request(u+('&' if '?' in u else '?')+'f=json',headers={'User-Agent':'vedika-inventory/1.0'}),timeout=30) as r: return json.load(r)
rows=[];top=get(root)
todo=[('',s) for s in top.get('services',[])]+[(f,None) for f in top.get('folders',[])]
for fo,s in list(todo):
    if s is None:
        try: todo+= [(fo,x) for x in get(root+'/'+fo).get('services',[])]
        except Exception as e: print('skip',fo,e)
for fo,s in todo:
    if s is None or s['type'] not in('MapServer','FeatureServer','ImageServer'): continue
    base=root+'/'+s['name']+'/'+s['type']
    try: j=get(base)
    except Exception as e: print('skip',base,e);continue
    fe=j.get('fullExtent') or {};wm=any('WMS' in x for x in (j.get('supportedExtensions') or ''))
    for l in j.get('layers',[]) or [{'id':'','name':s['name']}]:
        rows.append([f"{s['name']}/{l['id']}",s['name'].split('/')[0],l['name'],f"{fe.get('xmin','')} {fe.get('xmax','')} {fe.get('ymin','')} {fe.get('ymax','')} (wkid {(fe.get('spatialReference') or {}).get('latestWkid','')})",'Y' if j.get('singleFusedMapCache') else 'N','Y' if wm else 'N',root])
with open(out,'w',newline='') as f:
    w=csv.writer(f);w.writerow('name,workspace,title,bbox_wgs84,in_gwc,in_wms,source'.split(','));w.writerows(rows)
print(len(rows),'layers',n,'requests')
