# Plan Dashboard Power BI — CAMPUS Ω (PFE Smart Campus Energy)

> Dashboard exécutif pour soutenance jury : prévision de charge UM6P, détection d'anomalies, drift MLOps et télémétrie IoT.

---

## 1. Objectif du dashboard

Présenter en **5–8 minutes** une vue unifiée du jumeau numérique énergétique :

- Performance du modèle de prévision (LightGBM campus, WAPE ≈ 2,1 %)
- Santé opérationnelle de la pipeline (API, Kafka, MQTT, observabilité)
- Signaux de dérive des données (PSI) et anomalies détectées
- Charge campus en temps réel (HorizonX / télémétrie replay)

---

## 2. KPIs recommandés

| KPI | Source | Seuil / cible | Visual Power BI |
|-----|--------|---------------|-----------------|
| **WAPE prévision** | MLflow runs, `/model-info` | ≤ 5 % (actuel ~2,1 %) | Gauge + sparkline |
| **RMSE / MAE / R²** | MLflow, parquet Gold | RMSE < 10 kW | Cards + barres |
| **Drift PSI global** | `GET /drift`, Prometheus `feature_drift_psi` | PSI < 0,25 stable | Gauge tricolore |
| **PSI par feature** | `/drift` JSON | temp, lag, rolling_mean | Heatmap / barres |
| **Charge prédite vs réelle** | API `/predict`, HorizonX SSE | — | Série temporelle double axe |
| **Anomalies détectées** | `POST /anomaly`, Kafka topic | count / heure | Compteur + timeline |
| **Latence API p95** | Prometheus `http_request_duration_seconds` | < 200 ms | Line chart |
| **Messages MQTT / Kafka** | EMQX, Kafka UI metrics | flux continu | Compteur + aire |
| **Disponibilité stack** | `/health`, Prometheus targets | 100 % UP | Indicateur traffic-light |
| **Économie estimée** | Command Center (cost savings) | kWh évités | Card + waterfall |

---

## 3. Architecture des pages (layout jury)

### Page 1 — Executive Summary
- **Titre** : CAMPUS Ω — Jumeau numérique énergétique UM6P Benguerir
- **Bandeau KPI** : WAPE, charge actuelle (kW), anomalies 24 h, statut drift
- **Carte campus** : heatmap bâtiments / zones (si données occupancy disponibles)
- **Timeline** : charge réelle vs prévue (24–72 h)
- **Statut services** : pastilles MLflow, API, Grafana, Kafka, EMQX, Brain

### Page 2 — Prévision & Modèle MLOps
- Courbe prévision horaire (LightGBM) avec intervalle de confiance
- Comparaison modèles (8 candidats entraînés — tableau WAPE/RMSE depuis MLflow)
- Registre MLflow : `um6p-lightgbm-campus` (Production), `um6p-anomaly-if`
- Feature importance (top 10 features du modèle campus)
- Filtres : date, bâtiment, période opérationnelle (post 2024-05-15)

### Page 3 — Drift & Qualité des données
- Jauge PSI global + détail par feature (`temperature_c`, `relative_humidity_pct`, `load_lag_1h`, `rolling_mean_24h`)
- Histogrammes distribution baseline vs fenêtre courante
- Alertes Prometheus (seuils drift dans `alerts.yml`)
- Tableau des fenêtres où PSI > 0,25 (significant)

### Page 4 — Anomalies & IoT Edge
- Timeline anomalies Isolation Forest (score, sévérité)
- Flux MQTT → Kafka (topics `campus.sensors.raw`, `campus.model.predictions`)
- Dashboard HorizonX : rooms actives, messages totaux
- Carte réseau edge : EMQX → Spark → API → Grafana

### Page 5 — Observabilité & Pipeline
- Métriques Prometheus : requêtes/s, erreurs 5xx, latence
- État cibles scrape (API `:8000/metrics`, Prometheus self)
- Volumes MinIO (artefacts Delta / MLflow S3) si stack IoT complète
- Logs incidents (optionnel : export Loki si déployé)

### Page 6 — Assistant & Décision (optionnel)
- Statistiques Brain chatbot (sessions, intents énergie)
- Recommandations générées (réduction charge, maintenance prédictive)

---

## 4. Sources de données à connecter

