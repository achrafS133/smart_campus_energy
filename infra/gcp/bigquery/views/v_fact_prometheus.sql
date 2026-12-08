-- CAMPUS Ω — Prometheus (métriques API filtrées)
-- Dataset: pfe-smart-eng-achraf.campus_omega

CREATE OR REPLACE VIEW `pfe-smart-eng-achraf.campus_omega.v_fact_prometheus` AS
SELECT
  exported_at,
  metric_name,
  labels,
  value
FROM `pfe-smart-eng-achraf.campus_omega.api_prometheus_metrics`
WHERE metric_name IN (
  'predictions_total',
  'anomaly_checks_total',
  'anomaly_predictions_total',
  'anomaly_latency_seconds_sum',
  'anomaly_latency_seconds_count',
  'feature_drift_psi'
)
;
