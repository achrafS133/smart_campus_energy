# Soutenance — bloc UM6P ML (jumeau + outage + modèles)

Guide court pour finir le PFE **sans retoucher encore la data**.

## Phrase d'honnêteté (à dire / écrire)

> Les résultats portent sur un **jumeau numérique** (ASHRAE cyclé + météo Benguerir),
> **pas sur des compteurs réels UM6P**. La méthode et le pipeline MLOps sont prêts
> pour un branchement ultérieur aux meters campus.

## Démo jury (5–8 min) — notebook unique

Fichier : `apps/ml-api/pipeline_2_ai/UM6P_Benguerir_SmartCampus_Energy_ML.ipynb`

(Anciens : `validate_outage_if.ipynb`, `um6p_campus_jumeau.ipynb` — fusionnés dans le final.)

| Minute | Section | Message |
|--------|---------|---------|
| 0–1 | Titre + honesty | Jumeau, pas meters réels |
| 1–2 | EDA / RAW | Flatline Jan–Mai = outage (~3172 h à 0 kW) |
| 2–3 | BEFORE/AFTER | mean anom **6 → 230 kW** · ALL PASS |
| 3–5 | Comparaison modèles | Baseline 3,19 · Ridge 2,62 · **XGB 2,09 %** |
| 5–6 | § Train/Test | gap XGB **+0,84 pt** → bon fit (pas d’overfit grave) |
| 6–7 | Isolation Forest | ~140 anom. opérationnelles · MLflow + ONNX |
| 7–8 | Limites | Pas de labels IF · compteurs réels ensuite |

## Chiffres à retenir (run validé)

| KPI | Valeur |
|-----|--------|
| Lignes RAW | 17 544 h |
| `dropped_outage_rows` | **3 383** (19,3 %) |
| Fenêtre clean | 2024-05-27 → 2025-12-31 |
| Charge moyenne clean | ~223 kW |
| Baseline / Ridge / XGBoost WAPE | 3,19 / 2,62 / **2,09 %** |
| XGBoost Train → Test WAPE | 1,25 → 2,09 % (gap +0,84) · **bon fit** |
| XGBoost R² test | 0,96 |
| IF anomalies | ~140 (1 %) · mean ~230 kW (plus des zéros) |
| Artefacts | `um6p_xgb_campus.pkl`, `um6p_if_campus.pkl`, `.onnx` |

## Limites (1 slide / 30 s)

1. **Jumeau** ≠ audit énergétique ONEE / compteurs campus.
2. **IF unsupervised** : contamination ≈ 1 % = hypothèse, pas F1 terrain.
3. Spikes courts 2025 encore présents : IF les flag (OK), hors outage Jan–Mai.
4. Gate F1 ≥ 75 % (ASHRAE labels synthétiques) ≠ métrique du jumeau UM6P.

## Artefacts déjà prêts

```
apps/ml-api/pipeline_2_ai/artifacts/um6p/
  um6p_xgb_campus.pkl
  um6p_if_campus.pkl
  um6p_if_campus.onnx
  um6p_if_campus_meta.json
  um6p_features_sample.parquet
```

MLflow : expérience `UM6P-Campus-Energy`, modèle `um6p-anomaly-if`.

## Ce qu’il ne faut PAS faire maintenant

- Retoucher encore le dataset / seuils
- Relancer des dizaines d’expériences IF
- Claim « données réelles UM6P » ou « F1 clinique » sans labels

## Checklist fin de projet

- [x] Filtre outage early + preuve BEFORE/AFTER
- [x] Notebook final EDA + modèles + Train/Test + IF
- [x] Export pkl / ONNX / MLflow
- [x] Rapport d’avancement (`rapport_avancement.tex`) maj campus ML
- [x] Présentation Beamer + slides oraux maj
- [ ] Relire 1× le notebook avant jury
- [ ] Dire la phrase d’honnêteté à l’oral
