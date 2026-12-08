# Focus UM6P — plan oral (ordre logique)

Notebook démo : `apps/ml-api/pipeline_2_ai/UM6P_Benguerir_SmartCampus_Energy_ML.ipynb`

---

## 1 — Contexte
**Titre :** Smart Campus énergie — jumeau UM6P Benguerir  
**Points :**
- Objectif : prévoir la charge campus + détecter anomalies
- Contrainte : pas d’accès compteurs réels → **jumeau numérique**
- Stack : preprocessing → XGBoost / Isolation Forest → MLflow + ONNX

## 2 — Problème data
**Titre :** Outage Jan–Mai 2024  
**Points :**
- ~18 % d’heures à 0 kW · mois 1–4 : >90 % nulles
- IF croyait que 0 = normal → faux positifs (mean anom. ~6 kW)
- Cause : outage / mapping jumeau, **pas** une anomalie métier

## 3 — Fix & validation
**Titre :** Filtre early + preuve BEFORE/AFTER  
**Points :**
- Cut `event_ts ≥ 2024-05-15` + `campus_load_kw > 1` **avant** lags / RobustScaler
- `dropped_outage_rows = 3 383` (loggé MLflow)
- AFTER mean anomalie **~230 kW** · anom ≤ 1 kW = **0 %** · checklist **ALL PASS**

## 4 — Comparaison modèles
**Titre :** Pourquoi XGBoost ?  
**Tableau :**
| Modèle | WAPE | RMSE | R² |
|--------|------|------|-----|
| Baseline lag-1h | 3,19 % | 10,7 | 0,89 |
| Ridge | 2,62 % | 8,1 | 0,94 |
| **XGBoost** | **2,09 %** | **6,7** | **0,96** |

- Split **temporel** 80/20 (pas de shuffle → pas de fuite)
- Features : `load_lag_1h/24h/168h`, rolling, calendrier, météo Benguerir

## 5 — Généralisation
**Titre :** Overfit / underfit — Train vs Test  
**Points :**
- XGBoost : WAPE train 1,25 % · test 2,09 % · gap **+0,84 pt** → **bon fit**
- Règle : Train≪Test = overfit · les deux mauvais = underfit · écart faible + Test bas = OK
- IF : ~140 anomalies opérationnelles (pics/chutes), plus des flatlines

## 6 — Limites & suite
**Titre :** Honnêteté + perspectives  
**Points :**
- Résultats = **jumeau**, pas meters UM6P
- IF unsupervised (contamination ~1 %), pas de F1 terrain
- Suite : compteurs réels · actuateurs · Power BI Gold
