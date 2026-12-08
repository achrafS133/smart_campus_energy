# Pipeline V2 jury demo - contract -> online features -> predict without feature body
# Usage:
#   powershell -File scripts/demo_pipeline_v2.ps1
#   powershell -File scripts/demo_pipeline_v2.ps1 -ApiBase http://localhost:8000 -WaitSeconds 30
#   powershell -File scripts/demo_pipeline_v2.ps1 -Seed   # force fresh cache (empty or stale)

param(
    [string]$ApiBase = "http://localhost:8000",
    [int]$WaitSeconds = 45,
    [switch]$Seed
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$GoldManifest = Join-Path $RepoRoot "apps\ml-api\pipeline_2_ai\artifacts\um6p\gold\um6p_gold_manifest.json"

function Write-Step([string]$Msg) {
    Write-Host ""
    Write-Host ">> $Msg" -ForegroundColor Cyan
}

function Write-Ok([string]$Msg) { Write-Host "  [OK] $Msg" -ForegroundColor Green }
function Write-Warn([string]$Msg) { Write-Host "  [--] $Msg" -ForegroundColor DarkYellow }
function Write-Fail([string]$Msg) { Write-Host "  [FAIL] $Msg" -ForegroundColor Red }

function Get-SampleFeatures {
    return @{
        hour_sin = 0.5; hour_cos = 0.866; dow_sin = 0.782; dow_cos = 0.623
        month_sin = -0.5; month_cos = -0.866; doy_sin = 0.3; doy_cos = 0.95
        is_weekend = 0; is_break = 0
        load_lag_1h = 240.0; load_lag_24h = 235.0; load_lag_168h = 230.0
        rolling_mean_24h = 238.0; rolling_std_24h = 10.0; rolling_mean_168h = 236.0
        temperature_c = 24.0; relative_humidity_pct = 40.0; temp_x_hour = 336.0
        HDD = 0.0; CDD = 6.0; temp_x_humidity = 960.0; wind_speed = 3.5
    }
}

function Test-OnlineFeaturesFresh($Status) {
    if ($null -eq $Status.online_features) { return $false }
    if ($Status.online_features.stale -eq $true) { return $false }
    return $true
}

function Seed-OnlineFeatures {
    Write-Warn "Seeding online cache via POST /features/online"
    $body = @{ features = (Get-SampleFeatures); source = "demo_pipeline_v2" } | ConvertTo-Json -Depth 5
    Invoke-RestMethod -Uri "$ApiBase/features/online" -Method Post -Body $body -ContentType "application/json" -TimeoutSec 10 | Out-Null
    Write-Ok "cache seeded (fresh features for /predict/online)"
}

Write-Host ""
Write-Host "=== CAMPUS OMEGA - Pipeline V2 Demo ===" -ForegroundColor Cyan
Write-Host "API: $ApiBase"

Write-Step "1/5 - API health"
try {
    $health = Invoke-RestMethod -Uri "$ApiBase/health" -TimeoutSec 10
    Write-Ok "status=$($health.status) model_loaded=$($health.model_loaded) kind=$($health.model_kind)"
    if ($health.model_kind -ne "um6p") {
        Write-Warn "predict/online requires MODEL_KIND=um6p (local API recommended)"
    }
} catch {
    Write-Fail $_.Exception.Message
    Write-Host "Start local API: cd apps\ml-api ; .\start_api_local.ps1" -ForegroundColor Yellow
    exit 1
}

Write-Step "2/5 - Gold manifest (local contract)"
if (Test-Path $GoldManifest) {
    $manifest = Get-Content $GoldManifest -Raw | ConvertFrom-Json
    Write-Ok "contract=$($manifest.version) rows=$($manifest.row_count) built=$($manifest.built_at)"
} else {
    Write-Warn "Gold manifest missing - run: cd apps\ml-api ; python workflow.py --step gold-um6p"
}

Write-Step "3/5 - Pipeline V2 status"
$status = Invoke-RestMethod -Uri "$ApiBase/pipeline/v2/status" -TimeoutSec 10
Write-Ok "pipeline=$($status.pipeline) contract=$($status.feature_contract_version)"
Write-Ok "telemetry_loop=$($status.telemetry_loop) upserts=$($status.upsert_count)"

Write-Step "4/5 - Wait for online features (telemetry -> cache)"
$ready = $false
$deadline = (Get-Date).AddSeconds($WaitSeconds)
while ((Get-Date) -lt $deadline) {
    $status = Invoke-RestMethod -Uri "$ApiBase/pipeline/v2/status" -TimeoutSec 10
    if (Test-OnlineFeaturesFresh $status) {
        $age = $status.online_features.age_seconds
        Write-Ok "online cache ready (age=${age}s, source=$($status.online_features.source))"
        $ready = $true
        break
    }
    if ($null -ne $status.online_features) {
        Write-Host "  stale cache (age=$($status.online_features.age_seconds)s), waiting for telemetry..." -ForegroundColor DarkGray
    } else {
        Write-Host "  waiting..." -ForegroundColor DarkGray
    }
    Start-Sleep -Seconds 3
}

if ($Seed -and -not $ready) {
    Seed-OnlineFeatures
    $ready = $true
} elseif ($Seed -and $ready) {
    # -Seed always refreshes so a previous session cannot break step 5/5
    Seed-OnlineFeatures
}

if (-not $ready) {
    Write-Fail "No online features after ${WaitSeconds}s"
    Write-Host "Retry with: powershell -File scripts/demo_pipeline_v2.ps1 -Seed" -ForegroundColor Yellow
    Write-Host "Or start demo with replay: powershell -File scripts/start_demo.ps1 -Replay -LocalApi" -ForegroundColor Yellow
    exit 1
}

Write-Step "5/5 - POST /predict/online (no feature body)"
try {
    $pred = Invoke-RestMethod -Uri "$ApiBase/predict/online" -Method Post -TimeoutSec 15
    Write-Ok "predicted_kwh=$($pred.predicted_kwh) building_id=$($pred.building_id)"
} catch {
    Write-Fail $_.Exception.Message
    exit 1
}

Write-Step "Prometheus metrics (Pipeline V2)"
try {
    $metrics = (Invoke-WebRequest "$ApiBase/metrics" -UseBasicParsing -TimeoutSec 10).Content
    foreach ($name in @("predict_from_online_total", "online_feature_age_seconds", "pipeline_v2_stage")) {
        if ($metrics -match $name) { Write-Ok $name } else { Write-Warn "missing $name" }
    }
} catch {
    Write-Warn "metrics endpoint unavailable"
}

Write-Host ""
Write-Host "=== 5/5 Steps Passed - Pipeline V2 demo complete ===" -ForegroundColor Green
Write-Host "  Swagger tag: Pipeline V2 -> $ApiBase/docs"
Write-Host "  Gates check: cd apps\ml-api ; python workflow.py --step pipeline-v2-check"
Write-Host ""
