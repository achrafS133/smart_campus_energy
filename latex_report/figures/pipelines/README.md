# CAMPUS Ω — Diagrammes pipeline (Eraser → PNG)

> **Source autoritative : Eraser** — fichiers `.eraser` dans `docs/architecture/`.  
> Draw.io et le rendu HTML/CSS sont **dépréciés** (archive uniquement).

Images PNG haute résolution pour le mémoire LaTeX, exportées depuis le [workspace Eraser CAMPUS Ω](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy).

Chaque nœud porte une **icône technologique Eraser** (kafka, mqtt, mlflow, gcp-cloud-run, …) et un **badge de statut honnête** (Opérationnel / Optionnel / Scaffold / Roadmap / Non impl.).

## Fichiers

| PNG | Source `.eraser` | Diagramme Eraser |
|-----|------------------|------------------|
| `architecture-globale.png` | `docs/architecture/campus_omega_architecture_global.eraser` | [exécutive 6 blocs](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=u-_Jh0qRPxaglNVbaCMv) |
| `phase1-prototype-local.png` | `campus_omega_phase1_local_prototype.eraser` | [Phase 1](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=gE18b_-TfdnA0B5lVHFh) |
| `phase2-gcp-cloud.png` | `campus_omega_phase2_gcp_cloud.eraser` | [Phase 2 GCP](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=Ng9omk2xLLH9dTPGOW6_) |
| `etl-local-medallion.png` | `campus_omega_etl_local_medallion.eraser` | [ETL local](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=K5S2F5tcqTwjTFGrSvO0) |
| `etl-gcp-medallion.png` | `campus_omega_etl_gcp_medallion.eraser` | [ETL GCP](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=6_sWdCfh050BVwiSZAEM) |
| `sources-data-organisation.png` | `campus_omega_data_sources_org.eraser` | [Sources data/](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=igC9M7-_EsVOVYDWyyz7) |

Architecture détaillée (Brain, MLOps complet) : `campus_omega_architecture.eraser` — [lien Eraser](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=6jqnYo8U05x3Lin1VyXJ).

## Icônes utilisées

Eraser DSL utilise les icônes natives de la bibliothèque Eraser (alignées sur les logos du repo `latex_report/figures/logos/`) :

| Domaine | Icônes Eraser |
|---------|---------------|
| Streaming | `mqtt`, `kafka` |
| Stockage | `minio`, `gcp-cloud-storage`, `file` (Parquet), `databricks` (Delta) |
| MLOps | `mlflow`, `python`, `scikit-learn` (LightGBM), `docker`, `gitlab` |
| Serving | `fastapi`, `gcp-cloud-run`, `prometheus`, `grafana` |
| Frontends | `react`, `power-bi`, `brain` |
| Brain / RAG | `langgraph`, `ollama`, `notion`, `nvidia` |
| GCP | `google-cloud`, `gcp-pubsub`, `gcp-cloud-build`, `gcp-artifact-registry` |
| Campus | `building` (pôles GU / Science / Engineering) |

Référence logos PNG/PDF locaux : `latex_report/figures/logos/` (kafka.png, gitlab.png, mlflow.pdf, grafana.png, prometheus.png, fastapi.png, python.png, docker.png, gcp.png, spark.png, gcs.png, cloudrun.png, pubsub.png, mqtt.png, minio.pdf, react.png, ollama.png, sklearn.png, lightgbm.pdf, powerbi.png, huggingface.pdf, parquet.pdf, nvidia.png, langgraph-logo-png.png).

## Régénérer les PNG

### Méthode recommandée — Eraser app

1. Ouvrir [https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy).
2. Sélectionner le diagramme (liens ci-dessus).
3. **Export → PNG**, fond blanc, zoom ≥ 200 %.
4. Enregistrer ici sous le nom cible.

### Workflow Git + import DSL

1. Éditer le `.eraser` dans `docs/architecture/`.
2. Importer le DSL sur eraser.io (Import / coller).
3. Exporter PNG comme ci-dessus.

Guide complet : [`docs/architecture/ERASER_PIPELINE_FIGURES.md`](../../../docs/architecture/ERASER_PIPELINE_FIGURES.md).

## Insertion LaTeX (mémoire)

`graphicspath` inclut `figures/`, chemin relatif `pipelines/<nom>.png` :

```latex
\begin{figure}[htbp]
  \centering
  \includegraphics[width=\textwidth,keepaspectratio]{pipelines/architecture-globale.png}
  \caption{Architecture globale exécutive CAMPUS~$\Omega$ (6 blocs) — source Eraser,
  icônes technologiques et statuts honnêtes.}
  \label{fig:pipe-architecture-globale}
\end{figure}
```

Voir [`docs/architecture/ERASER_PIPELINE_FIGURES.md`](../../../docs/architecture/ERASER_PIPELINE_FIGURES.md) pour les 6 snippets complets.

