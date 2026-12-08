# Architecture — Smart Campus Energy

**Projet :** PFE Achraf ER-RAHOUTI · UMI / UM6P · 2025–2026

Schéma visuel (V1) : [`../../assets/figures/chart_architecture_layers.png`](../../assets/figures/chart_architecture_layers.png)  

**Pipeline globale V2 (jury) :** [`PIPELINE_V2.md`](./PIPELINE_V2.md) · PNG [`chart_pipeline_v2.png`](../../assets/figures/chart_pipeline_v2.png) · [Eraser](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy)

**6 figures pipeline (niveau mémoire Phase 1 / Phase 2) :** [`ERASER_PIPELINE_FIGURES.md`](./ERASER_PIPELINE_FIGURES.md) — [workspace Eraser live](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy) (6 canvas, badges statut) · **Draw.io** [`DRAWIO_PIPELINE_FIGURES.md`](./DRAWIO_PIPELINE_FIGURES.md) (`drawio/*.drawio`) · TikZ `latex_report/figures/tikz/14–18` · Mermaid [`pipeline-diagrams-campus-omega.md`](./pipeline-diagrams-campus-omega.md)

---

## 1. Vision

Monorepo à **deux stacks complémentaires** autour d'une source commune ASHRAE et d'un **jumeau numérique UM6P** :

| Stack | Dossier | Rôle |
|-------|---------|------|
| **Cloud / Batch / MLOps** | `apps/ml-api/` | Medallion, LightGBM, MLflow, GCP Cloud Run |
| **IoT / Temps réel / Edge** | `apps/iot-edge/` | MQTT, Kafka, Spark streaming, ONNX |

Couche transversale : `data/`, `assets/`, `scripts/`, `deliverables/`, `docs/`.

---

## 2. Schéma logique (C4 — niveau conteneur)

```mermaid
flowchart TB
    subgraph Sources["Sources"]
        ASHRAE["ASHRAE leak.feather"]
        METEO["Open-Meteo Benguerir"]
        MQTT["Simulateur MQTT campus"]
    end

    subgraph Cloud["Smart-Eng — Cloud/Batch"]
        ING1["Ingestion CSV / GCS / PubSub"]
        MED1["Medallion Bronze→Silver→Gold"]
        FE["Feature Engineering 24 vars"]
        ML1["10 modèles · XGBoost prod"]
        API1["FastAPI · Cloud Run"]
        OBS1["Grafana · Prometheus · Power BI"]
    end

    subgraph IoT["smart-campus-iot — Edge/Stream"]
        EMQX["EMQX MQTT"]
        KAFKA["Kafka"]
        SPARK["PySpark Streaming"]
        DELTA["Delta Lake"]
        ML2["ONNX LSTM · IF anomalies"]
        DASH["HorizonX · MQTT live"]
    end

    subgraph Deliverables["Livrables"]
        PPT["Presentation PFE"]
        RPT["Rapport PDF"]
        FIGS["17 graphiques ML"]
    end

    ASHRAE --> ING1 & EMQX
    METEO --> ING1 & EMQX
    MQTT --> EMQX
    ING1 --> MED1 --> FE --> ML1 --> API1 --> OBS1
    EMQX --> KAFKA --> SPARK --> DELTA --> ML2 --> DASH
    ML1 & ML2 & DASH --> Deliverables
```

---

## 3. Schéma physique (dossiers)

```mermaid
flowchart LR
    ROOT["PFE_IDEA/"]

    ROOT --> DATA["data/"]
    ROOT --> ASSETS["assets/"]
    ROOT --> SCRIPTS["scripts/"]
    ROOT --> DOCS["docs/"]
    ROOT --> DELIV["deliverables/"]
    ROOT --> NB["notebooks/"]
    ROOT --> SE["Smart-Eng/"]
    ROOT --> IOT["apps/iot-edge/"]

    SE --> SE_P["project/"]
    SE --> SE_C["cloud/"]
    SE --> SE_E["eda_artifacts/"]

    IOT --> IOT_S["src/"]
    IOT --> IOT_I["infra/docker/"]
    IOT --> IOT_C["config/"]

    DATA --> D1["leak.feather · um6p_digital_twin.json"]
    DELIV --> D2["presentation/ · reports/ · docs/"]
    DOCS --> D3["architecture/ · operations/"]
```

---

## 4. Flux de données

### 4.1 Jumeau numérique UM6P
```
ASHRAE (2016-2018) + météo Benguerir
    → export_um6p_dataset.py
    → data/um6p_digital_twin.json + um6p_hourly_timeline.csv
    → edge_gateway_sim (replay MQTT)
    → HorizonX dashboard
```

### 4.2 Pipeline Cloud (Smart-Eng)
```
apps/ml-api/data/*.csv
    → prepare_ml_data.py (batch) OU Spark Medallion
    → features_train.parquet
    → train_xgboost.py / train_and_compare_models.py
    → MLflow Production → Cloud Run /predict
```

### 4.3 Pipeline IoT (ONNX)
```
data/leak.feather
    → dataset_builder.py
    → training_dataset.parquet
    → trainer.py (anomaly · LSTM charge · occupation)
    → models/*.onnx → couche Gold / actuateurs
```

---

## 5. Règles d'organisation

| Règle | Détail |
|-------|--------|
| **Une seule source notebooks** | `notebooks/` — pas de `.ipynb` à la racine |
| **Livrables canoniques** | `deliverables/` — pas de copies dans platform/presentation |
| **Données partagées** | `data/` — résolution via `pfe_paths.py` / `repo_paths.py` |
| **Orchestration globale** | `scripts/` — charts, PPT, soutenance_ready.ps1 |
| **Secrets** | `.env` (gitignored) — template `.env.example` |

---

## 6. Points d'entrée

| Action | Commande |
|--------|----------|
| Tout regénérer | `powershell -File scripts/soutenance_ready.ps1` |
| Stack Smart-Eng local | `apps/ml-api/docker-compose up -d` |
| Stack IoT local | `apps/iot-edge/Makefile run-local` |
| Schéma architecture PNG | `python scripts/generate_architecture_diagram.py` |

---

## 7. Documents liés

- [STRUCTURE.md](./STRUCTURE.md) — arborescence détaillée
- [HORIZONX_SSE.md](./HORIZONX_SSE.md) — couche temps réel HorizonX (bridge MQTT→SSE, data flow, résilience)
- [MLOPS_DRIFT_RETRAIN.md](./MLOPS_DRIFT_RETRAIN.md) — moteur MLOps (drift PSI, registry MLflow, boucle de réentraînement)
- [../operations/TODO.md](../operations/TODO.md) — tâches restantes
- [../../deliverables/docs/DESCRIPTION_PROJET.md](../../deliverables/docs/DESCRIPTION_PROJET.md) — description technique
