# GCS External Table Gold — UM6P Parquet for Power BI DirectQuery

> **Scope:** Plain BigQuery **external table** over the UM6P Gold feature file (`um6p_gold_features.parquet`) on GCS.  
> **No BigLake connection** — no `WITH CONNECTION`, no `campus-omega-gcs` connection object.  
> **Do not edit** `.pbix` files. For the full Power BI story (CSV snapshots, DAX, pages), see [`docs/powerbi-gcp-integration-guide.md`](../../../docs/powerbi-gcp-integration-guide.md).

---

## 1. Gold layer paths (verified in repo)

### UM6P Gold — **Power BI target**

| | Path |
|---|------|
| **Local (source of truth today)** | `apps/ml-api/pipeline_2_ai/artifacts/um6p/gold/um6p_gold_features.parquet` |
| **GCS (intended for BigQuery / Power BI)** | `gs://smart-eng-delta-pfe-smart-eng-achraf/powerbi/um6p_gold_features.parquet` |
| **Build script** | `apps/ml-api/pipeline_2_ai/scripts/build_um6p_gold.py` |
| **Manifest** | `apps/ml-api/pipeline_2_ai/artifacts/um6p/gold/um6p_gold_manifest.json` |

Sources:

- GCS bucket name from Terraform: `infra/gcp/gcp/terraform/terraform.tfvars` → `delta_bucket_name = "smart-eng-delta-pfe-smart-eng-achraf"`
- Power BI upload prefix: `docs/powerbi-gcp-integration-guide.md` § A.3
- Local ↔ cloud mapping: `docs/architecture-gcp.md` (Gold features row)

**Upload is required** before the external table works — the Parquet exists locally; the `powerbi/` prefix on GCS is the documented target, not guaranteed populated.

```powershell
# Build Gold (from apps/ml-api)
python pipeline_2_ai/scripts/build_um6p_gold.py

# Upload once
gcloud storage cp `
  "apps/ml-api/pipeline_2_ai/artifacts/um6p/gold/um6p_gold_features.parquet" `
  "gs://smart-eng-delta-pfe-smart-eng-achraf/powerbi/um6p_gold_features.parquet"
```

### ASHRAE Medallion Gold — **different dataset (do not use for UM6P Power BI)**

| Path | Format | Schema |
|------|--------|--------|
| `gs://smart-eng-delta-pfe-smart-eng-achraf/gold/hourly_features/data.parquet` | **Plain Parquet** | ASHRAE (`building_id`, `event_ts`, `hour`, `is_weekend`, `reading_kwh`) |
| `gs://smart-eng-delta-pfe-smart-eng-achraf/gold/hourly_features/` (Spark/Dataproc) | **Delta Lake** (`_delta_log/`) | Same ASHRAE aggregation |

Sources:

- Parquet upload: `infra/gcp/scripts/batch_medallion_gcs.py` → `upload_df(..., "gold/hourly_features")` writes `data.parquet` via `df.to_parquet`
- Delta write: `infra/gcp/spark/batch_medallion_cloud.py` → `gold.write.format("delta")`
- Config property: `infra/gcp/config/settings.py` → `gold_hourly = gs://{GCS_DELTA_BUCKET}/gold/hourly_features`

The bucket is named `smart-eng-delta-*` but the **Windows batch path uses plain Parquet**, not Delta. UM6P Gold is **always plain Parquet** (`um6p_gold_manifest.json`: `"format": "parquet"`).

---

## 2. Parquet vs Delta — determination

| Layer | File | Format |
|-------|------|--------|
| **UM6P Gold (this guide)** | `um6p_gold_features.parquet` | **Plain Parquet** |
| ASHRAE GCS (gcloud batch) | `gold/hourly_features/data.parquet` | **Plain Parquet** |
| ASHRAE GCS (Spark cloud) | `gold/hourly_features/` | **Delta** (has `_delta_log/`) |

**External table SQL in this folder uses `format = 'PARQUET'`** — no Delta syntax needed for UM6P Gold.

---

## 3. Column schema (real — not invented)

Read from local file with PyArrow (`2026-09-03`):

```
event_ts              timestamp[ns, tz=UTC]  → INT64 (external table; nanoseconds since epoch)
campus_load_kw        double                 → FLOAT64
hour_sin … wind_speed  double (most)         → FLOAT64
month_cos             double                 → FLOAT64
is_weekend            int64                  → INT64
is_break              int32                  → INT64
```

