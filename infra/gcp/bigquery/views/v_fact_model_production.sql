-- CAMPUS Ω — KPI production (snapshot API)
-- Dataset: pfe-smart-eng-achraf.campus_omega
-- Table isolée — aucune relation Power BI requise

CREATE OR REPLACE VIEW `pfe-smart-eng-achraf.campus_omega.v_fact_model_production` AS
SELECT
  exported_at,
  model_name,
  model_stage,
  model_version,
  model_kind,
  n_features,
  wape_pct,
  rmse,
  mae,
  r2,
  api_status,
  model_loaded,
  anomaly_loaded,
  telemetry_loop
FROM `pfe-smart-eng-achraf.campus_omega.model_metrics_summary`
;
