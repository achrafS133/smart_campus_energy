-- CAMPUS Ω — Dimension temps (depuis Gold UM6P)
-- Dataset: pfe-smart-eng-achraf.campus_omega
-- Prérequis: fact_campus_load (view) — TIMESTAMP event_ts from um6p_gold_features Parquet
-- Filtre operational_start UM6P (outage Jan–Mai exclu); TIMESTAMP-to-TIMESTAMP compare
-- Grain: one row per calendar day (date_key UNIQUE). Hourly grain stays on v_fact_campus_load.

CREATE OR REPLACE VIEW `pfe-smart-eng-achraf.campus_omega.v_dim_date` AS
SELECT
  DATE(event_ts)                          AS date_key,
  EXTRACT(YEAR FROM DATE(event_ts))       AS year,
  EXTRACT(MONTH FROM DATE(event_ts))      AS month,
  EXTRACT(DAY FROM DATE(event_ts))        AS day,
  EXTRACT(DAYOFWEEK FROM DATE(event_ts))  AS day_of_week,
  -- hour omitted: date dim is calendar-day grain; use v_fact_campus_load.event_ts for hourly analysis
  MAX(is_weekend)                         AS is_weekend,  -- constant per calendar day
  MAX(is_break)                           AS is_break      -- 1 if any hour on that day is break
FROM `pfe-smart-eng-achraf.campus_omega.fact_campus_load`
WHERE event_ts >= TIMESTAMP('2024-05-15 00:00:00 UTC')  -- operational_start UM6P
GROUP BY date_key
;
