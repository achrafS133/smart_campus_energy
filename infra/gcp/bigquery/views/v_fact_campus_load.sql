-- CAMPUS Ω — Fait charge campus (filtrée opérationnelle)
-- Dataset: pfe-smart-eng-achraf.campus_omega
-- Relation Power BI: v_dim_date[date_key] → v_fact_campus_load[date_key] (1:N)
--
-- Prerequisite: fact_campus_load (view) casts um6p_gold_features.event_ts INT64 ns → TIMESTAMP.
-- Filters below are TIMESTAMP-to-TIMESTAMP (operational_start = 2024-05-15).

CREATE OR REPLACE VIEW `pfe-smart-eng-achraf.campus_omega.v_fact_campus_load` AS
SELECT
  event_ts,
  DATE(event_ts)                          AS date_key,
  campus_load_kw,
  load_lag_1h,
  load_lag_24h,
  load_lag_168h,
  rolling_mean_24h,
  rolling_std_24h,
  rolling_mean_168h,
  temperature_c,
  relative_humidity_pct,
  temp_x_humidity,
  wind_speed,
  HDD,
  CDD,
  is_weekend,
  is_break
FROM `pfe-smart-eng-achraf.campus_omega.fact_campus_load`
WHERE event_ts >= TIMESTAMP('2024-05-15 00:00:00 UTC')  -- operational_start UM6P
;
