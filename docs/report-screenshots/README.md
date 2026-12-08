# Captures pour le rapport PFE — Campus Ω

Dossier des captures d’écran de la plateforme (pipeline MLOps + dashboard Power BI) à intégrer dans le mémoire / rapport professionnel.

**Source Power BI :** `campus_energy_CLEAN.pbix` (Power BI Desktop)  
**Date des captures PBI :** 2026-08-05

---

## Inventaire

| Fichier | Contenu | Légende suggérée (FR) |
|---------|---------|------------------------|
| `01-mlflow-experiments.png` | UI MLflow — expériences / runs | **Figure X.** Suivi d’expériences MLflow (entraînement et comparaison des modèles UM6P). |
| `02-grafana-login.png` | Écran Grafana | **Figure X.** Interface Grafana pour le monitoring opérationnel. |
| `03-prometheus-targets.png` | Cibles Prometheus | **Figure X.** État des cibles Prometheus (scraping des métriques API / infra). |
| `04-kafka-ui.png` | Kafka UI | **Figure X.** Supervision des topics Kafka (ingestion temps réel). |
| `05-minio-console.png` | Console MinIO | **Figure X.** Stockage objet MinIO (artefacts / données pipeline). |
| `06-ml-api-swagger.png` | FastAPI Swagger `/docs` | **Figure X.** API de serving ML (documentation OpenAPI). |
| `07-brain-dashboard.png` | Brain / copilote | **Figure X.** Tableau de bord Brain (assistant / knowledge). |
| `08-horizonx-dashboard.png` | HorizonX | **Figure X.** Interface HorizonX (mode sombre recommandé pour le mémoire ; bascule Dark/Light en header). |
| `09-command-center.png` | Command Center | **Figure X.** Command Center — vue opérationnelle campus. |
| `10-emqx-dashboard.png` | EMQX | **Figure X.** Broker MQTT EMQX (télémétrie IoT). |
| `11-grafana-campus-dashboard.png` | Dashboard Grafana campus | **Figure X.** Dashboard Grafana campus énergie. |
| `12-powerbi-executive.png` | Power BI Desktop — modèle + canevas | **Figure X.** Rapport Power BI Campus Ω — environnement Desktop et modèle de données (tables KPIs, MLflow, drift, gold). |
| `13-powerbi-mlops.png` | Power BI — page MLOps (souvent canevas vide dans CLEAN) | **Figure X.** Organisation du rapport Power BI — page MLOps (tables MLflow chargées). |
| `14-powerbi-drift.png` | Power BI — page Drift / structure | **Figure X.** Organisation du rapport Power BI — page Drift (`drift_features` dans le modèle). |
| `15-powerbi-iot.png` | Power BI — page IoT / structure | **Figure X.** Organisation du rapport Power BI — page IoT (métriques Prometheus dans le modèle). |

### Note — page Executive (KPIs)

Sur le build CLEAN, la page **Executive** affiche les KPI :

- WAPE ≈ **2,07 %** · RMSE ≈ **6,53** · R² ≈ **0,96**
- Charge ≈ **211 kW** · Anomalies = **140** · PSI max ≈ **6,97**
- Courbe `campus_load_kw` par année

Les fichiers `12`–`15` ont été capturés automatiquement ; selon l’onglet actif / mode Mobile, le canevas peut apparaître vide. **Pour la figure principale du chapitre BI, refaire une capture manuelle de Executive** (ci-dessous).

Stack web locale : **recapturée 2026-08-05** (Docker + API + Brain + HorizonX + Command Center UP).  
Guide de relance : [`docs/guide-screenshots-stack.md`](../guide-screenshots-stack.md) · script : `scripts/capture_report_screenshots.py`.

---

## Insertion dans Word

1. **Insertion → Images → Cet appareil** → PNG dans ce dossier.
2. Clic droit → **Insérer une légende**.
3. Largeur ≈ **14–16 cm**, centrée.
4. Figure « clean » : masquer les volets / plein écran, puis `Win+Shift+S`.

## Insertion dans LaTeX

```latex
\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.95\textwidth]{figures/12-powerbi-executive.png}
  \caption{Dashboard Power BI — vue Executive (KPIs campus UM6P Benguerir).}
  \label{fig:powerbi-executive}
\end{figure}
```

Copier les PNG vers `figures/` (ou adapter le chemin).

## Recapture manuelle recommandée (Executive)

1. Si Power BI demande d’enregistrer après une session auto : **Ne pas enregistrer** (éviter de figurer des pages renommées).
2. Rouvrir **uniquement** `campus_energy_CLEAN.pbix` (pas JURY / FIXED / COMPLETE / v2).
3. Icône **Desktop layout** (moniteur) en bas à gauche — pas Mobile.
4. Onglet **Executive** avec les KPI visibles.
5. `Win+Shift+S` → enregistrer comme `docs/report-screenshots/12-powerbi-executive.png`.
6. Optionnel : même geste pour MLOps / Drift / IoT → `13`–`15`.
