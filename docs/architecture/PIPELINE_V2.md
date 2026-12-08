# Global Pipeline V2 — Smart Campus Energy (CAMPUS Ω)

**Projet :** PFE Achraf ER-RAHOUTI · UMI / UM6P Benguerir · 2025–2026  

| Artefact | Lien |
|----------|------|
| Schéma PNG (matplotlib) | [`../../assets/figures/chart_pipeline_v2.png`](../../assets/figures/chart_pipeline_v2.png) |
| Export Eraser PNG | [`../../assets/figures/chart_pipeline_v2_eraser.png`](../../assets/figures/chart_pipeline_v2_eraser.png) |
| Export Eraser HD (soutenance / couverture rapport) | [`../../assets/figures/chart_pipeline_v2_eraser_hd.png`](../../assets/figures/chart_pipeline_v2_eraser_hd.png) |
| Export Eraser 4K (imageQuality 3) | [`../../assets/figures/chart_pipeline_v2_eraser_4k.png`](../../assets/figures/chart_pipeline_v2_eraser_4k.png) |
| Eraser (éditable) | [Smart Campus Energy — Global Pipeline](https://app.eraser.io/workspace/KWd9PEletebTEMMqUfzy?diagram=6jqnYo8U05x3Lin1VyXJ) |
| Export SVG | Non disponible via MCP — dans Eraser : **Export → SVG** (canvas, thème light) puis enregistrer sous `assets/figures/chart_pipeline_v2_eraser.svg`. |
| Canvas (Cursor) | `campus-omega-pipeline-v2.canvas.tsx` |
| Régénérer PNG | `python scripts/generate_pipeline_v2_diagram.py` |

---

## Vision

Monorepo à **deux stacks complémentaires** + couche **intelligence** + **Command Center** :

| Stack | Dossier | Rôle |
|-------|---------|------|
| **Smart-Eng** | `Smart-Eng/` | Batch / LightGBM / MLflow / FastAPI / Cloud Run / drift |
| **smart-campus-iot** | `apps/iot-edge/` | MQTT / Kafka / Feast / ENTSO-E / HorizonX SSE |
| **PFE Brain** | `apps/brain/` | LangGraph Graph-RAG + FlashRank + **NVIDIA NIM / API** ou **Ollama local** |
| **Frontend** | `apps/command-center/` | Command Center 3D · SSE · health strip |

---

## Pipeline globale (7 couches)

```mermaid
flowchart LR
  subgraph S["1 · Sources"]
    A[ASHRAE + météo]
    E[ENTSO-E ES]
    M[MQTT twin 22 rooms]
  end

  subgraph I["2 · Ingestion / Feast"]
    EMQX[EMQX]
    K[Kafka]
    MED[Medallion lite]
    F[Feast → Redis]
  end

  subgraph T["3 · ML Registry"]
    L[LightGBM WAPE 2,07%]
    IF[Isolation Forest]
    MLF[MLflow Production]
  end

  subgraph V["4 · Serving"]
    API[FastAPI / Cloud Run]
    D[/drift PSI + retrain/]
    G[Grafana · Prometheus]
  end

  subgraph H["5 · HorizonX"]
    HX[SSE :8888]
  end

  subgraph B["6 · Brain + LLM"]
    RAG[FlashRank RAG :8091]
    NIM[NVIDIA NIM · integrate.api.nvidia.com]
    LLM[minimax-m3 · Nemotron 3 Ultra]
    OLL[Ollama local · :11434 · llama3.2]
  end

  subgraph G["7 · GCP Cloud"]
    GCS[GCS raw + delta buckets]
    PS[Pub/Sub raw_consumption · raw_weather]
    CR[Cloud Run smart-eng-api]
  end

  subgraph U["8 · UX"]
    CC[Command Center 3D]
  end

  A --> L & IF & M
  M --> EMQX --> K --> MED --> F
  E --> K
  L & IF --> MLF --> API
  F --> API
  API --> D --> G
  EMQX --> HX --> CC
  API --> CC
  CR -->|prod API| CC
  RAG --> NIM --> LLM
  RAG --> OLL
  RAG --> CC
  PS --> GCS
  L & IF --> CR
```

---

## Contrats & gates

| Contrat | Valeur |
|---------|--------|
| Features | `Um6pFeatures` uniquement (`MODEL_KIND=um6p`) |
| Qualité | WAPE campus **&lt; 3 %** (prod ≈ **2,07 %**) |
| Modèles MLflow | `um6p-lightgbm-campus` · `um6p-anomaly-if` |
| Drift | PSI sur `temperature_c`, humidity, `load_lag_1h`, `rolling_mean_24h` |
| SSE | snapshot + updates MQTT + keepalive 15 s |
| Cloud | `https://smart-eng-api-dsutlwsmiq-ew.a.run.app` · `europe-west1` · project `pfe-smart-eng-achraf` |
| LLM (cloud) | `LLM_PROVIDER=nvidia` · `integrate.api.nvidia.com/v1` · presets: Nemotron 3 Ultra, MiniMax-M3 |
| LLM (local) | `LLM_PROVIDER=ollama` · `http://localhost:11434/v1` · `OLLAMA_MODEL=llama3.2` · preset `ollama-llama32` |
| GCP storage | `gs://smart-eng-raw-pfe-smart-eng-achraf/` · `gs://smart-eng-delta-pfe-smart-eng-achraf/` |
| GCP streaming | Pub/Sub topics `raw_consumption`, `raw_weather` |

---

## Démo Full Cinema

```powershell
cd apps\ml-api
powershell -File .\start_demo.ps1 -Replay -LocalApi
```

| Service | URL |
|---------|-----|
| Command Center | http://localhost:5173/command-center |
| HorizonX | http://localhost:8888/dashboard.html |
| API | http://localhost:8000/docs |
| Brain | http://localhost:8091/ |
| Grafana | http://localhost:3000 |

Omega grid (ENTSO-E + Feast) :

```powershell
cd apps\iot-edge
powershell -File .\scripts\run_omega_pipeline.ps1 -EntsoeOnce
```

---

## V2 vs V1

| Zone | V1 | V2 |
|------|----|----|
| Grid | — | ENTSO-E + Redis |
| Features online | batch only | Feast |
| Modèle servi | XGBoost notebook | **LightGBM** prod |
| UI live | HorizonX HTTP | **SSE → Command Center 3D** |
| Advisor | — | **Brain + FlashRank** |
| MLOps | registry | **drift + audit + retrain** |
| Démo | scripts épars | **Full Cinema** |

---

## Docs liées

- [Partie 1 — Data Science](../PARTIE_1_DATASCIENCE.md) — dataset, notebook, modèles, figures  
- [Partie 2 — MLOps & Engineering](../PARTIE_2_MLOPS_ENGINEERING.md) — pipeline, Docker, GCP, dashboards, Brain  
- [README.md](./README.md) — C4 historique  
- [HORIZONX_SSE.md](./HORIZONX_SSE.md)  
- [MLOPS_DRIFT_RETRAIN.md](./MLOPS_DRIFT_RETRAIN.md)  
