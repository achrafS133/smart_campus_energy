-- CAMPUS Ω — Métriques MLflow (pivot-ready pour DAX)
-- Dataset: pfe-smart-eng-achraf.campus_omega

CREATE OR REPLACE VIEW `pfe-smart-eng-achraf.campus_omega.v_fact_mlflow_metrics` AS
SELECT
  m.exported_at,
  m.experiment_id,
  m.experiment_name,
  m.run_id,
  m.run_name,
  m.metric_key,
  m.metric_value,
  m.metric_step,
  TIMESTAMP_MILLIS(CAST(m.metric_timestamp_ms AS INT64)) AS metric_timestamp
FROM `pfe-smart-eng-achraf.campus_omega.mlflow_run_metrics` m
;
