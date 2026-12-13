#!/bin/bash
# run in ~/Desktop/wbvill ; outputs go to data/ (copy into the vedika repo's data/)
set -e
mkdir -p data/vill
# 1. reproject (EPSG:7755 -> 4326), keep hierarchy fields
ogr2ogr -f GeoJSON wb_v.geojson West_Bengal_Villages_CDBlock_District.geojson \
  -s_srs EPSG:7755 -t_srs EPSG:4326 -lco COORDINATE_PRECISION=5 \
  -select District,Dist_LGD,Sub_dist,Vill_name,Vill_Cat,Vill_LGD
# 2. clean names/categories, add keys d (district) and b (block), simplify
# NOTE: '<' stands for different letters; the 4 village + 1 block fixes below are guesses, verify them
mapshaper wb_v.geojson \
 -each 'District=District.toLowerCase().replace(/\b\w/g,function(c){return c.toUpperCase()})' \
 -each 'Sub_dist=Sub_dist.replace("Nax<lbari","Naxalbari").replace(/ - l$/," - I")' \
 -each 'Vill_name=Vill_name.split(/[\r\n]+/)[0].trim().replace("Kharik<patna","Kharikapatna").replace("Nijg<on","Nijgaon").replace("Iswarp<r","Iswarpur")' \
 -each 'c=Vill_Cat.toLowerCase().replace(/\s/g,""); Vill_Cat=(c=="rural"?"Rural":c=="fully_urban"?"Fully_Urban":c=="forest_village"?"Forest_Village":c.indexOf("urban")>0?"Partly_Urban":"Others")' \
 -each 'd=Dist_LGD; b=Dist_LGD+"|"+Sub_dist' \
 -each 'if(Vill_LGD=="<Null>") Vill_LGD=null' \
 -filter-fields d,b,District,Sub_dist,Vill_name,Vill_Cat,Vill_LGD \
 -simplify 15% keep-shapes \
 -o wb_vs.geojson precision=0.00001 force
# 3. districts, blocks (dissolved from the same villages), villages split per district
mapshaper wb_vs.geojson -dissolve d copy-fields=District -o data/wb_d.geojson precision=0.00001 force
mapshaper wb_vs.geojson -dissolve b copy-fields=d,District,Sub_dist -o data/wb_b.geojson precision=0.00001 force
mapshaper wb_vs.geojson -split d -o data/vill/ format=geojson precision=0.00001 force
ls -la data data/vill; grep -c '<' wb_vs.geojson || true