| Source | Type | Connexion Power BI | Fréquence refresh |
|--------|------|--------------------|-------------------|
| **Parquet Gold UM6P** | Fichier | `pipeline_2_ai/data/gold/` ou export CSV | Quotidien |
| **MLflow Tracking** | REST API `:5000` | Power Query → JSON experiments/runs | À la demande |
| **ML API** | REST | `/health`, `/model-info`, `/drift`, `/metrics` | DirectQuery ou 5 min |
| **Prometheus** | PromQL | Export CSV via API ou Grafana Infinity plugin → Power BI | 1 min |
| **Grafana** | Snapshot PNG / CSV | Export dashboard Smart-Eng API | Manuel (rapport) |
| **HorizonX** | REST/SSE | `http://localhost:8888/api/state`, `/events` | Temps réel (DirectQuery) |
| **Kafka** (optionnel) | Connecteur | Export batch depuis consumer Python → parquet | Batch |
| **MinIO / Delta** | S3-compatible | Power BI S3 connector ou export parquet local | Hebdomadaire |

### Requêtes PromQL utiles
```promql
rate(http_requests_total{job="smart-eng-api"}[5m])
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))
feature_drift_psi
```

### Endpoint drift (JSON → Power Query)
```
GET http://localhost:8000/drift
→ Table.FromRecords avec colonnes feature, psi, status, n_samples
```

---

## 5. Types de visuels recommandés

| Besoin | Visuel Power BI | Notes |
|--------|-----------------|-------|
| WAPE / PSI | **Gauge** avec zones vert/orange/rouge | Seuils : WAPE 5 %, PSI 0,1 / 0,25 |
| Charge campus | **Line chart** (area stacked) | Réel vs prédit, axe kW |
| Bâtiments | **Matrix heatmap** ou **Map** (lat/lon UM6P) | Si geo disponible |
| Modèles MLflow | **Table** + **Clustered bar** | WAPE par algorithme |
| Drift features | **Heatmap** (feature × date) | PSI rolling 7 j |
| Anomalies | **Scatter** ou **Ribbon chart** | Score IF vs timestamp |
| Stack health | **Card** + **Traffic lights** | 1 card par service |
| Pipeline IoT | **Sankey** ou **Decomposition tree** | MQTT → Kafka → API → Grafana |
| Économies | **Waterfall chart** | kWh économisés par action |

---

## 6. Thème visuel (professionnel PFE)

- **Palette** (thème **clair** — cf. [`powerbi-theme-apply.md`](./powerbi-theme-apply.md)) :
  navy UM6P `#003366`, teal énergie `#0096A0`, status `#1E8449` / `#E67E22` / `#C0392B`,
  cartes blanches sur fond de page atténué à 88 %
- **Police** : Segoe UI / Calibri, titres 18–24 pt
- **Logo** : UM6P + titre projet CAMPUS Ω en en-tête fixe
- **Captures** : utiliser `docs/report-screenshots/` comme visuels statiques dans le rapport PowerPoint / mémoire
- **Mode clair** : Command Center et Grafana restent sombres, mais le rapport BI est
  projeté et exporté en PDF → le clair tient mieux

---

## 7. Plan de mise en œuvre (étapes)

1. **Export données statiques** : parquet Gold → CSV, runs MLflow → JSON
2. **Créer dataset Power BI** : modèle en étoile (dim_time, dim_building, fact_load, fact_anomaly, fact_drift)
3. **Mesures DAX** :
   - `WAPE = SUM(ABS(Actual - Forecast)) / SUM(Actual)`
   - `PSI_Max = MAX(Drift[psi])`
   - `Anomaly_Rate = COUNTROWS(Anomalies) / COUNTROWS(Observations)`
4. **Pages 1–4** prioritaires pour jury ; pages 5–6 en annexe
5. **Refresh planifié** : Power BI Gateway si API locale, sinon export batch avant soutenance
6. **Intégrer screenshots** : MLflow, Grafana, Swagger, Command Center, HorizonX (dossier `docs/report-screenshots/`)

---

## 8. Checklist soutenance

- [ ] Page Executive avec WAPE < 5 % visible
- [ ] Drift PSI expliqué (baseline vs replay télémétrie)
- [ ] Démo live Command Center + capture statique en backup
- [ ] Lien MLflow Production stage
- [ ] Schéma pipeline (Kafka → API → Grafana) en annexe
- [ ] Export PDF du dashboard pour jury offline

---

## 9. Références projet

| Ressource | URL locale |
|-----------|------------|
| API Swagger | http://localhost:8000/docs |
| MLflow | http://localhost:5000 |
| Grafana | http://localhost:3000 (admin / smarteng123) |
| Prometheus | http://localhost:9090 |
| Command Center | http://localhost:5173/command-center |
| HorizonX | http://localhost:8888/dashboard.html |
| Brain | http://localhost:8091 |
| MinIO Console | http://localhost:9001 |
| Kafka UI | http://localhost:8080 |
| EMQX | http://localhost:18083 |

*Document généré pour le PFE CAMPUS Ω — UM6P Benguerir.*
