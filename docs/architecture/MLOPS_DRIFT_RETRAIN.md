# MLOps Engine — Drift Monitoring & Retraining Loop

**Project:** PFE Achraf ER-RAHOUTI · UMI / UM6P · 2025–2026
**Scope:** UM6P campus forecast (LightGBM) + anomaly detection (Isolation Forest), MLflow registry, PSI drift monitoring, and the drift-triggered retraining loop.

---

## 1. Components

| Concern | File | Registry name |
|---------|------|---------------|
| Forecast model (served) | `training/train_um6p_forecast.py` → `um6p_lightgbm_campus.pkl` | `um6p-lightgbm-campus` |
| Anomaly model | `training/train_um6p_anomaly.py` | `um6p-anomaly-if` |
| Drift baseline builder | `scripts/build_drift_baseline.py` | → `um6p_drift_baseline.json` |
| Drift monitor (inline) | `serving/drift.py` (`DriftMonitor`) | Prometheus `feature_drift_psi{feature}` |
| MLflow registration | `scripts/register_um6p_model.py` | promotes → **Production** |
| Retrain loop | `scripts/drift_retrain_loop.py` | orchestrates the chain |
| Orchestrator | `workflow.py` (`--step um6p / register-um6p / drift-baseline / drift-retrain`) | — |

---

## 2. Population Stability Index (PSI)

Drift is measured with **PSI**, comparing the distribution of recent live inputs
against a training baseline (decile bins):

```
PSI < 0.10     → no significant drift
0.10 ≤ PSI < 0.25 → moderate drift (watch)
PSI ≥ 0.25     → significant drift (retrain candidate)
```

Monitored features (weather + load regime): `temperature_c`,
`relative_humidity_pct`, `load_lag_1h`, `rolling_mean_24h`.

The monitor is **cheap and dependency-free** (numpy only): it keeps a rolling
window (500 samples) per feature and needs `min_samples=50` before reporting.
Every `/predict` call feeds `DriftMonitor.record()`, and `GET /drift` returns the
current summary. Values are also exported to Prometheus for Grafana alerting.

---

## 3. Consistency Fix (served == registered)

Previously the registration path registered **XGBoost** (`um6p-xgboost-campus`)
while the API served **LightGBM** (`um6p-lightgbm-campus`) — the registry never
held the served model under its resolved name.

`register_um6p_model.py` now registers the **served bundle** by default
(`um6p_lightgbm_campus.pkl` → `um6p-lightgbm-campus` → Production), with fallbacks
(`um6p_best_campus.pkl`, `um6p_xgb_campus.pkl`) and env overrides
(`UM6P_REGISTER_PKL`, `UM6P_REGISTER_NAME`). The model family tag is inferred from
the estimator class, so the MLflow lineage always matches production.

---

## 4. Retraining Loop (closed loop)

```mermaid
flowchart TD
    subgraph Serving["Serving (FastAPI :8000)"]
        PRED["/predict · /predict-batch"]
        MON["DriftMonitor.record()"]
        DRIFT["GET /drift → PSI summary"]
        PROM["Prometheus feature_drift_psi"]
    end

    subgraph Loop["drift_retrain_loop.py"]
        CHECK{"max_psi ≥ 0.25<br/>OR --force?"}
        NOOP["Exit 0 · no action"]
        DRY["Exit 2 · --dry-run"]
    end

    subgraph Retrain["Retrain chain"]
        T1["train_um6p_forecast.py<br/>(LightGBM champion)"]
        T2["train_um6p_anomaly.py<br/>(Isolation Forest)"]
        T3["build_drift_baseline.py<br/>(fresh PSI baseline)"]
        T4["register_um6p_model.py<br/>→ MLflow Production"]
    end

    DEPLOY["Redeploy / restart API<br/>(loads new bundle)"]

    PRED --> MON --> DRIFT
    MON --> PROM
    DRIFT --> CHECK
    CHECK -- no --> NOOP
    CHECK -- "yes + dry-run" --> DRY
    CHECK -- "yes" --> T1 --> T2 --> T3 --> T4 --> DEPLOY
    DEPLOY -. serves .-> PRED
```

### Sequence

```mermaid
sequenceDiagram
    autonumber
    participant OP as Operator / CI / cron
    participant LOOP as drift_retrain_loop.py
    participant API as FastAPI /drift
    participant TRAIN as Retrain chain
    participant MLF as MLflow Registry

    OP->>LOOP: run (optionally --force / --dry-run)
    LOOP->>API: GET /drift
    alt monitor unavailable
        API--xLOOP: 503 / unreachable
        LOOP-->>OP: exit 3 (cannot assess)
    else drift summary
        API-->>LOOP: {overall_status, max_psi, features}
        alt max_psi < threshold
            LOOP-->>OP: exit 0 (no action)
        else significant drift
            alt --dry-run
                LOOP-->>OP: exit 2 (report only)
            else execute
                LOOP->>TRAIN: forecast → anomaly → baseline → register
                TRAIN->>MLF: log + promote to Production
                MLF-->>LOOP: new version vN → Production
                LOOP-->>OP: exit 0 (retrained)
            end
        end
    end
```

---

## 4b. Champion/Challenger Promotion Guard