## Figure — Pôles de consommation UM6P Benguerir

Diagramme séparé (HTML legacy) : `departements-um6p-benguerir.png`.  
Les 3 pôles GU / Science / Engineering sont intégrés dans le diagramme Eraser `campus_omega_data_sources_org.eraser`.

---

## Archive (ne plus utiliser)

- Draw.io : `docs/architecture/drawio/*.drawio` — déprécié
- HTML/CSS : `generate_pipelines_html.py` — remplacé par export Eraser
- Voir [`docs/architecture/DRAWIO_PIPELINE_FIGURES.md`](../../../docs/architecture/DRAWIO_PIPELINE_FIGURES.md) pour historique

---

## Arborescence consolidée (mémoire)

Toutes les figures « rapport » sont regroupées sous `latex_report/figures/pipelines/` :

| Dossier | Rôle | Fichiers (approx.) |
|---------|------|-------------------|
| `diagrams/` | Exports Eraser + archi globale / pipeline V2 | 10 |
| `screenshots/` | Captures démonstration (MLflow, Grafana, Kafka, Power BI, Brain, CC, …) | 46 |
| `campus/` | Organigrammes, pôles GU/Science/Engineering, campus Benguerir | 16 |
| `methodology/` | DMAIC, Scrum, Gantt, Medallion, gouvernance, ETL/ELT | 36 |
| `eda/` | Profils EDA, comparaison modèles, notebook UM6P | 16 |
| `logos/` | Logos outils (TikZ stack + présentation) | 43 |
| `cover/` | Page de garde UMI / SDIA | 5 |
| `icons/` | SVG Simple Icons (HTML legacy / référence) | 24 |
| `archive/` | HTML/CSS dépréciés + `generate_pipelines_html.py` | 9 |

**Sources conservées (copies, pas déplacements)** : `docs/report-screenshots/`, `latex_report/figures/{schemas,screenshots,eda,logos}/`, fichiers `.eraser` dans `docs/architecture/`.

### `\graphicspath` (extrait `latex_report/main.tex`)

Les chemins `figures/pipelines/*/` sont listés **en premier** ; les chapitres existants (`01-mlflow-experiments.png`, `01_dmaic_pdca.png`, etc.) restent valides sans renommer.

### Exemples `\includegraphics`

```latex
% Diagramme Eraser — architecture exécutive
\includegraphics[width=\textwidth]{architecture-globale.png}

% Capture MLflow (dossier screenshots via graphicspath)
\includegraphics[width=0.92\textwidth]{01-mlflow-experiments.png}

% Figure campus / organigramme
\includegraphics[width=0.95\textwidth]{{Cadre organisationnel du groupe d'UM6P.png}}
```

Chemin explicite (hors `\graphicspath`) :

```latex
\includegraphics[width=\textwidth]{pipelines/diagrams/phase2-gcp-cloud.png}
```

### Inventaire rapide — diagrammes Eraser (`diagrams/`)

| Fichier | Description | Source |
|---------|-------------|--------|
| `architecture-globale.png` | Architecture globale 6 blocs | `docs/architecture/campus_omega_architecture_global.eraser` |
| `phase1-prototype-local.png` | Phase 1 prototype local | `campus_omega_phase1_local_prototype.eraser` |
| `phase2-gcp-cloud.png` | Phase 2 GCP Cloud Run | `campus_omega_phase2_gcp_cloud.eraser` |
| `etl-local-medallion.png` | ETL local Medallion | `campus_omega_etl_local_medallion.eraser` |
| `etl-gcp-medallion.png` | ETL GCP Medallion | `campus_omega_etl_gcp_medallion.eraser` |
| `sources-data-organisation.png` | Sources `data/` + pôles campus | `campus_omega_data_sources_org.eraser` |
| `pipeline_v2_as_built.png` | Pipeline V2 as-built | repo / export manuel |
| `Smart Campus Energy - Global Pipeline (CAMPUS Ω).png` | Vue globale Power BI / pipeline | export présentation |
| `_archi_pages.png` | Planche architecture (racine repo) | copie |

### Captures démo (`screenshots/` — sélection)

| Fichier | Description | Source |
|---------|-------------|--------|
| `01-mlflow-experiments.png` | MLflow experiments | `docs/report-screenshots/` |
| `06-ml-api-swagger.png` | FastAPI Swagger | idem |
| `23_powerbi_executive.png` | Power BI Executive | `figures/screenshots/` |
| `30_brain_chat_sse.png` | Brain chat SSE | alias `brain_chat_v2_2026-08-02.png` |
| `09-command-center.png` | Command Center | `docs/report-screenshots/` |

*(Voir le dossier pour la liste complète des 46 captures.)*

