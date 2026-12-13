# Changelog

## [Unreleased] - 2026-12-13
### Added
- Statewide West Bengal data: 23 districts, 349 blocks, 41,322 villages (EPSG:4326, simplified); villages loaded per district from `data/vill/`.
- District, Block and Village selectors; block-level drill-down.
### Changed
- App reads cleaned fields (`District`, `Sub_dist`, `Vill_name`, `Vill_Cat`, `Vill_LGD`); accent/case-insensitive name matching.
### Fixed
- `<` artefacts in village and block names; `<Null>` in `Vill_LGD`.
### Removed
- `data/villages_darjiling.geojson`, `data/wb_districts.geojson` (replaced).
