# CAMPUS Ω — Power BI (BigQuery)

Checklist rapide pour construire le rapport jury depuis les vues BigQuery `campus_omega`.
Guide complet : [`docs/powerbi-gcp-integration-guide.md`](../docs/powerbi-gcp-integration-guide.md).

## Prérequis GCP

1. Déployer BigLake Gold + vues SQL (`infra/gcp/bigquery/` — voir guide §4–5).
2. Vérifier que `v_dim_date` expose **une ligne par `date_key`** (grain jour).

## Setup Desktop (checklist)

- [ ] **Connexion** — Power BI Desktop → Obtenir des données → **Google BigQuery** → projet `pfe-smart-eng-achraf`, dataset `campus_omega`.
- [ ] **Charger 2 vues minimum** — `v_fact_campus_load`, `v_dim_date` (optionnel MLOps : `v_fact_model_production`, `v_fact_drift`, `v_dim_mlflow_runs`, `v_fact_mlflow_metrics`, `v_dim_model_comparison`, `v_fact_prometheus`, `mlflow_experiments`).
- [ ] **Relation** — `v_dim_date[date_key]` → `v_fact_campus_load[date_key]` (1:N, active).
- [ ] **Table date** — Modélisation → marquer `v_dim_date` comme table de dates, colonne `date_key`.
- [ ] **Table KPIs** — Nouvelle table : `KPIs = ROW("Placeholder", 1)`.
- [ ] **Mesures DAX** — Copier-coller le contenu de [`dax_measures.dax`](dax_measures.dax) dans la table `KPIs` (format des mesures : voir commentaires en fin de fichier).
- [ ] **Thème** — Appliquer `docs/powerbi-theme-campus-omega.json` (voir `docs/powerbi-theme-apply.md`).

## Quatre pages dashboard (layout jury)

| Page | Contenu clé |
|------|-------------|
| **1 — Executive** | WAPE / RMSE / R², charge actuelle, courbe charge, PSI + statut |
| **2 — MLOps** | Runs MLflow, comparaison modèles, stack OK |
| **3 — Drift** | PSI global, features significatives, narrative replay IoT |
| **4 — IoT** | Prédictions / anomalies Prometheus, latence API |

Détail visuels : guide §9 + `docs/powerbi-dashboard-plan.md`.

## Fichiers utiles

| Fichier | Rôle |
|---------|------|
| [`dax_measures.dax`](dax_measures.dax) | Mesures campus + time intelligence + MLOps |
| [`campus_energy/README.md`](campus_energy/README.md) | PBIP legacy (CSV) — ne pas script-éditer `.pbix` |
| `campus_energy_CLEAN.pbix` (racine repo) | Base Desktop manuelle — **seul `.pbix` sûr** |

## Notes

- **`campus_load_kw`** = puissance horaire (kW) ; sommes = proxy kW·h, pas compteur réel.
- **PSI élevé en replay** (~7) = signal MLOps attendu, pas panne modèle (WAPE prod ~2,1 %).
- Ne **jamais** script-éditer / repacker un `.pbix` (corruption Desktop).
