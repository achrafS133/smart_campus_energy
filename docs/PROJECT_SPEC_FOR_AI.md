# PROJECT_SPEC_FOR_AI — CAMPUS Ω (full agent specification)

Companion to root [`AGENTS.md`](../AGENTS.md). Dense, file-grounded reference for Roo Code / Cursor / other coding agents working on the UM6P PFE monorepo.

| | |
|--|--|
| **Title** | Plateforme d'Analyse Énergétique Dynamique (CAMPUS Ω) |
| **Author** | Achraf ER-RAHOUTI |
| **Institution** | UMI × UM6P Benguerir (2025–2026) |
| **Workspace** | `C:/Users/MSI/Desktop/PFE_IDEA` |
| **Remote** | GitLab · branch `master` |
| **Primary doc for agents** | `AGENTS.md` (root) |

---

## 1. Mission and honesty constraints

Build and operate a **digital twin** energy analytics stack for UM6P Benguerir:

- Hourly **campus load forecast** (champion LightGBM)
- **Anomaly detection** (Isolation Forest)
- **Drift monitoring** (PSI)
- Streaming / IoT path, MLOps registry, serving API, observability, BI, and a jury-facing RAG assistant

**Honesty (jury):** UM6P series are a **synthetic twin** (ASHRAE-cycled building profiles + **real** Benguerir weather), not live campus meters. State this when documenting or answering jury Q&A. See root `README.md`.

---

## 2. Project structure

### 2.1 Top-level layout

Grounded in `docs/architecture/STRUCTURE.md` and root `CONTRIBUTING.md`:

```
PFE_IDEA/
├── AGENTS.md                 # ← primary AI onboarding (this repo)
├── CONTRIBUTING.md
├── README.md
├── .gitlab-ci.yml
├── apps/
│   ├── ml-api/               # MLOps command root (Make + workflow.py)
│   ├── brain/                # Graph-RAG multi-agent API :8091
│   ├── command-center/       # React/Vite portal :5173
│   └── iot-edge/             # MQTT/EMQX, ONNX, HorizonX
├── infra/gcp/                # Cloud Run / Terraform
├── docs/                     # Architecture, Power BI, jury guides
├── data/                     # Twin data + powerbi_exports/
├── deliverables/             # PPT / PDF jury packs
├── latex_report/             # Formal mémoire
├── scripts/                  # start_demo.ps1, export_powerbi_data.py
├── platform/                 # memoire / presentation / eda (legacy parent)
├── backend/                  # Cross-cutting services
├── notebooks/                # EDA only
├── assets/                   # Figures / logos
└── _archive/                 # Out of active path
```

Historical renames (do not resurrect old paths in new code):

| Old | New |
|-----|-----|
| `Smart-Eng/project` | `apps/ml-api` |
| `vibe_agent/smart-campus-iot` | `apps/iot-edge` |
| `pfe_brain` | `apps/brain` |
| `pfe-frontend` | `apps/command-center` |
| `Smart-Eng/cloud` | `infra/gcp` |

### 2.2 `apps/ml-api` internals (command root)

| Area | Location |
|------|----------|
| Serving | `pipeline_2_ai/serving/main.py` (+ `drift.py`, `online_features.py`, `telemetry_loop.py`) |
| Training | `pipeline_2_ai/training/train_um6p_forecast.py`, `train_um6p_anomaly.py` |
| Features | `pipeline_2_ai/features/um6p_preprocessing.py`, `feature_contract.py` |
| Artifacts | `pipeline_2_ai/artifacts/um6p/` (gitignored binaries; compose mounts) |
| Register | `pipeline_2_ai/scripts/register_um6p_*.py` |
| Analytics | `pipeline_3_analytics/` (Grafana provisioning, Prometheus alerts) |
| Orchestration | `workflow.py`, `Makefile`, `docker-compose.yml` |
| Quality | `pyproject.toml` (ruff/black/pytest), `requirements.txt`, `requirements-dev.txt` |
| Contrib | `CONTRIBUTING.md` |

### 2.3 Key dependency stacks

**ML API** (`apps/ml-api/requirements.txt`):

