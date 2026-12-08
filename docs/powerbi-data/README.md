# Power BI — Données d'import CAMPUS Ω

Snapshots exportés pour construire le dashboard décrit dans [`../powerbi-dashboard-plan.md`](../powerbi-dashboard-plan.md).

> **Pas de secrets** : les chemins absolus et identifiants ont été supprimés ou réduits au nom de fichier.

---

## Fichiers disponibles

| Fichier | Description | Page Power BI cible |
|---------|-------------|---------------------|
| `model_metrics_summary.csv` | KPI production (WAPE, RMSE, MAE, R²) + statut API | Page 1 — Executive Summary |
| `um6p_model_comparison.csv` | Comparaison des 8 modèles entraînés | Page 2 — Prévision & MLOps |
| `mlflow_experiments.csv` | Liste des expériences MLflow | Page 2 |
| `mlflow_runs.csv` | Runs MLflow (forecast, anomaly, baseline) | Page 2 |
| `mlflow_run_metrics.csv` | Métriques détaillées par run (format long) | Page 2 |
| `drift_features.csv` | PSI par feature + statut global | Page 3 — Drift & Qualité |
| `drift_status.json` | Réponse brute `GET /drift` (référence) | Page 3 |
| `um6p_gold_sample.csv` | 500 dernières lignes Gold (features + charge) | Page 1 & 2 — séries temporelles |
| `um6p_gold_sample_manifest.json` | Métadonnées de l'échantillon | Documentation |
| `api_prometheus_metrics.csv` | Sous-ensemble métriques Prometheus API | Page 5 — Observabilité |
| `export_manifest.json` | Journal de la dernière export | Refresh / debug |

---

## Prérequis

