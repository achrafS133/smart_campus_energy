# Smart Campus Energy — Description du projet

**Auteur :** Achraf ER-RAHOUTI  
**Institution :** UMI / UM6P — Master Data Science & Intelligence Artificielle  
**Année :** 2025–2026

---

## 1. Objectifs du projet

Le projet vise à concevoir une **plateforme intelligente de prédiction et d'optimisation énergétique** pour le campus UM6P Benguerir, en l'absence d'accès direct aux compteurs réels. Les objectifs mesurables sont :

| Objectif | Cible | Statut |
|----------|-------|--------|
| Précision prévision horaire | MAPE < 10 % | Atteint (Persistence 7,5 % ; XGBoost prod. ~8 %) |
| Latence ingestion | < 5 min | Kafka/MQTT opérationnel |
| Automatisation | Action si charge > 90 % | Règles Gold layer |
| Reproductibilité | Pipeline + MLflow + notebooks | Livré |
| Restitution | Dashboards Grafana + HorizonX | Livré |

**Questions de recherche :**
1. Peut-on reproduire fidèlement la consommation campus via un jumeau numérique ASHRAE ?
2. Quels algorithmes ML atteignent le seuil MAPE < 10 % à l'horizon horaire ?
3. Comment industrialiser la chaîne (Medallion → ML → API → monitoring) ?

---

## 2. Description des données

### 2.1 Jumeau numérique UM6P (2024–2025)

Le campus est modélisé par **22 salles** réparties sur **3 bâtiments** (GU, School of Science, School of Engineering). Faute de compteurs réels, les profils de puissance proviennent du jeu **ASHRAE Great Energy Predictor III** (consommation électrique réelle de bâtiments nord-américains), **cyclés** sur la timeline 2024–2025. La météo provient d'**Open-Meteo** pour Benguerir (données réelles).

| Attribut | Valeur |
|----------|--------|
| Période | 2024-01-01 → 2025-12-31 |
| Granularité | Horaire |
| Heures totales | 17 544 |
| Relevés | 385 968 (22 salles × 17 544 h) |
| Fichier JSON | `um6p_digital_twin.json` (~165 Mo) |
| Fichier CSV | `um6p_hourly_timeline.csv` (1 ligne/heure campus) |

**Champs par relevé :** `year`, `month`, `day`, `hour`, `date`, `building_id`, `room_id`, `power_kw`, `campus_load_kw`, `temperature_c`, `event_ts`.

### 2.2 Couche Gold ASHRAE (entraînement ML)

Pour l'entraînement des modèles, la couche **Gold** agrège les lectures ASHRAE à l'horaire, enrichies de **24 features** :

- **Temporelles cycliques :** sin/cos heure, jour, mois ; week-end ; jours fériés US
- **Lags :** 1 h, 24 h, 168 h
- **Statistiques glissantes :** moyenne/écart-type 24 h et 168 h
- **Météo :** température air, rosée, vent, couverture nuageuse, pression
- **Dérivées énergétiques :** HDD, CDD, température × heure
- **Bâtiment :** surface (`square_feet`)

**Volume entraînement :** jusqu'à 424 056 échantillons (50 bâtiments ASHRAE) ; évaluation CV sur 80 000 derniers relevés.

---

## 3. Architecture — 3 pipelines

```
Sources (ASHRAE, MQTT, Open-Meteo)
    → Ingestion (EMQX, Kafka, Spark)
    → Medallion (Bronze → Silver → Gold)
    → Feature Engineering (24 variables)
    → ML (10 modèles, MLflow, FastAPI)
    → Serving (Grafana, Prometheus, HorizonX)
```

### Pipeline 1 — Data Engineering
- **Rôle :** ingérer, nettoyer, agréger la télémétrie
- **Technologies :** MQTT, Kafka, PySpark, Delta Lake
- **Sortie :** tables Gold Parquet horaires

### Pipeline 2 — AI Engineering
- **Rôle :** entraîner, évaluer, servir les modèles de prédiction
- **Technologies :** XGBoost, LightGBM, scikit-learn, MLflow, FastAPI
- **Sortie :** modèle `ashrae-xgboost-elec` en Production, API `/predict`