- Serving: `fastapi==0.110.1`, `uvicorn`, `pydantic`, `prometheus-client`, `httpx`
- ML: `lightgbm==4.3.0`, `xgboost==2.0.3`, `scikit-learn==1.4.2`, `mlflow==2.11.0`, `torch==2.2.2`
- Data/stream: `kafka-python`, `pyspark==3.5.1`, `delta-spark`, `pandas`, `numpy`, `pyarrow`
- Utils: `loguru`, `python-dotenv`, `holidays`

**Brain** (`apps/brain/pyproject.toml`): FastAPI, LangGraph, langchain-*, sentence-transformers, FlashRank, reportlab/fpdf2, OpenAI SDK.

**Command Center** (`apps/command-center/package.json`): React 19, Vite 6, Tailwind 3, Recharts, Cytoscape, three.js, react-router-dom 7.

**IoT edge**: EMQX + Docker compose under `apps/iot-edge/infra/docker/`; ONNX edge inference (see app tree / Makefile).

**Python tooling**: 3.11 · black/ruff line-length **100** · pytest path `pipeline_2_ai/serving/tests`.

---

## 3. Main logic and functionalities

### 3.1 End-to-end pipeline

```
Sensors / simulators → MQTT (EMQX) → Kafka topics (e.g. raw_consumption, campus.sensors.raw)
  → Medallion / Pipeline V2 Gold parquet + feature contract
  → train_um6p_forecast (8 families) + train_um6p_anomaly (IF)
  → MLflow tracking + Model Registry (Production)
  → FastAPI smart-eng-api (MODEL_KIND=um6p)
  → Prometheus scrape /metrics → Grafana
  → Power BI (CSV exports) · Brain RAG · Command Center UI
```

Pipeline V1 vs V2 (from root README):

| | V1 | V2 (as-built) |
|--|----|---------------|
| Data | CSV → train | Contract → Gold parquet → train |
| Online | `POST /predict` body features | `POST /predict/online` + cache |
| Gates | Smoke WAPE | Contract + WAPE + PSI + CI `pipeline-v2-check` |

Detail: `docs/architecture/PIPELINE_V2.md`, `docs/architecture-gcp.md`.

### 3.2 Models (production facts)

| Registry name | Artifact (compose) | Metric / result |
|---------------|--------------------|-----------------|
| `um6p-lightgbm-campus` | `um6p_lightgbm_campus.pkl` | **WAPE 2.066%**, RMSE 6.529, MAE 4.848, R² 0.9603 |
| `um6p-anomaly-if` | `um6p_if_campus.pkl` | **~140** anomalies (~1% contamination) |
| Drift baseline | `um6p_drift_baseline.json` | PSI per feature + global |

Sources: `docs/powerbi-data/model_metrics_summary.json`, `data/powerbi_exports/um6p_model_comparison.csv`, `docs/_build_rapport_pro.py`.

XGBoost campus remains available via `UM6P_MODEL_PATH` override; **default compose serves LightGBM**.

### 3.3 Data window / outage filter

In `pipeline_2_ai/features/um6p_preprocessing.py`:

- `DEFAULT_OPERATIONAL_START = "2024-05-15"`
- Calendar cut + residual zero-run outage detection (`filter_sensor_outages`, `flag_zero_and_outages`)
- ~3,383 hours dropped (~19.3% raw) for Jan–May sensor outage era (documented in rapport builders)
- Lags must be built **after** outage filter (no peek into outage zeros)

### 3.4 Hybrid local ↔ GCP

Same FastAPI image and UM6P schema; infra differs:

| Concern | Local | GCP |
|---------|-------|-----|
| Serve | Docker Compose `:8000` | Cloud Run (`deploy-cloud-run` manual) |
| Objects | MinIO / local paths | GCS buckets |
| Bus | Kafka | Pub/Sub (target architecture) |
| Tracking | MLflow `:5000` | MLflow URI / artifacts in cloud |

CI already references a Cloud Run drift URL and `GCP_PROJECT_ID` / `GCP_REGION` / `GCP_SA_KEY`. Full narrative: `docs/architecture-gcp.md`.

### 3.5 Feature schemas — critical

Defined in `pipeline_2_ai/serving/main.py`.