1. **Power BI Desktop** (gratuit) — [téléchargement Microsoft](https://powerbi.microsoft.com/desktop/)
2. Stack locale démarrée pour un refresh live :
   - ML API `:8000`
   - MLflow `:5000`
3. Script de re-export : `scripts/export_powerbi_data.py`

```powershell
# Depuis la racine du repo
python scripts/export_powerbi_data.py
```

---

## Import dans Power BI Desktop

### Étape 1 — Nouveau rapport

1. Ouvrir Power BI Desktop → **Obtenir des données** → **Texte/CSV**
2. Sélectionner le dossier `docs/powerbi-data/`
3. Importer **d'abord** les tables de référence, puis les tables de faits :

**Ordre recommandé :**

1. `mlflow_experiments.csv`
2. `mlflow_runs.csv`
3. `mlflow_run_metrics.csv`
4. `model_metrics_summary.csv`
5. `um6p_model_comparison.csv`
6. `drift_features.csv`
7. `um6p_gold_sample.csv`
8. `api_prometheus_metrics.csv` (optionnel)

### Étape 2 — Types de données

| Colonne | Type Power BI |
|---------|---------------|
| `exported_at` | Date/heure |
| `event_ts` (gold) | Date/heure |
| `start_time_ms`, `end_time_ms`, `metric_timestamp_ms` | Nombre entier → créer colonne calculée `/1000` pour datetime |
| `wape_pct`, `rmse`, `mae`, `r2`, `psi`, `metric_value` | Nombre décimal |
| `model_name`, `run_name`, `feature`, `status` | Texte |

**Colonnes datetime MLflow (Power Query M) :**

```powerquery
DateTimeFromUnixMilliseconds = (ms as nullable number) =>
    if ms = null then null else #datetime(1970,1,1,0,0,0) + #duration(0,0,0,ms/1000)
```

Appliquer sur `start_time_ms` dans `mlflow_runs`.

### Étape 3 — Relations suggérées

Dans **Modèle** (vue diagramme) :

```
mlflow_experiments.experiment_id  ──1:N──►  mlflow_runs.experiment_id
mlflow_runs.run_id                ──1:N──►  mlflow_run_metrics.run_id
```

- **Pas de relation** entre `drift_features`, `model_metrics_summary` et `um6p_gold_sample` : ce sont des snapshots indépendants (KPI cards / jauges).
- `um6p_model_comparison.csv` : table autonome pour graphique en barres (modèle vs WAPE).

Cardinalité : **un-à-plusieurs (1:N)**, filtre croisé : **Simple**, direction : **Unique** (de la dimension vers la fait).

### Étape 4 — Mesures DAX utiles

```dax
WAPE Production = MAX(model_metrics_summary[wape_pct])

RMSE Production = MAX(model_metrics_summary[rmse])

R2 Production = MAX(model_metrics_summary[r2])

PSI Max = MAX(drift_features[max_psi])

Runs MLflow = DISTINCTCOUNT(mlflow_runs[run_id])

Meilleur WAPE Entraînement =
    MINX(
        FILTER(mlflow_run_metrics, mlflow_run_metrics[metric_key] = "WAPE_pct"),
        mlflow_run_metrics[metric_value]
    )
```

### Étape 5 — Visualisations rapides (alignées plan jury)

| Visual | Source | Champ |
|--------|--------|-------|
| Jauge WAPE | `model_metrics_summary` | `wape_pct` (objectif ≤ 5 %) |
| Cartes RMSE / R² | `model_metrics_summary` | `rmse`, `r2` |
| Barres modèles | `um6p_model_comparison` | `model` × `WAPE_%` |
| Table runs MLflow | `mlflow_runs` + `mlflow_run_metrics` | run_name, status, métriques pivotées |
| Jauge PSI | `drift_features` | `max_psi` (ligne sans `feature`) |
| Barres PSI/feature | `drift_features` | `feature` × `psi`, filtre feature non vide |
| Série charge | `um6p_gold_sample` | `event_ts` × `campus_load_kw` (si présent) ou `rolling_mean_24h` |
| KPI API | `model_metrics_summary` | `api_status`, `telemetry_loop` |

---

## Stratégie de refresh

### Mode fichier (recommandé pour soutenance)

1. Avant la démo : `python scripts/export_powerbi_data.py`
2. Dans Power BI : **Accueil → Actualiser** (recharge les CSV du dossier)
3. Vérifier `export_manifest.json` : toutes les entrées `"success": true`

### Mode API (optionnel, avancé)

Pour un refresh sans re-export, créer des requêtes Power Query :

| Endpoint | Usage |
|----------|-------|
| `http://localhost:8000/model-info` | KPI modèle |
| `http://localhost:8000/drift` | PSI live |
| `http://localhost:8000/health` | Statut stack |
| `http://localhost:5000/api/2.0/mlflow/runs/search` | Runs MLflow (POST JSON) |

> Ne pas inclure de clés API ou tokens dans les requêtes — les endpoints locaux sont ouverts.

### Fréquence suggérée

| Donnée | Fréquence |
|--------|-----------|
| Drift / KPI API | Avant chaque session démo (stack live) |
| MLflow runs | Après chaque entraînement (`make train-um6p`) |
| Gold sample | Hebdomadaire ou après rebuild Gold |
| Prometheus metrics | Optionnel, snapshot à la demande |

---

## Captures d'écran (contexte visuel)

Les 11 PNG dans [`../report-screenshots/`](../report-screenshots/) complètent le rapport écrit :

- MLflow, Grafana, Prometheus, Kafka, MinIO, Swagger API, Brain, HorizonX, Command Center, EMQX

Utiliser **Insérer → Image** sur la page « Observabilité » pour ancrer le dashboard aux preuves visuelles.

---

## Dépannage

| Problème | Action |
|----------|--------|
| Export MLflow FAIL | Vérifier `http://localhost:5000/health` |
| Export drift FAIL | Vérifier `http://localhost:8000/drift` (mode UM6P + baseline) |
| Gold sample vide | Lancer `build_um6p_gold.py` puis re-exporter |
| PSI très élevé en démo | Normal si replay IoT actif — documenter la fenêtre glissante (500 samples) |

---

## Checklist « prêt pour Power BI »

- [ ] 11 screenshots dans `docs/report-screenshots/`
- [ ] Plan dashboard lu : `docs/powerbi-dashboard-plan.md`
- [ ] Export réussi : `docs/powerbi-data/export_manifest.json` → `"success": true` partout
- [ ] Rapport `.pbix` créé avec pages 1–3 minimum (Executive, MLOps, Drift)
- [ ] Jauge WAPE ≤ 5 % configurée
- [ ] Relations MLflow (experiments → runs → metrics) actives
- [ ] Refresh testé une fois avant soutenance
