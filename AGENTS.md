# AGENTS.md — CAMPUS Ω (AI agent onboarding)

> **Read this first** (Roo Code / Cursor / Copilot). Fuller spec: [`docs/PROJECT_SPEC_FOR_AI.md`](docs/PROJECT_SPEC_FOR_AI.md).  
> Project: **Plateforme d'Analyse Énergétique Dynamique** — UM6P Benguerir digital twin (PFE, Achraf ER-RAHOUTI).  
> Remote: GitLab · default branch `master`.

---

## 0. Absolute rules (do not violate)

1. **Never commit secrets** (`.env*`, API keys, GCP SA JSON) or **large binaries** (`*.pkl`, `*.onnx`, `*.parquet`, caches).
2. **Never script-edit / repack `.pbix`** (ZIP/Layout/DataModel). Corrupts Desktop: *“encrypted or corrupted”*. Open **`campus_energy_CLEAN.pbix` only**. Data refresh via `scripts/export_powerbi_data.py` is OK.
3. Default serving: **`MODEL_KIND=um6p`** (LightGBM campus). Do **not** mix **`Um6pFeatures`** with **`AshraeFeatures`** (or ASHRAE payloads on UM6P endpoints).
4. Respect **`operational_start=2024-05-15`** and Jan–May outage filter (`um6p_preprocessing.py`). Do not train/serve on unfiltered outage zeros.
5. After editing volume-mounted `serving/main.py` (or sibling mounts): **`make restart`** in `apps/ml-api/` — not a full image rebuild.
6. ML command root is **`apps/ml-api/`** (`Makefile`, `workflow.py`). Run `make dev-check` before MR-sized changes.

---

## 1. What this repo is

Hybrid **local Docker ↔ GCP** energy platform: IoT/MQTT → Kafka → Medallion/Gold → train UM6P → MLflow → FastAPI → Grafana/Prometheus + Power BI + Brain RAG + Command Center.

| Fact | Value |
|------|--------|
| Production forecast | `um6p-lightgbm-campus` · **WAPE 2.066%** · RMSE 6.529 kW · R² 0.9603 |
| Anomaly | `um6p-anomaly-if` · Isolation Forest · **~140** events (~1% contamination) |
| Data honesty | Digital twin (ASHRAE-cycled profiles + real Benguerir weather), **not** live campus meters |
| Gate | WAPE &lt; ~3% (`make test-um6p`) |

---

## 2. Monorepo map

| Path | Role |
|------|------|
| `apps/ml-api/` | **MLOps core**: Kafka, Spark/Delta, LightGBM, MLflow, FastAPI, drift, Grafana provisioning |
| `apps/brain/` | Multi-agent Graph-RAG (LangGraph, FlashRank) · port **8091** |
| `apps/command-center/` | React/Vite portal · Cytoscape / 3D · port **5173** |
| `apps/iot-edge/` | MQTT/EMQX, ONNX edge, HorizonX |
| `infra/gcp/` | Cloud Run / Terraform deploy |
| `docs/` | Source-of-truth docs (architecture, Power BI, jury guides) |
| `data/` | Twin datasets + `powerbi_exports/` |
| `deliverables/` | Jury PPT/PDF |
| `latex_report/` | Formal mémoire (LaTeX) |
| `scripts/` | `start_demo.ps1`, Power BI CSV export |
| `platform/`, `backend/`, `notebooks/`, `_archive/` | Supporting / EDA / legacy |

Canonical tree: `docs/architecture/STRUCTURE.md`. Conventions: root `CONTRIBUTING.md` + `apps/ml-api/CONTRIBUTING.md`.

---

## 3. Core dependencies

**`apps/ml-api/requirements.txt`**: FastAPI, uvicorn, LightGBM, XGBoost, scikit-learn, MLflow, Kafka, PySpark, Delta, Prometheus client, pandas/numpy, PyTorch (training stack), loguru.

