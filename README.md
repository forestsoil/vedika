# VEDIKA

**Visualization Enabled Data Infrastructure for Knowledge Access**

A map-first, single-window portal for India's fragmented government geospatial data. Drill down from country to state, district and village; the data layers on offer change with the level.

This repo holds the working prototype (a static web page, no backend) and the scripts that build its data. The proposal is [`docs/VEDIKA_v4_Geoportal_Proposal_Complete.pdf`](docs/VEDIKA_v4_Geoportal_Proposal_Complete.pdf).

**Status:** demo. One district is loaded (Darjiling, West Bengal; 553 villages). The aim is to show how an all-India version would work.

## What the viewer does

- **Drill-down:** India > West Bengal > Darjiling > village. Click a shaded region to go one level down; use the breadcrumb to go back up.
- **Village attributes:** click a village for its attribute table. Survey of India legacy-font characters are converted to proper Unicode (ā, ī, ū and so on).
- **Basemaps:** OSM, Esri World Imagery, Sentinel-2 cloudless (2020), Bhuvan imagery (WMTS). The default, Auto, switches to imagery when you click a village.
- **Portal catalog by level:** the side panel lists which portals and datasets apply at the current level and extent, from `data/catalog_demo.csv`. Each has a link, access method and licence status.
- **Layer tree:** about 7,900 WMS layers (Bhuvan `vec1wms`, plus NBSS&LUP Bhoomi) classified by theme and workspace. The tree only lists layers whose extent overlaps the current view, and has a filter box.
- **Show a layer:** tick any layer in the tree, or "show WMS" on a catalog card, to draw it over the map. A slider sets opacity.
- **Clipped to the village:** with layers ticked, click a village. Each layer is fetched for just that village and cut to its outline, with everything outside dimmed.
- **Legends:** a legend (WMS `GetLegendGraphic`) appears for each ticked layer.
- **Load status:** a status box shows, per layer, whether tiles and the village clip loaded, with an "open request" link to the exact request.

## Run it

```
python -m http.server
```

Open `http://localhost:8000`. Opening `index.html` directly won't work, because the page loads files from `data/`.

The page needs internet for the basemaps and the WMS layers. The map library (MapLibre GL JS) loads from a CDN.

## Repo layout

```
index.html                    the viewer (single file)
data/
  vedika_portals_v2.csv       seed catalog: 81 portals and datasets
  catalog_demo.csv            catalog rows used by the demo (with level ranges and WMS endpoints)
  bhuvan_vec1_index.csv       7,815 Bhuvan vec1wms layers (name, workspace, extent)
  nbss_index.csv              NBSS&LUP layers (hand-built list)
  bhuvan_layer_tree.json      class > workspace > layer tree used by the viewer
  *.geojson                   India, state, WB districts, Darjiling villages
scripts/
  prep_darjiling.py           builds the GeoJSON from the source shapefiles
  soi_unicode_map.csv         Survey of India font character -> Unicode lookup
  wms_caps.py                 reads a WMS GetCapabilities into a layer index
  record_layers.py            records layer names while you use a viewer (for blocked servers)
  build_layer_tree.py         merges the layer indexes into the tree JSON
```

`raw/` (source shapefiles) and `docs/` (reports, fonts) are kept out of git; see `.gitignore`.

## Rebuild the data

Needs Python 3 with `geopandas`. Run from the repo root.

1. **Boundaries.** Put the four source zips in `raw/`: `india_outline.zip`, `india_state_outline.zip`, `india_wb_districts_outline.zip`, `india_wb_darjiling_villages_outline.zip`. Then:
   ```
   python scripts/prep_darjiling.py
   ```
   It reads the shapefiles, merges duplicate Kolkata, picks out West Bengal, fixes the Survey of India characters, and writes the GeoJSON files to `data/`.
2. **Bhuvan layers.**
   ```
   python scripts/wms_caps.py https://bhuvanmaps.nrsc.gov.in/vec1wms/gwc/service/wms --csv raw/bhuvan_vec1_layers.csv
   ```
   The raw capture holds duplicates (the same layer on three service paths). The cleaned index is `data/bhuvan_vec1_index.csv`.
3. **NBSS&LUP layers.** The server refuses `GetCapabilities` requests, so `data/nbss_index.csv` is built by hand. Either add layers to it manually, copied from the `LAYERS=` value of a request in your browser's Network tab, or run `python scripts/record_layers.py <viewer URL> --source nbss --index data/nbss_index.csv` and use the viewer yourself while it records.
4. **Layer tree.**
   ```
   python scripts/build_layer_tree.py
   ```

`wms_caps.py` also takes `--wfs`, `--insecure`, `--referer` and `--file caps.xml` (for a capabilities file saved from the browser).

## Known limits

- **One district only.** The drill-down data covers Darjiling. Other districts show a message.
- **NBSS&LUP layers** are drawn as plain image overlays. The server doesn't allow cross-origin tile requests, so they refresh after each pan or zoom and sit above the village outlines. Whether the server accepts requests from other sites is not confirmed.
- **Extents.** All NBSS layer extents are placeholders (all India). The real ones would come from `GetCapabilities`.
- **Layer classes** are provisional, from workspace names.
- **Legends** depend on each layer having a published style.
- **Village file** dates from 2023. Its overlap with Kalimpong district, split from Darjiling, has not been checked.
- **Level range** in `catalog_demo.csv` (`min_level`, `max_level`, `extent`) was set by hand and is illustrative.

## Data sources and licences

Terms are **unconfirmed** for the following, so don't treat them as open until checked:

- Survey of India boundaries (source of the state, district and village shapefiles).
- Bhuvan (ISRO NRSC) WMS and WMTS tiles.
- NBSS&LUP Bhoomi WMS layers.
- Esri World Imagery (basemap option).

Sentinel-2 cloudless is by EOX (contains modified Copernicus Sentinel data 2020). Map data (c) OpenStreetMap contributors.

The code is under the licence in `LICENSE`. That licence does not cover third-party data.

## Next

- A district-by-district build for all of India, with village vectors served as PMTiles and rasters as COGs.
- LGD codes as the key between levels, with a Census 2011 (or 2027) crosswalk.
- A portal quality score (download, licence, API/WMS, recency, link status) per catalog row.
- Further sources: Google Earth Engine datasets, data.gov.in, Survey of India open products.
