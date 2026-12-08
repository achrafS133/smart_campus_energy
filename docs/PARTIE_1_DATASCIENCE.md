# Partie 1 — Data Science

**Projet :** CAMPUS Ω — Jumeau numérique énergétique UM6P Benguerir  
**Auteur :** Achraf ER-RAHOUTI · UMI / UM6P · 2025–2026  
**Périmètre :** dataset, exploration, feature engineering, entraînement et sélection de modèles

> **Phrase d'honnêteté (soutenance)**  
> Les résultats portent sur un **jumeau numérique** (profils ASHRAE cyclés + météo réelle Benguerir), **pas sur des compteurs campus en direct**. La méthode et les pipelines MLOps sont prêts pour un branchement ultérieur aux compteurs réels.

---

## 1. Vue d'ensemble

La Partie 1 couvre la chaîne **données → features → modèles → évaluation** pour la prévision horaire de charge campus et la détection d'anomalies. Elle s'appuie sur un notebook principal de soutenance et des scripts reproductibles dans `apps/ml-api/`.

```mermaid
flowchart LR
  subgraph Sources["Sources"]
    ASHRAE["ASHRAE GEP III<br/>profils horaires"]
    METEO["Open-Meteo<br/>Benguerir 32.22°N"]
  end

  subgraph Prep["Préparation"]
    TWIN["Jumeau UM6P<br/>2024–2025"]
    OUT["Filtre outage<br/>Jan–Mai 2024"]
    FEAT["23 features<br/>cycliques + lags + météo"]
  end

  subgraph ML["Modélisation"]
    CMP["8 modèles<br/>comparaison WAPE"]
    LGBM["LightGBM champion<br/>WAPE 2,07 %"]
    IF["Isolation Forest<br/>anomalies opérationnelles"]
  end

  ASHRAE --> TWIN
  METEO --> TWIN
  TWIN --> OUT --> FEAT --> CMP --> LGBM
  FEAT --> IF
```

---

## 2. Dataset UM6P — jumeau numérique

### 2.1 Méthodologie ASHRAE + météo Benguerir

Le campus UM6P Benguerir n'étant pas accessible via compteurs réels au moment du PFE, un **jumeau numérique** a été construit :