**25 columns**, **13 993 rows** (`um6p_gold_manifest.json`: `n_rows`, `operational_start=2024-05-15`).

Cross-check: `um6p_gold_manifest.json` lists 23 forecast features + `event_ts` (timeline) + `campus_load_kw` (target) = 25 columns.

> **Note:** An earlier draft in `docs/powerbi-gcp-integration-guide.md` § A.3 typed `month_cos`, `relative_humidity_pct`, and `CDD` as `INT64` — the Parquet file stores them as floating point. This script uses the **measured** types.
>
> **`event_ts` cast:** Parquet stores nanoseconds as INT64 in `um6p_gold_features`; `create_biglake_gold.sql` exposes TIMESTAMP in the `fact_campus_load` **view** via `TIMESTAMP_MICROS(DIV(CAST(event_ts AS INT64), 1000))`. Star-schema views (`v_dim_date`, `v_fact_campus_load`) read from that view and filter with TIMESTAMP literals.

Feature contract: `apps/ml-api/pipeline_2_ai/features/feature_contract.py`, preprocessing: `um6p_preprocessing.py`.

---

## 4. GCP identifiers

| Setting | Value | Source |
|---------|-------|--------|
| Project ID | `pfe-smart-eng-achraf` | `infra/gcp/gcp/terraform/terraform.tfvars` |
| Region (GCS) | `europe-west1` | Terraform |
| BigQuery dataset location | `EU` | `docs/powerbi-gcp-integration-guide.md` § A.2 |
| Dataset | `campus_omega` | `infra/gcp/bigquery/views/*.sql` |
| Delta bucket | `smart-eng-delta-pfe-smart-eng-achraf` | Terraform |
| Raw bucket | `smart-eng-raw-pfe-smart-eng-achraf` | Terraform |

---

## 5. Manual setup steps

### Step 0 — Prerequisites

- Billing enabled on `pfe-smart-eng-achraf`
- `gcloud` + `bq` CLI authenticated (`gcloud auth login`, `gcloud auth application-default login`)
- Local Gold built (see § 1)

### Step 1 — Enable APIs

```powershell
gcloud config set project pfe-smart-eng-achraf
gcloud services enable `
  bigquery.googleapis.com `
  storage.googleapis.com
```

No `bigqueryconnection.googleapis.com` required — plain external tables do not use a BigLake connection.

### Step 2 — Upload Gold Parquet to GCS

See § 1. Confirm:

```powershell
gcloud storage ls gs://smart-eng-delta-pfe-smart-eng-achraf/powerbi/
```

### Step 3 — IAM for BigQuery → GCS read

Plain external tables use the **BigQuery service account**, not a connection SA:

```powershell
$ProjectNumber = gcloud projects describe pfe-smart-eng-achraf --format="value(projectNumber)"
$BqSa = "$ProjectNumber@bigquery-accounts.iam.gserviceaccount.com"

gcloud storage buckets add-iam-policy-binding gs://smart-eng-delta-pfe-smart-eng-achraf `
  --member="serviceAccount:$BqSa" `
  --role="roles/storage.objectViewer"
```

### Step 4 — Create dataset (if absent)

```powershell
bq mk --location=EU --dataset pfe-smart-eng-achraf:campus_omega
```

### Step 5 — Run external table SQL

```powershell
Get-Content infra/gcp/bigquery/create_biglake_gold.sql -Raw | bq query --use_legacy_sql=false --project_id=pfe-smart-eng-achraf
```

Or use the all-in-one script (same steps):

```powershell
powershell -File infra/gcp/bigquery/setup_biglake_gold.ps1
```

Creates:

| Object | Type | Purpose |
|--------|------|---------|
| `um6p_gold_features` | External table | Direct read from GCS Parquet (raw INT64 `event_ts`) |
| `fact_campus_load` | View | Casts `event_ts` to TIMESTAMP for star-schema views |

Legacy `ext_um6p_gold_features` (BigLake) is dropped if present.

### Step 6 — Deploy star-schema views

After `fact_campus_load` exists:

```powershell
Get-Content infra/gcp/bigquery/views/v_dim_date.sql -Raw | bq query --use_legacy_sql=false
Get-Content infra/gcp/bigquery/views/v_fact_campus_load.sql -Raw | bq query --use_legacy_sql=false

# Optional: remaining views
Get-ChildItem infra/gcp/bigquery/views/v_*.sql | ForEach-Object {
  Get-Content $_.FullName -Raw | bq query --use_legacy_sql=false
}
```

