-- CAMPUS Ω — Drift PSI (normalise la ligne globale vs features)
-- Dataset: pfe-smart-eng-achraf.campus_omega
-- Prérequis: table drift_features (export scripts/export_powerbi_data.py)

CREATE OR REPLACE VIEW `pfe-smart-eng-achraf.campus_omega.v_fact_drift` AS
SELECT
  exported_at,
  COALESCE(NULLIF(feature, ''), '__GLOBAL__') AS feature,
  psi,
  status,
  n_samples,
  overall_status,
  max_psi,
  `window`                                    AS drift_window,
  min_samples,
  enabled,
  CASE WHEN feature IS NULL OR feature = '' THEN TRUE ELSE FALSE END AS is_global_row
FROM `pfe-smart-eng-achraf.campus_omega.drift_features`
;