| Couche | Source | Rôle |
|--------|--------|------|
| Profils de charge | [ASHRAE Great Energy Predictor III](https://www.kaggle.com/c/ashrae-energy-prediction) (meter=0, horaire) | Courbes de consommation réalistes, mappées sur des salles campus |
| Calendrier | Re-daté **2024-01-01 → 2025-12-31** | 17 544 heures couvrant deux années complètes |
| Météo | **Open-Meteo Archive API** — Benguerir (32,22°N, −7,93°E) | Température, humidité, vent horaires |

Documentation détaillée : [`data/UM6P_DIGITAL_TWIN.md`](../data/UM6P_DIGITAL_TWIN.md)

### 2.2 Chemins des fichiers

| Fichier | Chemin | Description |
|---------|--------|-------------|
| Timeline campus horaire | `data/um6p_hourly_timeline.csv` | Charge campus + pôles (GU, Science, Engineering) + météo |
| Météo Benguerir | `data/weather_benguerir.csv` | Export Open-Meteo autonome |
| Métadonnées bâtiments | `data/building_metadata_external.csv` | Mapping ASHRAE → campus |
| Copie IoT | `apps/iot-edge/data/` | Mêmes exports pour simulation MQTT / replay |
| Table ASHRAE brute | `data/leak.feather` | Requis pour régénérer le jumeau (gitignored) |

### 2.3 Régénération du dataset

```powershell
cd apps/iot-edge
$env:ASHRAE_LEAK_PATH = "..\..\data\leak.feather"
python scripts/export_um6p_dataset.py --full-calendar-years --timeline-only
```

Aucune clé API Open-Meteo n'est requise (archive publique).

---

## 3. Fenêtre opérationnelle et filtre outage

### 3.1 Problème identifié en EDA

L'exploration révèle une **flatline Jan–Mai 2024** : ~3 172 heures à 0 kW correspondant à une période de capteurs inactifs / données corrompues, **pas** à une consommation réelle nulle.

![Outage mensuel — flatline Jan–Mai 2024](../assets/figures/um6p_notebook/05_outage_monthly.png)

### 3.2 Règles de filtrage (early filter)

Le filtre s'applique **avant** tout lag, rolling ou scaling — implémenté dans `apps/ml-api/pipeline_2_ai/features/um6p_preprocessing.py` :

| Règle | Paramètre | Effet |
|-------|-----------|-------|
| Coupure calendaire | `operational_start = "2024-05-15"` | Supprime toute heure antérieure |
| Seuil de charge | `min_load_kw = 1.0` | Élimine les lectures résiduelles proches de zéro |
| QC outage | `outage_min_hours = 6` | Flag diagnostic (runs consécutifs à 0 kW) |

**Résultat validé :**

| KPI | Valeur |
|-----|--------|
| Lignes RAW | 17 544 h |
| `dropped_outage_rows` | **3 383** (~19,3 %) |
| Fenêtre clean | 2024-05-27 → 2025-12-31 |
| Charge moyenne post-filtre | ~223 kW |

![Profils temporels avant/après filtre](../assets/figures/um6p_notebook/02_profils_temporels.png)

### 3.3 Impact sur Isolation Forest

Sans filtre early, IF apprenait que « normal = 0 kW » et générait des faux positifs massifs. Après filtre : mean anomalie **6 → 230 kW** — cohérent avec le régime opérationnel.

---

## 4. Feature engineering

### 4.1 Vue d'ensemble (23 features servies)

| Famille | Features | Rôle |
|---------|----------|------|
| Cycliques temporelles | `hour_sin/cos`, `dow_sin/cos`, `month_sin/cos`, `doy_sin/cos` | Patterns non-linéaires (jour, semaine, saison) |
| Calendrier campus | `is_weekend`, `is_break` | Vacances / week-ends UM6P |
| Lags & rolling | `load_lag_1h/24h/168h`, `rolling_mean_24h/168h`, `rolling_std_24h` | Inertie thermique et autocorrélation |
| Météo Benguerir | `temperature_c`, `relative_humidity_pct`, `wind_speed` | Climat local |
| Interactions | `temp_x_hour`, `temp_x_humidity`, `HDD`, `CDD` | Degrés-jours chauffage/climatisation |

Schéma API servi : `Um6pFeatures` dans `apps/ml-api/pipeline_2_ai/serving/main.py`.

![Corrélations et distribution météo](../assets/figures/um6p_notebook/03_poles_meteo.png)

### 4.2 Pôles campus

Trois pôles agrégés : **GU**, **Science**, **Engineering**. En entraînement, les parts relatives (`use_pole_shares=True`) remplacent les kW bruts pour éviter la multicolinéarité quasi parfaite avec la charge campus totale.

---

## 5. Split train / validation

Split **temporel strict** (pas de shuffle) — cohérent notebook ↔ scripts :

| Ensemble | Période | Lignes |
|----------|---------|--------|
| Train | 2024-05-27 → 2025-09-06 | 11 194 |
| Test | 2025-09-06 → 2025-12-31 | 2 799 |

![Split temporel train / test](../assets/figures/um6p_notebook/08_split_temporel.png)

Gate qualité CI : **WAPE test < 3 %** (`apps/ml-api/pipeline_2_ai/scripts/test_um6p_pipeline.py`).

---

## 6. Notebooks

### 6.1 Notebook principal (soutenance)

**Fichier :** [`apps/ml-api/pipeline_2_ai/UM6P_Benguerir_SmartCampus_Energy_ML.ipynb`](../apps/ml-api/pipeline_2_ai/UM6P_Benguerir_SmartCampus_Energy_ML.ipynb)

Notebook unique jury-ready couvrant :

1. Honnêteté jumeau numérique
2. EDA distributions / corrélations / profils temporels
3. Filtre outage BEFORE/AFTER
4. Comparaison 8 modèles + diagnostic overfit
5. Isolation Forest + export artefacts
6. Limites et perspectives compteurs réels

| Minute | Section | Message clé |
|--------|---------|-------------|
| 0–1 | Titre + honesty | Jumeau, pas meters réels |
| 1–2 | EDA / RAW | Flatline Jan–Mai = outage |
| 2–3 | BEFORE/AFTER | Mean anom 6 → 230 kW |
| 3–5 | Comparaison modèles | LightGBM **2,07 %** WAPE |
| 5–6 | Train/Test | Gap WAPE < 1,5 pt → bon fit |
| 6–7 | Isolation Forest | ~140 anomalies opérationnelles |
| 7–8 | Limites | Pas de labels IF terrain |

### 6.2 Notebooks complémentaires

| Notebook | Rôle |
|----------|------|
| `validate_outage_if.ipynb` | Validation isolée filtre outage + IF (fusionné dans le principal) |
| `um6p_campus_jumeau.ipynb` | Prototype early jumeau campus |
| `models_api.ipynb` | Tests schémas API / inférence |
| `fichier.ipynb` | Brouillon expérimental |

---

## 7. Comparaison des 8 modèles

Entraînement reproductible : `apps/ml-api/pipeline_2_ai/training/train_um6p_forecast.py`

| Modèle | WAPE test (%) | RMSE | R² | Verdict |
|--------|---------------|------|-----|---------|
| **LightGBM** | **2,066** | 6,529 | 0,960 | **Champion prod.** |
| ExtraTrees | 2,077 | 6,624 | 0,959 | Très proche |
| HistGBM | 2,077 | 6,555 | 0,960 | Très proche |
| XGBoost | 2,130 | 6,754 | 0,958 | Fort candidat historique |
| RandomForest | 2,206 | 7,153 | 0,952 | Acceptable |
| Ridge | 2,629 | 8,096 | 0,939 | Linéaire limité |
| ElasticNet | 2,668 | 8,264 | 0,936 | Linéaire limité |
| Baseline (lag_1h) | 3,185 | 10,653 | 0,894 | Référence naïve |

Source : `apps/ml-api/pipeline_2_ai/artifacts/um6p/um6p_model_comparison.csv`

![Comparaison modèles — classement WAPE](../assets/figures/um6p_notebook/11_model_comparison.png)

![Train vs Test — diagnostic overfit](../assets/figures/um6p_notebook/09_overfit_bars.png)

**Choix production :** LightGBM (`um6p_lightgbm_campus.pkl`) — meilleur WAPE, inférence rapide, intégration MLflow mature. Gate : WAPE < 3 %.

Commandes Makefile :

```powershell
cd apps/ml-api
make train-um6p      # entraîne les 8 modèles + export pkl
make test-um6p       # gates WAPE + outage filter
make register-um6p   # promotion MLflow Production
```

---

## 8. Détection d'anomalies (Isolation Forest)

| Paramètre | Valeur |
|-----------|--------|
| Script | `training/train_um6p_anomaly.py` |
| Contamination | ~1 % (hypothèse unsupervised) |
| Anomalies détectées | ~140 heures (~1 %) |
| Artefact | `um6p_if_campus.pkl` + export ONNX edge |
| Registre MLflow | `um6p-anomaly-if` → Production |

![Isolation Forest — anomalies opérationnelles](../assets/figures/um6p_notebook/13_isolation_forest.png)

> **Limite :** IF unsupervised — pas de F1 terrain sans labels réels. La contamination 1 % est une hypothèse de design, pas une métrique clinique.

---

## 9. Figures et diagrammes

### 9.1 Figures notebook (assets)

| Figure | Fichier |
|--------|---------|
| Distributions RAW | `assets/figures/um6p_notebook/01_distributions.png` |
| Profils temporels | `assets/figures/um6p_notebook/02_profils_temporels.png` |
| Pôles + météo | `assets/figures/um6p_notebook/03_poles_meteo.png` |
| Corrélations / zéros | `assets/figures/um6p_notebook/04_correlations_zeros.png` |
| Outage mensuel | `assets/figures/um6p_notebook/05_outage_monthly.png` |
| Split temporel | `assets/figures/um6p_notebook/08_split_temporel.png` |
| Overfit bars | `assets/figures/um6p_notebook/09_overfit_bars.png` |
| Comparaison modèles | `assets/figures/um6p_notebook/11_model_comparison.png` |
| Isolation Forest | `assets/figures/um6p_notebook/13_isolation_forest.png` |

Manifeste complet : `assets/figures/charts_manifest.json`

### 9.2 Pipeline globale (contexte Partie 2)

La Partie 1 alimente la couche ML de la pipeline globale :

![Pipeline CAMPUS Ω](../assets/figures/chart_pipeline_v2_eraser_hd.png)

Diagramme éditable : [Eraser — Global Pipeline V2](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy)

---

## 10. Artefacts produits

```
apps/ml-api/pipeline_2_ai/artifacts/um6p/
├── um6p_lightgbm_campus.pkl      ← modèle prod. forecast
├── um6p_if_campus.pkl            ← détecteur anomalies
├── um6p_if_campus.onnx           ← inférence edge IoT
├── um6p_drift_baseline.json      ← baseline PSI (Partie 2)
├── um6p_model_comparison.csv     ← tableau 8 modèles
├── um6p_forecast_meta.json       ← métadonnées run
└── um6p_train_test_fit.csv       ← diagnostic overfit
```

---

## 11. Limites et perspectives

1. **Jumeau ≠ audit énergétique** — pas de validation ONEE / compteurs campus.
2. **IF sans labels** — contamination ≈ 1 % = hypothèse, pas F1 mesuré terrain.
3. **Spikes courts 2025** — IF les signale (comportement attendu), distincts de l'outage Jan–Mai.
4. **Prochaine étape** — branchement compteurs réels UM6P avec la même fenêtre opérationnelle et le schéma `Um6pFeatures`.

---

## 12. Documentation liée

- [Partie 2 — MLOps & Engineering](./PARTIE_2_MLOPS_ENGINEERING.md)
- [`docs/architecture/MLOPS_DRIFT_RETRAIN.md`](./architecture/MLOPS_DRIFT_RETRAIN.md)
- [`deliverables/docs/SOUTENANCE_UM6P_ML.md`](../deliverables/docs/SOUTENANCE_UM6P_ML.md)
- [`apps/ml-api/CONTRIBUTING.md`](../apps/ml-api/CONTRIBUTING.md)