Key views for Power BI: `v_dim_date`, `v_fact_campus_load` (see [`views/README.md`](views/README.md)).

### Step 7 — IAM for Power BI service account

Create a dedicated reader SA (if not exists):

```powershell
gcloud iam service-accounts create powerbi-reader `
  --display-name="Power BI BigQuery Reader"

$PbiSa = "powerbi-reader@pfe-smart-eng-achraf.iam.gserviceaccount.com"
```

BigQuery roles (dataset or project level):

```powershell
# Dataset-level (recommended — least privilege)
bq add-iam-policy-binding `
  --member="serviceAccount:$PbiSa" `
  --role="roles/bigquery.dataViewer" `
  pfe-smart-eng-achraf:campus_omega

bq add-iam-policy-binding `
  --member="serviceAccount:$PbiSa" `
  --role="roles/bigquery.jobUser" `
  pfe-smart-eng-achraf:campus_omega
```

Optional project-level job role if dataset binding is insufficient for DirectQuery:

```powershell
gcloud projects add-iam-policy-binding pfe-smart-eng-achraf `
  --member="serviceAccount:$PbiSa" `
  --role="roles/bigquery.jobUser"
```

Download JSON key for Power BI Desktop (org policy permitting):

```powershell
gcloud iam service-accounts keys create powerbi-reader-key.json `
  --iam-account=$PbiSa
```

> Full IAM + publish flow: `docs/powerbi-gcp-integration-guide.md` § C and § G.

### Step 8 — Power BI Desktop (DirectQuery)

1. Open **`campus_energy_CLEAN.pbix`** only (never script-edited copies).
2. **Get data** → **Google BigQuery**.
3. Sign in with the service account JSON or Google account with BQ access.
4. Navigator: project `pfe-smart-eng-achraf` → dataset `campus_omega`.
5. Select **`v_fact_campus_load`** and **`v_dim_date`** (and other views as needed).
6. Choose **DirectQuery** (recommended for cloud refresh — see guide § 12).
7. Relationship: `v_dim_date[date_key]` → `v_fact_campus_load[date_key]` (1:N).
8. Reuse DAX from `docs/powerbi-kpi-measures.dax` (replace `um6p_gold_sample` with `v_fact_campus_load` where documented).

---

## 6. Files in this folder

| File | Role |
|------|------|
| [`create_biglake_gold.sql`](create_biglake_gold.sql) | External table + `fact_campus_load` view (filename kept for compatibility) |
| [`setup_biglake_gold.ps1`](setup_biglake_gold.ps1) | End-to-end gcloud/bq automation (manual run) |
| [`views/`](views/) | Star-schema views (`v_dim_date`, `v_fact_campus_load`, …) |

---

## 7. Validation

```sql
SELECT
  COUNT(*) AS n_rows,
  MIN(event_ts) AS ts_min,
  MAX(event_ts) AS ts_max,
  AVG(campus_load_kw) AS avg_load_kw
FROM `pfe-smart-eng-achraf.campus_omega.fact_campus_load`;
```

Expected: **13 993** rows; `ts_min` ≥ `2024-05-27` (post lag warmup); `operational_start` filter applied at view layer (`event_ts >= TIMESTAMP('2024-05-15 00:00:00 UTC')` in `v_fact_campus_load.sql`).

---

## 8. Import vs GCS external table

| Approach | Pros | Cons |
|----------|------|------|
| **`bq load` native table** | Fast repeated queries; simpler IAM | Copy step; stale until reload |
| **GCS external table (this guide)** | No copy; reads GCS directly; fresh after Parquet upload | BigQuery SA needs GCS IAM; DirectQuery latency |
| **CSV Import (jury default)** | Works offline | Manual export via `scripts/export_powerbi_data.py` |

For automated cloud refresh with live GCS Gold, plain external table + DirectQuery is the target path documented here.

---

## 9. Related docs

- [`docs/powerbi-gcp-integration-guide.md`](../../../docs/powerbi-gcp-integration-guide.md) — full GCP → Power BI guide (CSV loads, DAX, pages, refresh)
- [`docs/architecture-gcp.md`](../../../docs/architecture-gcp.md) — hybrid local/GCS mapping
- [`infra/gcp/README.md`](../README.md) — Terraform buckets and cloud workflow