### Pipeline 3 — Analytics & IoT
- **Rôle :** visualisation, alerting, démo temps réel campus
- **Technologies :** Grafana, Prometheus, HorizonX (SSE), Power BI
- **Sortie :** dashboards opérationnels, démo MQTT live

---

## 4. Modèles évalués (10 algorithmes)

Évaluation par **validation croisée temporelle** (3 folds, sans fuite temporelle). Métriques : MAPE, WAPE, RMSE, MAE, R², sMAPE, Bias, temps train/inférence.

| Modèle | Type | MAPE (%) | Rôle |
|--------|------|----------|------|
| Persistence (lag 1h) | Baseline | 7,5 | Référence autocorrélation |
| Moving Avg 24h | Baseline | ~8 | Lissage glissant |
| Seasonal Naive (168h) | Baseline | ~9 | Saisonnalité hebdo |
| Ridge | Linéaire | ~18 | Baseline paramétrique |
| ElasticNet | Linéaire | ~17 | Sélection L1/L2 |
| Random Forest | Ensemble | 7,8 | Meilleur compromis RMSE |
| Extra Trees | Ensemble | ~9 | Variance réduite |
| Gradient Boosting | Boosting | ~12 | sklearn GBDT |
| **XGBoost** | Boosting | 11,1 (CV) / **8** (prod.) | **Production MLflow** |
| LightGBM | Boosting | 10,3 | Alternative rapide |

**Choix production :** XGBoost malgré un MAPE CV légèrement supérieur à Persistence (7,5 %) car :
- généralisation sur **50 bâtiments** et **432k échantillons** (pas seulement lag-1) ;
- intégration **MLOps** (MLflow, export pkl, latence API ~3 ms) ;
- richesse des **24 features** (météo, calendrier, lags, rolling).

Persistence sert de **baseline** ; Random Forest est le meilleur compromis RMSE en CV compacte (80k lignes).

---

## 5. Visualisations générées

| Graphique | Description |
|-----------|-------------|
| `chart_model_comparison.png` | Classement MAPE — 10 modèles |
| `chart_model_comparison_extended.png` | Vue 4 panneaux multi-métriques |
| `chart_metrics_heatmap.png` | Heatmap MAPE/WAPE/RMSE/MAE/R²/sMAPE |
| `chart_rmse_mae_comparison.png` | Erreurs absolues par modèle |
| `chart_r2_comparison.png` | R² par modèle |
| `chart_wape_smape_comparison.png` | Erreurs pondérées |
| `chart_train_time_latency.png` | Coût computationnel |
| `chart_feature_importance.png` | Top features XGBoost |
| `chart_actual_vs_predicted.png` | Série + histogramme résidus |
| `chart_scatter_actual_predicted.png` | Scatter réel vs prédit |
| `chart_campus_load_week.png` | Charge campus semaine type |
| `chart_campus_load_monthly.png` | Profil mensuel 2024–2025 |
| `chart_hourly_profile_um6p.png` | Profil horaire moyen |
| `chart_weekday_weekend_um6p.png` | Semaine vs week-end |
| `chart_data_volumetry.png` | Volumétrie dataset |
| `chart_objectives_kpi.png` | Tableau de bord objectifs |
| `chart_pipeline_detailed.png` | Schéma pipeline détaillé |

---

## 6. Commandes de reproduction

```powershell
# Export dataset UM6P complet
cd apps/iot-edge
python scripts/export_um6p_dataset.py --full-calendar-years

# Comparaison 10 modèles
cd ../..
python scripts/train_and_compare_models.py

# Génération graphiques
python scripts/generate_ml_charts.py

# Présentation
cd deliverables/presentation
pdflatex soutenance.tex
python build_pptx.py
```

---

## 7. Livrables

| Chemin | Contenu |
|--------|---------|
| `deliverables/reports/rapport_avancement.pdf` | Rapport d'avancement |
| `deliverables/presentation/soutenance.pdf` | Présentation soutenance |
| `deliverables/presentation/soutenance_smart_campus.pptx` | PowerPoint |
| `apps/ml-api/fichier.ipynb` | Notebook comparaison modèles |
| `assets/figures/` | Tous les graphiques |
