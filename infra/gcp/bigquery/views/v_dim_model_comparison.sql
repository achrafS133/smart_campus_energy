-- CAMPUS Ω — Comparaison modèles (8 candidats entraînés)
-- Dataset: pfe-smart-eng-achraf.campus_omega
-- Table de référence — aucune relation Power BI requise

CREATE OR REPLACE VIEW `pfe-smart-eng-achraf.campus_omega.v_dim_model_comparison` AS
SELECT
  model,
  `WAPE_%`    AS wape_pct,
  RMSE        AS rmse,
  MAE         AS mae,
  R2          AS r2,
  RANK() OVER (ORDER BY `WAPE_%` ASC) AS rank_by_wape
FROM `pfe-smart-eng-achraf.campus_omega.um6p_model_comparison`
;
