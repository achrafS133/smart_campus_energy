-- CAMPUS Ω — BigQuery external table over UM6P Gold Parquet (GCS)
-- Project : pfe-smart-eng-achraf
-- Dataset : campus_omega (location EU)
--
-- Plain external table — NO BigLake connection, NO WITH CONNECTION clause.
-- Prerequisite: BigQuery service account has roles/storage.objectViewer on the GCS bucket
-- (see setup_biglake_gold.ps1 step 4 or BIGLAKE_GOLD_SETUP.md).
--
-- Source GCS (upload required — see BIGLAKE_GOLD_SETUP.md):
--   gs://smart-eng-delta-pfe-smart-eng-achraf/powerbi/um6p_gold_features.parquet
--
-- Local Gold (build before upload):
--   apps/ml-api/pipeline_2_ai/artifacts/um6p/gold/um6p_gold_features.parquet
--
-- Schema: inferred from pyarrow on um6p_gold_features.parquet (25 cols, 13 993 rows).
-- Format: plain Parquet (NOT Delta — um6p_gold_manifest.json format=parquet).
--
-- Object model (avoids duplicate external tables on the same URI):
--   um6p_gold_features  → external table (raw Parquet; event_ts INT64 nanoseconds)
--   fact_campus_load      → view casting event_ts to TIMESTAMP for star-schema views

-- ── 1. Dataset (skip if already exists) ─────────────────────────────────────
CREATE SCHEMA IF NOT EXISTS `pfe-smart-eng-achraf.campus_omega`
OPTIONS (
  location = 'EU',
  description = 'CAMPUS Ω — Gold UM6P + Power BI star schema views'
);

-- ── 2. Drop legacy BigLake external table name (safe no-op if absent) ─────────
DROP EXTERNAL TABLE IF EXISTS `pfe-smart-eng-achraf.campus_omega.ext_um6p_gold_features`;

-- ── 3. External table (GCS Parquet, schema explicit for INT64 event_ts) ─────
CREATE OR REPLACE EXTERNAL TABLE `pfe-smart-eng-achraf.campus_omega.um6p_gold_features`
(
  -- Parquet logical type timestamp[ns, tz=UTC] → physical INT64 (nanoseconds since epoch)
  event_ts              INT64,
  campus_load_kw        FLOAT64,
  hour_sin              FLOAT64,
  hour_cos              FLOAT64,
  dow_sin               FLOAT64,
  dow_cos               FLOAT64,
  month_sin             FLOAT64,
  month_cos             FLOAT64,
  doy_sin               FLOAT64,
  doy_cos               FLOAT64,
  is_weekend            INT64,
  is_break              INT64,
  load_lag_1h           FLOAT64,
  load_lag_24h          FLOAT64,
  load_lag_168h         FLOAT64,
  rolling_mean_24h      FLOAT64,
  rolling_std_24h       FLOAT64,
  rolling_mean_168h     FLOAT64,
  temperature_c         FLOAT64,
  relative_humidity_pct FLOAT64,
  temp_x_hour           FLOAT64,
  HDD                   FLOAT64,
  CDD                   FLOAT64,
  temp_x_humidity       FLOAT64,
  wind_speed            FLOAT64
)
OPTIONS (
  format = 'PARQUET',
  uris = ['gs://smart-eng-delta-pfe-smart-eng-achraf/powerbi/um6p_gold_features.parquet']
);

-- ── 4. Compatibility view — TIMESTAMP event_ts for star-schema SQL ───────────
-- Views in infra/gcp/bigquery/views/ (v_dim_date, v_fact_campus_load) read
-- fact_campus_load and compare event_ts to TIMESTAMP literals (operational_start).
-- Not a second external table on the same URI — cast happens here once.
CREATE OR REPLACE VIEW `pfe-smart-eng-achraf.campus_omega.fact_campus_load` AS
SELECT
  TIMESTAMP_MICROS(DIV(CAST(event_ts AS INT64), 1000)) AS event_ts,
  campus_load_kw,
  hour_sin,
  hour_cos,
  dow_sin,
  dow_cos,
  month_sin,
  month_cos,
  doy_sin,
  doy_cos,
  is_weekend,
  is_break,
  load_lag_1h,
  load_lag_24h,
  load_lag_168h,
  rolling_mean_24h,
  rolling_std_24h,
  rolling_mean_168h,
  temperature_c,
  relative_humidity_pct,
  temp_x_hour,
  HDD,
  CDD,
  temp_x_humidity,
  wind_speed
FROM `pfe-smart-eng-achraf.campus_omega.um6p_gold_features`;

-- ── 5. Smoke test ─────────────────────────────────────────────────────────────
-- SELECT COUNT(*) AS n_rows, MIN(event_ts) AS ts_min, MAX(event_ts) AS ts_max
-- FROM `pfe-smart-eng-achraf.campus_omega.fact_campus_load`;
-- Expected: n_rows = 13993; ts_min >= 2024-05-27 (lag warmup after operational_start 2024-05-15)
