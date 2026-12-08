# Liste des figures et tableaux — Rapport PFE CAMPUS Ω

Companion de [`rapport-pfe-campus-omega.md`](./rapport-pfe-campus-omega.md) (version mémoire PRO, structure type jury).  
Captures stack : `docs/report-screenshots/` sauf mention contraire.

## Figures

| N° | Légende (FR) | Fichier / source | Chapitre | Statut |
|----|--------------|------------------|----------|--------|
| **1.1** | Positionnement institutionnel UMI ↔ UM6P | Schéma conceptuel (à dessiner / Eraser) | Ch. 1 | Optionnel |
| **1.2** | Organisation temporelle du PFE (Gantt) | Schéma phases P1–P6 | Ch. 1 | Optionnel |
| **2.1** | Architecture Medallion Bronze → Gold | Schéma / Eraser | Ch. 2 | OK (schéma) |
| **2.2** | Miroir Local ↔ GCP | `docs/architecture-gcp.md` + Mermaid | Ch. 2 | OK |
| **3.1** | Architecture exécutive CAMPUS Ω | [Eraser](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy) · `assets/figures/chart_pipeline_v2_eraser*.png` | Ch. 3 | OK |
| **3.2** | Stockage objet MinIO | `05-minio-console.png` | Ch. 3 | OK |
| **3.3** | Broker MQTT EMQX | `10-emqx-dashboard.png` | Ch. 3 | OK |
| **3.4** | Topics Kafka | `04-kafka-ui.png` | Ch. 3 | OK |
| **3.5** | HorizonX télémétrie live | `08-horizonx-dashboard.png` | Ch. 3 | OK |
| **4.1** | Expériences MLflow | `01-mlflow-experiments.png` | Ch. 4 | OK |
| **4.2** | API Swagger | `06-ml-api-swagger.png` | Ch. 4 | OK |
| **4.3** | Brain dashboard | `07-brain-dashboard.png` | Ch. 4 | OK |
| **5.1** | Power BI — Executive | `12-powerbi-executive.png` | Ch. 5 | **PLACEHOLDER** |
| **5.2** | Power BI — MLOps | `13-powerbi-mlops.png` | Ch. 5 | **PLACEHOLDER** |
| **5.3** | Power BI — Drift | `14-powerbi-drift.png` | Ch. 5 | **PLACEHOLDER** |
| **5.4** | Power BI — IoT | `15-powerbi-iot.png` | Ch. 5 | **PLACEHOLDER** |
| **5.5** | Grafana login | `02-grafana-login.png` | Ch. 5 | OK |
| **5.6** | Prometheus targets | `03-prometheus-targets.png` | Ch. 5 | OK |
| **5.7** | Grafana campus | `11-grafana-campus-dashboard.png` | Ch. 5 | OK |
| **5.8** | Command Center | `09-command-center.png` | Ch. 5 | OK |

## Placeholders Power BI (à compléter)

Le dashboard Power BI n'est **pas encore finalisé**. Dans le mémoire, les figures 5.1–5.4 sont marquées ainsi :

```
[PLACEHOLDER FIGURE — Power BI Executive — docs/report-screenshots/12-powerbi-executive.png]
[PLACEHOLDER FIGURE — Power BI MLOps — docs/report-screenshots/13-powerbi-mlops.png]
[PLACEHOLDER FIGURE — Power BI Drift — docs/report-screenshots/14-powerbi-drift.png]
[PLACEHOLDER FIGURE — Power BI IoT — docs/report-screenshots/15-powerbi-iot.png]
```

Chaque placeholder réserve ~demi-page pour la capture finale. Ne pas présenter les PNG actuels comme dashboard « terminé » si le canevas est encore partiel.

### Checklist après finalisation Desktop

1. Ouvrir **uniquement** `campus_energy_CLEAN.pbix` (layout Desktop, pas Mobile).  
2. Actualiser les données (`scripts/export_powerbi_data.py` puis Refresh).  
3. Capturer Executive / MLOps / Drift / IoT → écraser `12`–`15`.  
4. Retirer les blocs PLACEHOLDER du `.md` et régénérer DOCX/PDF.  

## Tableaux numérotés

Voir la liste dans `rapport-pfe-campus-omega.md` (Tableaux 1.1–5.5).

## KPIs de référence (exports 2026-08-04 / captures 2026-08-05)

WAPE ≈ 2,07 % · RMSE ≈ 6,53 · R² ≈ 0,96 · Charge ≈ 211 kW · Anomalies = 140 · PSI max ≈ 6,97.

## Note

Sur `campus_energy_CLEAN.pbix`, la page Executive porte les visuals KPI lorsque le canevas est peuplé ; les onglets MLOps / Drift / IoT structurent le rapport (modèle chargé) et peuvent avoir un canevas encore partiel — d'où les **placeholders** du chapitre 5.