**Tooling** (`pyproject.toml`): Python **3.11**, ruff + black (line-length 100), pytest → `pipeline_2_ai/serving/tests`.

**`apps/brain/`**: FastAPI, LangGraph, sentence-transformers, FlashRank, OpenAI-compatible clients.

**`apps/command-center/`**: React 19, Vite 6, Tailwind, Recharts, Cytoscape, three.js.

**Compose stack** (`apps/ml-api/docker-compose.yml`): Zookeeper, Kafka, Kafka UI `:8080`, MLflow `:5000`, API `:8000`, Grafana `:3000`, Prometheus. `MODEL_KIND=um6p`, artifact paths under `/app/um6p_artifacts/`. Volume mounts: `main.py`, `drift.py`, `telemetry_loop.py`, `online_features.py`.

Hybrid mapping: `docs/architecture-gcp.md` (local MinIO/Kafka ↔ GCS/Pub/Sub; same API image).

---

## 4. Pipeline & key modules

```
IoT/MQTT (EMQX) → Kafka → Medallion / Gold parquet → train_um6p_* → MLflow Registry
       → FastAPI (/predict, /anomaly, /drift) → Grafana · Power BI · Brain · Command Center
```

| Module | Path |
|--------|------|
| Orchestrator | `apps/ml-api/workflow.py` (`--step um6p\|um6p-test\|register-um6p\|gold-um6p\|pipeline-v2\|dev-check\|stack-up\|…`) |
| Forecast train (8 models) | `pipeline_2_ai/training/train_um6p_forecast.py` |
| Anomaly train (IF) | `pipeline_2_ai/training/train_um6p_anomaly.py` |
| Features / outage filter | `pipeline_2_ai/features/um6p_preprocessing.py` |
| Feature contract | `pipeline_2_ai/features/feature_contract.py` |
| Serving API | `pipeline_2_ai/serving/main.py` |
| Online features V2 | `pipeline_2_ai/serving/online_features.py` |
| Register scripts | `pipeline_2_ai/scripts/register_um6p_model.py`, `register_um6p_anomaly.py`, `register_um6p_baseline.py` |
| Make targets | `apps/ml-api/Makefile` |
| CI | `.gitlab-ci.yml` → validate → test → monitor → train → build → deploy (Cloud Run manual) |

---

## 5. Feature schemas — DO NOT MIX

| Schema | Use | Distinctive fields |
|--------|-----|--------------------|
| **`Um6pFeatures`** | `MODEL_KIND=um6p` `/predict` | `doy_*`, `is_break`, `load_lag_*`, `temperature_c`, `relative_humidity_pct`, `temp_x_humidity` — **no** `square_feet` |
| **`AshraeFeatures`** | Legacy `MODEL_KIND=ashrae` | `lag_*`, `air_temperature`, `dew_temperature`, `cloud_coverage`, **`square_feet`** |
| **`AnomalyFeatures`** | `POST /anomaly` only | `campus_load_kw`, residuals/z-score, pole shares (`gu_share`, …) — leaner than forecast |

Tests: `pipeline_2_ai/serving/tests/test_um6p_api.py`. Update tests if schemas change.

---

## 6. FastAPI endpoints (`:8000`)

| Method | Path | Notes |
|--------|------|-------|
| GET | `/health` | `?validate=true` sample predict |
| GET | `/model-info` | Active model metadata |
| POST | `/reload-model` | Hot reload |
| POST | `/predict`, `/predict/batch` | Forecast (≤1000 batch) |
| POST | `/predict/online` | Pipeline V2 online cache |
| GET/POST | `/features/online` | Online feature store |
| GET | `/pipeline/v2/status` | V2 readiness |
| POST | `/anomaly` | Isolation Forest |
| GET | `/drift` | PSI vs `um6p_drift_baseline.json` (&lt;0.10 none · 0.10–0.25 moderate · &gt;0.25 significant) |
| POST | `/retrain` | MLOps trigger |
| GET/POST | `/mlops/status`, GET `/mlops/events` | Status bus |
| POST | `/audit/generate` | Audit report |
| GET | `/metrics` | Prometheus |
| GET | `/docs` | Swagger |

