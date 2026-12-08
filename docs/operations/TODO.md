# TODO - Compile all leak datasets (site 0/1/2/4/15) into one dataframe

## Plan
1. Inspect existing repository artifacts to see what leak files already exist locally (e.g., `site0.pkl`).
2. Create a reusable loader script/notebook cell that can load each leak source:
   - site0: `site0.pkl` (pickle)
   - site1: `site1.pkl` (pickle) if present; otherwise skip or raise clear error
   - site2: `asu_2016-2018.csv` (csv)
   - site4: `site4.csv` (csv)
   - site15: `site15_leakage.csv` (csv)
3. Normalize schema for all leaks to columns: `building_id`, `meter`, `timestamp`, `meter_reading`.
4. Concatenate all leaks, filter timestamps to [2016-01-01, 2019-01-01) and drop duplicates on (`building_id`,`meter`,`timestamp`).
5. Write output as `leak.feather` (and optionally parquet) in repo root.
6. Provide a small sanity-check cell (row counts, date min/max, unique building count).

## Progress
- [x] Step 1: Inspect local leak files (`data/leak.feather` present)
- [x] Step 2: Implement loaders for each site (`scripts/build_leak_feather.py`)
- [x] Step 3: Normalize schema (via `dataset_builder.py`)
- [x] Step 4: Concatenate + filter + dedupe (Kaggle kernel output)
- [x] Step 5: Save as feather/parquet
- [x] Step 6: Sanity checks (385k+ rows in digital twin export)

