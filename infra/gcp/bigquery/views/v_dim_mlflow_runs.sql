-- CAMPUS Ω — MLflow runs (timestamps convertis)
-- Dataset: pfe-smart-eng-achraf.campus_omega
-- Relation Power BI: v_dim_mlflow_runs[run_id] → v_fact_mlflow_metrics[run_id] (1:N)

CREATE OR REPLACE VIEW `pfe-smart-eng-achraf.campus_omega.v_dim_mlflow_runs` AS
SELECT
  exported_at,
  experiment_id,
  experiment_name,
  run_id,
  run_name,
  status,
  TIMESTAMP_MILLIS(CAST(start_time_ms AS INT64))  AS start_time,
  TIMESTAMP_MILLIS(CAST(end_time_ms AS INT64))    AS end_time,
  artifact_uri
FROM `pfe-smart-eng-achraf.campus_omega.mlflow_runs`
;