---

## 7. Brain API (`:8091`) — quick map

`GET /health`, `/models`, `POST /models/select`, `POST /query`, `POST /query/stream`, `GET /graph`, `GET /graph/{id}`, reports (`/report/*`), `POST /ingest/document`, `POST /knowledge/reload`. See `apps/brain/README.md`.

**Retrieval (honest):** LangGraph **6 agents**. RAG = **Nemotron embed** (optional, 2048d) or **`all-MiniLM-L6-v2`** + FlashRank + **in-memory project graph** (~28 entities). **Content safety:** `llm/safety.py` moderates before Planner when `NVIDIA_SAFETY_API_KEY` set. **Planner LLM:** Nemotron Ultra / Ollama. **Notion is not RAG** (audit export only). **Qdrant** not wired at startup. **No automatic runtime LLM failover** (`failover.py` unused).

---

## 8. Coding style & workflow

- Conventional commits: `feat:`, `fix:`, `chore:`, `docs:`, `refactor:`, `test:` · branches `feat/…`, `fix/…`
- Pre-MR: `cd apps/ml-api && make dev-check` (lint + test)
- Train/register: `make train-um6p` · `make test-um6p` · `make register-um6p`
- Full jury demo: `powershell -File scripts/start_demo.ps1`
- DoD: lint+test green · CI green · schema/tests/docs updated · no secrets/binaries

---

## 9. TODO / remaining work (priority)

1. **Power BI professional finish (CRITICAL)** — Manual only in Desktop:
   - Theme: `docs/powerbi-theme-campus-omega.json`
   - Backgrounds: `docs/powerbi-assets/`
   - Guides: `docs/powerbi-theme-apply.md`, `docs/powerbi-manual-build-SAFE.md`, `docs/powerbi-gcp-integration-guide.md` (BigQuery → Power BI)
   - Open **`campus_energy_CLEAN.pbix` only** — never JURY/COMPLETE/FIXED/v2 script-edited files
2. **PSI jury narrative** — Demo replay often shows **significant** PSI vs training baseline; explain as expected monitor signal, not platform failure.
3. **Optional Cloud Run deploy** — CI job `deploy-cloud-run` (manual); vars `GCP_*` in GitLab.
4. **MQTT live demo polish** — EMQX + telemetry loop (`TELEMETRY_DATA_MODE=replay` today); strengthen live story if needed.
5. **Presentation / mémoire polish** — `deliverables/presentation/`, `latex_report/`, screenshot set in `docs/report-screenshots/`. **Diagrammes pipeline : source Eraser** (`docs/architecture/*.eraser` → export PNG `latex_report/figures/pipelines/` ; draw.io déprécié).
6. Longer-term (CONTRIBUTING roadmap): scheduled drift-retrain automation, continuous Gold/Delta, real meters, HVAC optimization, Feast beyond local contract.

---

## 10. Local URLs (demo)

| Service | URL |
|---------|-----|
| API Swagger | http://localhost:8000/docs |
| MLflow | http://localhost:5000 |
| Kafka UI | http://localhost:8080 |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 (`admin` / `smarteng123`) |
| Brain | http://localhost:8091 |
| Command Center | http://localhost:5173 |

Jury runbook: `docs/guide-execution-jury.md`.

---

## 11. Note courte (étudiant)

Racine ML = `apps/ml-api/`. Démo = `scripts/start_demo.ps1`. Power BI = **uniquement** `campus_energy_CLEAN.pbix` + guides SAFE/thème. Ne pas mélanger schémas ASHRAE/UM6P. Ne jamais committer `.env` ni éditer un `.pbix` en script.