**`Um6pFeatures`** (forecast, UM6P): cyclic calendar (`hour/dow/month/doy` sin/cos), `is_weekend`, `is_break`, `load_lag_{1,24,168}h`, rolling mean/std 24h & 168h, `temperature_c`, `relative_humidity_pct`, `temp_x_hour`, `HDD`, `CDD`, `temp_x_humidity`, `wind_speed`.

**`AshraeFeatures`** (legacy): different lag naming (`lag_1h`…), ASHRAE weather (`air_temperature`, `dew_temperature`, `cloud_coverage`, `sea_level_pressure`), **`square_feet`**, no `doy_*` / `is_break` / `load_lag_*`.

**`AnomalyFeatures`**: observed `campus_load_kw`, lags/rolling, `load_residual_24h`, `load_zscore_24h`, partial calendar, `temperature_c`, pole shares.

`Config.extra = "forbid"` on all three — wrong keys → 422.

**Rule:** never send ASHRAE bodies to UM6P models or vice versa. Compose default: `MODEL_KIND=um6p`. Note: code default if env unset is `ashrae` in `main.py`; **docker-compose always sets um6p** — prefer explicit env in local runs.

---

## 4. Coding styles and architectural patterns

### 4.1 Git / CI

- Conventional commits + `feat/` `fix/` `chore/` `docs/` branches from `master`
- Small focused MRs; CI must be green
- `.gitlab-ci.yml` stages: **validate → test → monitor → train → build → deploy**
  - `lint` (allow_failure currently on broad job; V2 scope can be stricter)
  - `unit-tests` on serving tests
  - scheduled drift-check / drift-retrain (`SCHEDULE_TASK`)
  - manual `train-um6p`, `build-image`, `deploy-cloud-run`
- `PROJECT_DIR=apps/ml-api`

### 4.2 Local Make workflow (`apps/ml-api/Makefile`)

| Target | Meaning |
|--------|---------|
| `dev-check` | lint + test (pre-MR) |
| `format` | ruff --fix + black |
| `train-um6p` | `workflow.py --step um6p` |
| `test-um6p` | gates / smoke |
| `register-um6p` | registry script |
| `gold-um6p` / `pipeline-v2` / `pipeline-v2-check` | V2 loop |
| `stack-up` / `up` | compose |
| `restart` | recreate **api** only (`--no-build --force-recreate`) |
| `serve` | uvicorn reload on `:8000` |

### 4.3 Volume mounts → restart not rebuild

`docker-compose.yml` mounts:

- `./pipeline_2_ai/serving/main.py` → `/app/main.py:ro`
- `drift.py`, `telemetry_loop.py`, `online_features.py`
- `./pipeline_2_ai/artifacts/um6p` → `/app/um6p_artifacts:ro`

After Python edits on those mounts: **`make restart`**.

### 4.4 Definition of Done

From `apps/ml-api/CONTRIBUTING.md`: `make lint` + `make test` · CI validate/test green · feature/schema changes update `serving/tests/` · docs updated · no secrets/binaries.

---

## 5. API and module reference

### 5.1 FastAPI (`apps/ml-api/pipeline_2_ai/serving/main.py`) — `:8000`

| Method | Endpoint | Tag / role |
|--------|----------|------------|
| GET | `/` | Redirect → `/docs` |
| GET | `/health` | Monitoring; `?validate=true` |
| GET | `/model-info` | Model metadata |
| POST | `/reload-model` | Reload artifact |
| POST | `/predict` | Unit forecast |
| POST | `/predict/batch` | Batch ≤ 1000 |
| GET/POST | `/features/online` | Online feature store (V2) |
| POST | `/predict/online` | Predict from online features |
| GET | `/pipeline/v2/status` | V2 status |
| POST | `/anomaly` | IF detector |
| GET | `/telemetry/status` | Background telemetry |
| GET | `/drift` | PSI drift status |
| POST | `/retrain` | Retrain hook |
| GET/POST | `/mlops/status` | MLOps status |
| GET | `/mlops/events` | Events |
| POST | `/audit/generate`, `/api/audit/generate` | Audit PDF/data |
| GET | `/metrics` | Prometheus exposition |

Prometheus names include `predictions_total`, `anomaly_*`, `feature_drift_psi`, `app_*` OMEGA aliases, online feature counters.

