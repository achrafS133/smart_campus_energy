# Continue GCP pipeline - ASCII-only PowerShell (Windows safe)
param(
    [ValidateSet("verify", "ingest", "medallion", "train", "all")]
    [string]$Step = "all"
)

$ProjectId = "pfe-smart-eng-achraf"
$Region = "europe-west1"

$env:CLOUD_PROVIDER = "gcp"
$env:GCP_PROJECT_ID = $ProjectId
$env:GCP_REGION = $Region
$env:GCS_RAW_BUCKET = "smart-eng-raw-$ProjectId"
$env:GCS_DELTA_BUCKET = "smart-eng-delta-$ProjectId"
$env:PUBSUB_MAX_ROWS = "5000"
$env:MLFLOW_TRACKING_URI = "http://localhost:5000"

$Root = Split-Path $PSScriptRoot -Parent
$Proj = Join-Path $Root "project"
Set-Location $Proj

function Get-Gcloud {
    $gc = "C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd"
    if (-not (Test-Path $gc)) {
        $gc = "C:\Program Files\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd"
    }
    return $gc
}

Write-Host "=== GCP Smart-Eng | project $ProjectId ===" -ForegroundColor Cyan

function Verify-Gcp {
    $gc = Get-Gcloud
    & $gc config set project $ProjectId | Out-Null
    Write-Host "Account:" (& $gc auth list --filter=status:ACTIVE --format="value(account)")
    Write-Host "Raw bucket:"
    & $gc storage ls "gs://$($env:GCS_RAW_BUCKET)/ashrae/" 2>&1 | Select-Object -First 3
    Write-Host "Delta gold:"
    & $gc storage ls "gs://$($env:GCS_DELTA_BUCKET)/gold/" 2>&1
    Write-Host "Pub/Sub topics:"
    & $gc pubsub topics list --format="value(name)"
}

if ($Step -eq "verify" -or $Step -eq "all") {
    Verify-Gcp
}

if ($Step -eq "ingest" -or $Step -eq "all") {
    Write-Host ""
    Write-Host "--- Pub/Sub ingest ---" -ForegroundColor Yellow
    $gc = Get-Gcloud
    & $gc pubsub subscriptions describe raw_consumption-demo --project=$ProjectId 2>$null
    if ($LASTEXITCODE -ne 0) {
        & $gc pubsub subscriptions create raw_consumption-demo --topic=raw_consumption --project=$ProjectId
    }
    python ..\cloud\producers\pubsub_consumption_producer.py --max-rows $env:PUBSUB_MAX_ROWS
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Start-Sleep -Seconds 2
    Write-Host "Sample messages:"
    & $gc pubsub subscriptions pull raw_consumption-demo --limit=3 --auto-ack --project=$ProjectId
}

if ($Step -eq "medallion" -or $Step -eq "all") {
    Write-Host ""
    Write-Host "--- Medallion batch ---" -ForegroundColor Yellow
    python ..\cloud\scripts\batch_medallion_gcs.py
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

if ($Step -eq "train" -or $Step -eq "all") {
    Write-Host ""
    Write-Host "--- ML pipeline ---" -ForegroundColor Yellow
    $env:PYTHONIOENCODING = "utf-8"
    pip install "mlflow==2.11.0" -q
    $mlflowUp = $false
    try {
        $r = Invoke-WebRequest -Uri "http://localhost:5000/health" -UseBasicParsing -TimeoutSec 3
        $mlflowUp = $r.StatusCode -eq 200
    } catch {
        $mlflowUp = $false
    }
    if (-not $mlflowUp) {
        Write-Host "Starting MLflow (docker compose)..." -ForegroundColor Yellow
        docker compose up -d mlflow
        Start-Sleep -Seconds 8
    }
    python ..\cloud\scripts\prepare_ml_data.py --max-buildings 50
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    python pipeline_2_ai\features\feature_engineering.py
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    python ..\cloud\workflow_cloud.py --provider gcp --step train
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

Write-Host ""
Write-Host "Done. Next: powershell ..\cloud\gcp\deploy_api.ps1" -ForegroundColor Green
