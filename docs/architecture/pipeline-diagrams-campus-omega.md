# Diagrammes pipeline CAMPUS Ω — équivalents académiques (Phase 1 / Phase 2)

Diagrammes miroir du mémoire ami (SharePoint/Azure/Stellantis) adaptés au jumeau
énergétique UM6P. Sources TikZ : `latex_report/figures/tikz/14-*.tex` … `18-*.tex`.

**Eraser (source autoritative) :** fichiers `.eraser` dans `docs/architecture/` — voir
[`ERASER_PIPELINE_FIGURES.md`](./ERASER_PIPELINE_FIGURES.md) · workspace [eraser.io](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy). Draw.io = archive.

> **Honnêteté stack :** Parquet Gold aujourd'hui ; Delta Lake = roadmap Spark.
> Pas d'Azure/SharePoint — local Docker + GCP `europe-west1`.

---

## FIGURE — Architecture prototype local Phase 1

```mermaid
flowchart LR
  subgraph Sources["Data Sources"]
    A[ASHRAE GEPIII]
    M[Open-Meteo Benguerir]
    I[MQTT/EMQX replay]
  end

  subgraph ETL["ETL — Phase 1 local"]
    direction TB
    subgraph ET["ET — Transformation"]
      K[Kafka]
      S[Spark / workflow.py]
      P[Python]
    end
    subgraph L["L — Storage"]
      MI[MinIO S3]
      G[Gold Parquet]
      ML[MLflow artifacts]
    end
    ET --> L
  end

  subgraph Viz["Data Visualisation"]
    PBI[Power BI]
    GR[Grafana]
    API[FastAPI :8000]
  end

  Sources --> ETL --> Viz
```

---

## FIGURE — Architecture cloud native Phase 2 (GCP)

```mermaid
flowchart LR
  subgraph Ingest["Data Ingestion"]
    PS[Pub/Sub]
    UP[upload_to_gcs.py]
    RAW[(GCS raw Bronze)]
  end

  subgraph ETL["ETL Pipeline — GCP europe-west1"]
    E[E — GCS Bronze]
    T[T — batch_medallion_gcs.py · Spark]
    LD[L — GCS delta Gold Parquet]
    E --> T --> LD
  end

  subgraph Viz["Data Visualisation"]
    PBI[Power BI]
    CR[Cloud Run API]
  end

  Ingest --> ETL --> Viz
```

---

## FIGURE — Pipeline ETL local Medallion

```mermaid
flowchart LR
  subgraph DS["DATA SOURCES"]
    ASH[ASHRAE]
    OM[Open-Meteo]
    MQ[MQTT replay]
  end

  subgraph Pipe["Local pipeline ETL"]
    B[Bronze landing]
    SV[Silver nettoyage]
    G[Gold features ML]
    B -->|Parquet| SV -->|Parquet| G
  end

  subgraph DM["Modeling & Viz"]
    MOD[Data Modeling]
    VIS[Power BI · Grafana]
  end

  subgraph Pub["Result Publishing"]
    MLF[MLflow]
    EXP[CSV exports PBI]
    PQ[Parquet Gold]
  end

  DS --> Pipe --> DM
  Pipe --> Pub
  Pub -.-> DM
```

---

## FIGURE — Pipeline ETL cloud Phase 2

```mermaid
flowchart LR
  ING[DATA Ingestion GCS] -->|IAM/SA| CLOUD

  subgraph CLOUD["High Level ETL Cloud — GCP"]
    B[(GCS Bronze)]
    S[(GCS Silver)]
    G[(GCS Gold)]
    B --> S --> G
  end

  CLOUD --> MOD[Data Modeling]
  MOD --> PBI[Power BI]

  CLOUD --> PUB[Result Publishing GCS · MLflow · GitLab CI]
  PUB -.-> MOD
```

---

## FIGURE — Organisation des sources (data/)

```mermaid
flowchart TB
  ROOT["data/ — Racine monorepo"]

  ROOT --> ASH["ashrae-energy-prediction/"]
  ROOT --> TWIN["Jumeau UM6P sources"]
  ROOT --> PBI["powerbi_exports/"]

  ASH --> META["building_metadata.csv"]
  ASH --> TRAIN["train.csv réf."]

  TWIN --> TL["um6p_hourly_timeline.csv"]
  TWIN --> W["weather_benguerir.csv"]

  TL --> JSON["um6p_digital_twin.json"]
  TL --> LOGIC["DATA_LOGIC.md"]

  PBI --> EXP["exports API live"]
  EXP --> DRIFT["drift_features.csv"]
  JSON --> SAMPLE["um6p_gold_sample.csv"]

  SAMPLE --> GOLD["Gold Parquet cible um6p-features-v1"]
  DRIFT --> GOLD
  LOGIC --> GOLD
```

---

## Compilation / export PNG

### LaTeX (recommandé — même style que le mémoire)

```powershell
cd C:\Users\MSI\Desktop\PFE_IDEA\latex_report
pdflatex -interaction=nonstopmode main.tex
# ou: latexmk -pdf main.tex
```

Les figures sont numérotées automatiquement dans le chapitre 3 via `\inputtikzfig`.

### Mermaid → PNG (optionnel)

```powershell
npx -y @mermaid-js/mermaid-cli -i docs/architecture/pipeline-diagrams-campus-omega.md -o docs/architecture/pipeline-diagrams.png
# ou exporter chaque bloc depuis https://mermaid.live
```

---

## Correspondance ami → CAMPUS Ω

| Figure ami | Fichier CAMPUS Ω | Label LaTeX |
|------------|------------------|-------------|
| 2.9 Prototype local | `14-prototype-local-phase1.tex` | `fig:proto-local-phase1` |
| 2.10 Cloud native Azure | `15-cloud-native-phase2.tex` | `fig:cloud-native-phase2` |
| 3.1 ETL local Medallion | `16-pipeline-etl-local-medallion.tex` | `fig:pipeline-etl-local` |
| 3.2 ETL cloud Phase 2 | `17-pipeline-etl-cloud-phase2.tex` | `fig:pipeline-etl-cloud` |
| 3.3 Org. sources SharePoint | `18-organisation-sources-data.tex` | `fig:org-sources` |

**Eraser DSL (même contenu, éditable sur eraser.io) :** `campus_omega_phase1_local_prototype.eraser` … `campus_omega_data_sources_org.eraser` — détail dans [`ERASER_PIPELINE_FIGURES.md`](./ERASER_PIPELINE_FIGURES.md).