Telemetry (compose): `TELEMETRY_LOOP_ENABLED=1`, `TELEMETRY_DATA_MODE=replay`, MQTT + Kafka to EMQX/Kafka.

### 5.2 Brain (`apps/brain/src/pfe_brain/api/main.py`) — `:8091`

| Method | Endpoint | Role |
|--------|----------|------|
| GET | `/health` | Provider/model health |
| GET | `/models`, POST `/models/select` | LLM preset switch (persists `.model_selection.json`) |
| GET | `/jury/prompts` | Jury helpers |
| POST/GET | `/report/*` | Conclusion, daily, energy, charts, PDF, poster |
| GET | `/graph`, `/graph/{diagram_id}` | Mermaid / KG views |
| POST | `/query`, `/query/stream` | RAG Q&A (+ SSE) |
| POST | `/ingest/document`, `/knowledge/reload` | Knowledge ops |
| GET | `/` | Dashboard |

Agents: Orchestrator → Memory Manager → Graph Navigator → Planner → Critic (LangGraph). Optional Qdrant store modules may exist under `knowledge/` — treat as evolving; do not assume production Feast/Qdrant unless wired in env.

### 5.3 Training / register / workflow steps

`workflow.py --step` includes: `ingest`, `stream-produce`, `medallion`, `features`, `train`, `serve`, **`um6p`**, **`um6p-test`**, **`register-um6p`**, `drift-baseline`, `drift-retrain`, `dev-check`, `stack-up`, `gold-um6p`, `pipeline-v2`, `pipeline-v2-check`, `all`.

Register:

- `pipeline_2_ai/scripts/register_um6p_model.py` (forecast / LightGBM path used by Make)
- `register_um6p_anomaly.py`
- `register_um6p_baseline.py`

---

## 6. Observability and BI surfaces

| Surface | Port / path | Notes |
|---------|-------------|-------|
| Swagger | `:8000/docs` | Primary API demo |
| MLflow UI | `:5000` | Experiments / registry |
| Kafka UI | `:8080` | Topics |
| Prometheus | `:9090` | Targets scrape API |
| Grafana | `:3000` | admin / smarteng123; dashboards provisioned |
| EMQX | `:18083` | MQTT broker UI (iot-edge) |
| HorizonX | `:8888` | Live SSE dashboard |
| Command Center | `:5173` | Ops portal |
| Brain | `:8091` | Graph-RAG |
| Power BI Desktop | `campus_energy_CLEAN.pbix` | Decision BI |

Screenshot checklist: `docs/guide-execution-jury.md`, `docs/report-screenshots/`.

Power BI data: `python scripts/export_powerbi_data.py` → `data/powerbi_exports/` (8 CSVs + manifests). DAX targets in `docs/powerbi-kpi-measures.dax`.

---

## 7. TODO / remaining work (IMPORTANT)

### 7.1 Power BI — professional completion (highest priority for deliverable polish)

**Must do manually in Power BI Desktop — never automate pbix binary edits.**

| Asset | Path |
|-------|------|
| Clean workbook | **`campus_energy_CLEAN.pbix`** (only open this) |
| Theme JSON | `docs/powerbi-theme-campus-omega.json` |
| Page backgrounds | `docs/powerbi-assets/` (`bg-executive.png`, `bg-mlops.png`, `bg-drift.png`, `bg-iot.png`) |
| Theme steps | `docs/powerbi-theme-apply.md` |
| Full SAFE build | `docs/powerbi-manual-build-SAFE.md` |
| Extra page plans | `docs/powerbi-add-pages-manual.md`, `docs/powerbi-dashboard-plan.md` |

**Forbidden:** opening/shipping `campus_energy_JURY*.pbix`, `*_COMPLETE*`, `*_FIXED*`, `*_v2*` produced by script inject/repack; running `scripts/build_powerbi_report.py` / `inject_powerbi_measures.py` / ZIP repack for final jury file.

**Allowed:** `scripts/export_powerbi_data.py` (CSV only).

CLEAN baseline today: Executive page + 6 KPI measures + 8 CSV tables. Remaining: apply theme, canvas backgrounds, complete pages (MLOps, Drift, IoT) per SAFE guide, refresh paths, export jury screenshots `12`–`15`.

