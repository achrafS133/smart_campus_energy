# CAMPUS Ω — GCS Gold external table setup (manual execution — DO NOT run in CI without credentials)
# Companion to create_biglake_gold.sql and BIGLAKE_GOLD_SETUP.md
#
# Uploads local UM6P Gold Parquet to GCS, grants BigQuery SA GCS read, runs SQL.
# No BigLake connection required.

$ErrorActionPreference = "Stop"

$ProjectId   = if ($env:GCP_PROJECT_ID) { $env:GCP_PROJECT_ID } else { "pfe-smart-eng-achraf" }
$Region      = if ($env:GCP_REGION) { $env:GCP_REGION } else { "europe-west1" }
$BqLocation  = "EU"
$Dataset     = "campus_omega"
$DeltaBucket = if ($env:GCS_DELTA_BUCKET) { $env:GCS_DELTA_BUCKET } else { "smart-eng-delta-$ProjectId" }
$GoldGcsUri  = "gs://$DeltaBucket/powerbi/um6p_gold_features.parquet"
$RepoRoot    = Split-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) -Parent
$LocalGold   = Join-Path $RepoRoot "apps\ml-api\pipeline_2_ai\artifacts\um6p\gold\um6p_gold_features.parquet"
$SqlFile     = Join-Path $PSScriptRoot "create_biglake_gold.sql"

Write-Host "=== CAMPUS Ω GCS Gold (plain external table) ===" -ForegroundColor Cyan
Write-Host "Project : $ProjectId"
Write-Host "GCS URI : $GoldGcsUri"
Write-Host ""

# 1. APIs
Write-Host "[1/5] Enable BigQuery + Storage APIs..."
gcloud config set project $ProjectId
gcloud services enable bigquery.googleapis.com storage.googleapis.com

# 2. Build Gold locally if missing
if (-not (Test-Path $LocalGold)) {
    Write-Host "[2/5] Local Gold missing — running build_um6p_gold.py..."
    Push-Location (Join-Path $RepoRoot "apps\ml-api")
    python pipeline_2_ai/scripts/build_um6p_gold.py
    Pop-Location
} else {
    Write-Host "[2/5] Local Gold found: $LocalGold"
}

# 3. Upload Parquet to GCS
Write-Host "[3/5] Upload Gold Parquet to GCS..."
gcloud storage cp $LocalGold $GoldGcsUri

# 4. IAM — BigQuery service account needs GCS read for plain external tables
Write-Host "[4/5] IAM — grant BigQuery SA storage.objectViewer on delta bucket..."
$ProjectNumber = gcloud projects describe $ProjectId --format="value(projectNumber)"
$BqSa = "$ProjectNumber@bigquery-accounts.iam.gserviceaccount.com"
Write-Host "  BigQuery SA: $BqSa"
gcloud storage buckets add-iam-policy-binding "gs://$DeltaBucket" `
  --member="serviceAccount:$BqSa" `
  --role="roles/storage.objectViewer"

# 5. Run SQL (external table + fact_campus_load view)
Write-Host "[5/5] Execute create_biglake_gold.sql..."
Get-Content $SqlFile -Raw | bq query --use_legacy_sql=false --project_id=$ProjectId

Write-Host ""
Write-Host "Done. Deploy star-schema views:" -ForegroundColor Green
Write-Host "  Get-Content infra/gcp/bigquery/views/v_dim_date.sql -Raw | bq query --use_legacy_sql=false"
Write-Host "  Get-Content infra/gcp/bigquery/views/v_fact_campus_load.sql -Raw | bq query --use_legacy_sql=false"
Write-Host ""
Write-Host "Power BI: Get Data > Google BigQuery > DirectQuery > campus_omega.v_fact_campus_load"
