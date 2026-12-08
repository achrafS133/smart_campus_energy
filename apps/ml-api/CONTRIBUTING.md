# Guide de contribution & workflow — Smart-Eng (Jumeau numérique UM6P)

Ce document décrit le **workflow professionnel** pour continuer le projet :
convention Git, cycle CI/CD, cycle de vie MLOps et feuille de route.

---

## 1. Prérequis

| Outil | Version | Rôle |
|-------|---------|------|
| Python | 3.11 | entraînement, features, API |
| Docker + Compose | récent | stack locale (Kafka, MLflow, API, Grafana, Prometheus) |
| Git | récent | versionnement (remote GitLab) |
| Make | optionnel | raccourcis (Linux/macOS/WSL) |

Installation de l'environnement de dev :

```bash
cd apps/ml-api
python -m venv .venv && source .venv/bin/activate   # Windows : .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

---

## 2. Convention Git (GitLab)

- **Branche par défaut** : `master` (protégée).
- **Branches de travail** : `feat/<sujet>`, `fix/<sujet>`, `chore/<sujet>`, `docs/<sujet>`.
- **Commits conventionnels** : `feat:`, `fix:`, `chore:`, `docs:`, `refactor:`, `test:`.
  Référencer les issues avec `#<numéro>`.
- **Merge Requests** : petites, focalisées, avec description à jour. La CI doit être verte.

```bash
git checkout -b feat/um6p-lightgbm-serving
# ... modifs ...
git commit -m "feat: serve LightGBM UM6P behind /predict (#12)"
git push -u origin feat/um6p-lightgbm-serving
```

---

## 3. Cycle CI/CD (`.gitlab-ci.yml`)

Le pipeline se déclenche sur **MR**, **`master`** et **tags**.

```
validate ─► test ─► train ─► build ─► deploy
```

| Étape | Job | Déclenchement | Description |
|-------|-----|---------------|-------------|
| validate | `lint` | MR / master / tag | `ruff` + `black --check` (non bloquant au départ) |
| test | `unit-tests` | MR / master / tag | tests API (`pytest`), rapport JUnit |
| train | `train-um6p` | **manuel** | ré-entraîne UM6P + smoke test avec *gates* (WAPE) ; publie les artefacts |
| build | `build-image` | master / tag | build + push de l'image API vers le registre GitLab (bake le modèle UM6P) |
| deploy | `deploy-cloud-run` | **manuel** (master/tag) | déploiement Cloud Run |

### Variables CI/CD à configurer (Settings > CI/CD > Variables)

| Variable | Exemple | Notes |
|----------|---------|-------|
| `GCP_PROJECT_ID` | `um6p-smart-campus` | projet GCP |
| `GCP_REGION` | `europe-west1` | région Cloud Run |
| `GCP_SA_KEY` | *(JSON)* | clé de compte de service, **masquée** |

> Pour rendre la CI stricte : passer `allow_failure: true` → `false` sur le job `lint`
> une fois le formatage stabilisé (`make format`).

---

## 4. Cycle de vie MLOps

```
 Données (jumeau UM6P)        Entraînement            Registre            Service
 ─────────────────────►  train_um6p_forecast.py ─► MLflow Registry ─► FastAPI /predict
 um6p_hourly_timeline.csv     (multi-modèles)      um6p-xgboost-campus   (MODEL_KIND=um6p)
 weather_benguerir.csv        + Isolation Forest    um6p-anomaly-if       Cloud Run
                              gates : WAPE, fit      (stage Production)    Prometheus/Grafana
```

### Étapes locales

```bash
make train-um6p      # entraîne prévision (8 modèles) + Isolation Forest
make test-um6p       # smoke test end-to-end (gates WAPE + prédiction artefact)
make register-um6p   # enregistre le XGBoost UM6P dans MLflow (stage Production)
make up              # démarre la stack ; API sur http://localhost:8000/docs
make restart         # recrée l'API après édition de serving/main.py (monté en volume)
```

### Modèle servi par l'API

- `MODEL_KIND=um6p` (défaut docker-compose) → **LightGBM campus UM6P**
  (`um6p_lightgbm_campus.pkl`, WAPE ≈ 2,07 %, R² ≈ 0,96). XGBoost reste disponible
  via `UM6P_MODEL_PATH=/app/um6p_artifacts/um6p_xgb_campus.pkl`.