`register_um6p_model.py` never blindly overwrites Production. It reads the current
Production champion's metrics from MLflow **before** logging the challenger, then
decides:

```
promote  ⟺  WAPE_challenger − WAPE_champion ≤ UM6P_WAPE_TOLERANCE_PP   (default 0.50 pp)
        AND  (RMSE_challenger − RMSE_champion) / RMSE_champion ≤ UM6P_RMSE_TOLERANCE_PCT (default 5 %)
```

- **First registration** (no champion) → promote.
- **Within tolerance** → challenger promoted to Production, old champion archived.
- **Regression** → challenger is still logged and moved to **Staging** (tagged
  `promotion_blocked=true`); the champion stays live. Script exits `4`.
- **Bypass** → `UM6P_FORCE_PROMOTE=1`.

The retrain loop treats exit `4` as a *valid* outcome ("retrained, champion
retained") — it does not fail the pipeline.

```mermaid
flowchart LR
    NEW["Challenger logged<br/>(new version)"] --> CMP{"WAPE Δ ≤ tol<br/>AND RMSE Δ ≤ tol?"}
    CMP -- yes --> PROMO["→ Production<br/>(archive champion)"]
    CMP -- no --> BLOCK["→ Staging<br/>tag promotion_blocked<br/>exit 4"]
    CMP -- "no champion" --> PROMO
    CMP -- "FORCE_PROMOTE=1" --> PROMO
```

---

## 4c. CI/CD Scheduled Pipelines (`.gitlab-ci.yml`)

Two schedule modes (set `SCHEDULE_TASK` in **Settings > CI/CD > Schedules**):

| `SCHEDULE_TASK` | Job | Stage | Behaviour |
|-----------------|-----|-------|-----------|
| `drift-check` | `drift-check` | `monitor` | Lightweight detector — hits prod `/drift` in `--dry-run`. Exit 0 = green (no drift), exit 2 = **red alert** (drift), exit 3 = tolerated (API unreachable). |
| `drift-retrain` | `drift-retrain` | `train` | Full loop — retrains + re-registers only if drift is present (exits in ~5 s otherwise). Requires `MLFLOW_TRACKING_URI` CI variable + committed dataset. |

Required CI/CD variables: `GCP_PROJECT_ID`, `GCP_REGION`, `GCP_SA_KEY` (deploy),
`MLFLOW_TRACKING_URI` (drift-retrain). Tunables: `DRIFT_API_URL`, `PSI_THRESHOLD`.

Scheduled pipelines are enabled via the top-level `workflow.rules`
(`$CI_PIPELINE_SOURCE == "schedule"`).

---

## 5. Commands

```powershell
# From apps/ml-api

# Full retrain + fresh drift baseline (LightGBM + IF)
python workflow.py --step um6p

# Register the served LightGBM model to MLflow Production
python workflow.py --step register-um6p

# (Re)build only the PSI drift baseline
python workflow.py --step drift-baseline

# Drift-triggered closed loop (checks /drift, retrains if significant)
python workflow.py --step drift-retrain

# Direct script use with options
python pipeline_2_ai/scripts/drift_retrain_loop.py --dry-run
python pipeline_2_ai/scripts/drift_retrain_loop.py --threshold 0.20
python pipeline_2_ai/scripts/drift_retrain_loop.py --force
```

Exit codes for `drift_retrain_loop.py`: `0` no drift / retrain OK · `2` drift
detected but `--dry-run` · `3` monitor unavailable · `1` a retrain step failed.

---

## 6. Design Notes & Next Improvements

- **Human/gate in the loop:** the loop is a script (not a daemon) so CI or an
  operator decides cadence. `--dry-run` supports a "detect → notify → approve"
  workflow before spending compute.
- **Baseline lifecycle:** `--step um6p` now rebuilds the baseline automatically,
  so PSI never compares against a stale feature distribution after retraining.
- **Champion/Challenger guard (implemented):** `register_um6p_model.py` blocks
  promotion when WAPE/RMSE regress beyond tolerance (see §4b).
- **Scheduling (implemented):** `.gitlab-ci.yml` exposes `drift-check` and
  `drift-retrain` scheduled jobs (see §4c).
- **Anomaly drift:** only forecast features are monitored today; anomaly-input
  drift could be added with a second baseline if needed.
- **Notifications:** a Slack/email webhook on the `drift-check` job's red status
  would close the alerting loop.
- **Closed-loop API (implemented):** `POST /retrain`, `GET|POST /mlops/status`,
  `GET /mlops/events` (SSE) paint OMEGA LightGBM/FastAPI/MLflow nodes red→green.
- **GitLab Trigger API:** when `GITLAB_PROJECT_ID` + `GITLAB_TRIGGER_TOKEN` are set,
  `drift_retrain_loop.py` fires `POST /api/v4/projects/:id/trigger/pipeline`.
- **Executive audit:** `POST /audit/generate` (ReportLab PDF + optional Notion).
- **PFE Brain tools:** NL → `trigger_retrain` / `send_slack_alert` / `get_system_health`.

---

## 7. One-Line Summary

> The MLOps engine serves a LightGBM champion (registered in MLflow as the same
> name it resolves), continuously measures input drift via PSI on `/predict`, and
> a drift-triggered loop retrains → rebuilds the baseline → re-registers to
> Production when PSI crosses the significant threshold.
