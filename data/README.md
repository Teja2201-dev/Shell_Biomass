# Groundnut Biomass Project Data Directory

This directory manages all multi-source datasets, preprocessed matrices, and persistent SQLite database files.

## Subdirectories

- **`raw/`**: Unmodified source datasets collected from ICRISAT, NASA POWER agro-climatology, and MODIS Terra satellite observations (see `data/raw/DATA_SOURCES.md`).
- **`processed/`**: Cleaned, spatially aligned, and temporally aggregated feature datasets covering 2000–2017 across 11 districts in Andhra Pradesh.
  - `groundnut_biomass_dataset_2000_2017.csv`: Final fused dataset with 9 engineered climate, vegetation, and soil features plus target shell biomass.
  - `biomass_quick_lookup.json`: Precomputed district-level statistics for rapid frontend lookups.
- **`database/`**: Relational SQLite3 database (`groundnut_biomass.db`) with indexed tables for districts, historical observations, ML predictions, and industry buyer deals.