- `MODEL_KIND=ashrae` → modèle ASHRAE historique (schéma de features différent).
- Schéma d'entrée UM6P : voir `Um6pFeatures` dans `pipeline_2_ai/serving/main.py`
  (23 features : cycliques, lags de charge, météo Benguerir, HDD/CDD, interactions).

### Endpoints

| Endpoint | Rôle |
|----------|------|
| `GET /health?validate=true` | santé + prédiction témoin |
| `GET /model-info` | modèle actif, version, nb. de features |
| `POST /predict` | prévision unitaire |
| `POST /predict/batch` | prévision par lot (≤ 1000) |
| `POST /anomaly` | détection d'anomalie (Isolation Forest `um6p-anomaly-if`, UM6P uniquement) |
| `GET /drift` | statut de dérive des données (PSI vs baseline d'entraînement, UM6P uniquement) |
| `POST /reload-model` | rechargement du modèle |
| `GET /metrics` | métriques Prometheus |

Le endpoint `/anomaly` renvoie `is_anomaly`, `label`, `anomaly_score` (sortie
`decision_function` de l'IF ; en-dessous du `threshold`=0 → anomalie) et charge
`um6p_if_campus.pkl` (schéma `AnomalyFeatures`, 16 features). Métriques dédiées :
`anomaly_checks_total`, `anomalies_detected_total`, `anomaly_latency_seconds`.

Le endpoint `/drift` calcule le **Population Stability Index (PSI)** des entrées
récentes (fenêtre glissante) contre une baseline d'entraînement
(`um6p_drift_baseline.json`, généré par `scripts/build_drift_baseline.py`) :
`PSI < 0,10` aucune dérive · `0,10-0,25` modérée · `> 0,25` significative
(candidat au ré-entraînement). Le PSI par feature est exposé via la métrique
`feature_drift_psi{feature=...}` et des règles d'alerte Prometheus
(`pipeline_3_analytics/alerts.yml`) + un panneau Grafana le surveillent.

---

## 5. Services locaux (démo)

| Service | URL | Accès |
|---------|-----|-------|
| API (Swagger) | http://localhost:8000/docs | — |
| MLflow | http://localhost:5000 | — |
| Kafka UI | http://localhost:8080 | — |
| Prometheus | http://localhost:9090 | — |
| Grafana | http://localhost:3000 | `admin` / `smarteng123` |

Windows (hors Make) : `./start_local_stack.ps1` ou `docker compose up -d`.

---

## 6. Definition of Done (par MR)

- [ ] `make lint` et `make test` passent en local.
- [ ] La CI (`validate` + `test`) est verte sur la MR.
- [ ] Si le schéma de features ou le modèle change → tests API mis à jour.
- [ ] Documentation (`README` / `CONTRIBUTING`) à jour si le comportement change.
- [ ] Pas de secret ni de gros binaire committé (voir `.gitignore`).

---

## 7. Feuille de route (next steps)

**Court terme**
- [x] Servir **LightGBM** (meilleur WAPE) : `lightgbm` dans `serving/requirements.txt`, `um6p_lightgbm_campus.pkl` baké par défaut.
- [x] **Pipeline V2** : contrat de features + Gold local + train `--from-gold` + online features + gates (`make pipeline-v2`).
- [ ] Rendre le job `lint` globalement bloquant après `make format` sur toute la base (le job CI `pipeline-v2-check` est déjà bloquant sur le scope V2).
- [x] Tests unitaires `Um6pFeatures` / `MODEL_KIND=um6p` + chemin online V2.

**Moyen terme**
- [x] Endpoint d'anomalies (`/anomaly`) servant l'Isolation Forest (`um6p-anomaly-if`).
- [x] Monitoring de dérive (data drift, PSI) + alertes Prometheus/Grafana (`/drift`).
- [ ] Ré-entraînement planifié (GitLab scheduled pipeline) + promotion automatique si les gates passent.
- [ ] Brancher Gold Spark/Delta continu sur l'entraînement servi (aujourd'hui : Gold parquet local).

**Long terme**
- [ ] Brancher les compteurs réels UM6P (remplacer le jumeau simulé).
- [ ] Boucle d'optimisation HVAC + estimation des économies (MAD).
- [ ] Couche Gold → tableaux de bord Power BI métier.
- [ ] Calibration de l'Isolation Forest sur labels terrain.
- [ ] Feast (ou équivalent) au-delà du contrat versionné local.