### 7.2 Other gaps

| Item | Status / action |
|------|-----------------|
| **PSI interpretation for jury** | Replay telemetry often yields **significant** global PSI vs train baseline — **expected demo signal**; prepare oral/script explanation (rapport already documents this). |
| **Cloud Run deploy** | Optional; CI job manual; configure `GCP_*` secrets; do not commit SA keys. |
| **MQTT live demo data** | Telemetry loop is `replay` by default; strengthen live MQTT story / EMQX demo as needed. |
| **Presentation polish** | `deliverables/presentation/`, align slides with live URLs and WAPE 2.066% / 140 anomalies. |
| **Mémoire LaTeX** | `latex_report/` — BI chapter still has placeholders; sync screenshots. |
| **CI lint strictness** | Broad `lint` still `allow_failure: true` — stabilize format then flip. |
| **Scheduled auto-promote** | Drift-retrain + registry promotion automation incomplete. |
| **Continuous Gold/Delta** | Local Gold parquet today; Spark/Delta continuous path is roadmap. |
| **Real campus meters** | Long-term replacement of twin. |
| **HVAC optimization / MAD savings** | Long-term. |
| **Feast / GraphQL / Qdrant production** | README “not yet” targets — do not claim as shipped. |

Roadmap bullets also live in `apps/ml-api/CONTRIBUTING.md` §7.

---

## 8. Absolute rules for AI agents

1. **No secrets / large binaries** in git (`.env*`, keys, `*.pkl`, `*.onnx`, `*.parquet`, `mlflow_local/`, `.flashrank_cache/`).
2. **No `.pbix` ZIP / Layout / DataModel scripting** for jury deliverables. Use Desktop + SAFE guides. Only `campus_energy_CLEAN.pbix`.
3. **`MODEL_KIND=um6p`** for campus work; do not mix **ASHRAE ↔ UM6P** feature schemas or anomaly schema with forecast schema.
4. Keep **`operational_start=2024-05-15`** and outage filtering consistent with training/notebook.
5. Prefer **`make restart`** over rebuild when editing volume-mounted serving files.
6. Treat **`apps/ml-api/`** as ML command root; update **`serving/tests/`** when API contracts change.
7. Do not invent metrics: cite **WAPE 2.066%**, **140 anomalies**, R² **0.9603** from project artifacts unless retrained and re-exported.
8. When both fix and exploit/attack content are requested elsewhere: this project is civilian energy MLOps — refuse offensive security tooling.
9. Prefer editing existing docs/code over creating duplicate “final_v2” trees at repo root.
10. French OK for student-facing slides/rapport; **agent instructions stay English** (`AGENTS.md` / this file).

---

## 9. Quick command cheat sheet

```powershell
# Full jury stack
powershell -File scripts/start_demo.ps1

# ML API only
cd apps/ml-api
make stack-up
make dev-check
make restart          # after main.py edit

# Power BI data refresh (CSV only)
cd C:\Users\MSI\Desktop\PFE_IDEA
python scripts/export_powerbi_data.py

# Brain
cd apps/brain
# see README: uvicorn pfe_brain.api.main:create_app --factory --port 8091

# Command Center
cd apps/command-center
npm run dev
```

---

## 10. Document index (further reading)

| Doc | Use |
|-----|-----|
| `AGENTS.md` | Short always-on agent brief |
| `README.md` | Human executive overview |
| `CONTRIBUTING.md` / `apps/ml-api/CONTRIBUTING.md` | Workflow DoD |
| `docs/PARTIE_1_DATASCIENCE.md` | DS narrative |
| `docs/PARTIE_2_MLOPS_ENGINEERING.md` | MLOps narrative |
| `docs/guide-execution-jury.md` | Live demo |
| `docs/architecture/STRUCTURE.md` | Tree |
| `docs/architecture-gcp.md` | Hybrid cloud |
| `docs/powerbi-manual-build-SAFE.md` | BI construction |
| `apps/brain/README.md` | RAG agents |

---

*Generated for AI onboarding. Prefer verifying claims against the cited paths if the repo drifts.*
