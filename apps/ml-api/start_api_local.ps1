# Run Smart-Eng FastAPI locally (LightGBM + IF + drift).
param(
    [int]$Port = 8000
)

$ErrorActionPreference = "Stop"
$ProjectRoot = $PSScriptRoot

function Stop-DockerContainerIfExists {
    param([string]$Name)
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "SilentlyContinue"
    docker version 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) {
        $ErrorActionPreference = $prev
        return
    }
    $id = docker ps -aq --filter "name=^/${Name}$" 2>$null
    if (-not $id) {
        $ErrorActionPreference = $prev
        return
    }
    docker stop $Name 2>&1 | Out-Null
    docker rm -f $Name 2>&1 | Out-Null
    $ErrorActionPreference = $prev
}
$Artifacts = Join-Path $ProjectRoot "pipeline_2_ai\artifacts\um6p"
$Serving = Join-Path $ProjectRoot "pipeline_2_ai\serving"

$model = Join-Path $Artifacts "um6p_lightgbm_campus.pkl"
if (-not (Test-Path $model)) {
    $model = Join-Path $Artifacts "um6p_best_campus.pkl"
}
if (-not (Test-Path $model)) {
    Write-Host "Missing UM6P model - run: python workflow.py --step um6p" -ForegroundColor Red
    exit 1
}

$anomaly = Join-Path $Artifacts "um6p_if_campus.pkl"
$drift = Join-Path $Artifacts "um6p_drift_baseline.json"
if (-not (Test-Path $drift)) {
    $drift = Join-Path $Serving "um6p_artifacts\um6p_drift_baseline.json"
}

Stop-DockerContainerIfExists -Name "smart-eng-api"

$conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
    Where-Object { $_.LocalAddress -notmatch '^\[?::1\]?$' } |
    Select-Object -First 1
if (-not $conn) {
    $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
        Select-Object -First 1
}
if ($conn) {
    $procId = $conn.OwningProcess | Select-Object -First 1
    $proc = Get-Process -Id $procId -ErrorAction SilentlyContinue
    if ($proc -and $proc.ProcessName -eq "python") {
        Write-Host "Stopping existing Python API on port $Port (PID $procId)..." -ForegroundColor Yellow
        Stop-Process -Id $procId -Force
        Start-Sleep -Seconds 2
    } else {
        Write-Host "Port $Port busy (PID $procId). Stop it first or use -Port 8001" -ForegroundColor Red
        exit 1
    }
}

$env:MODEL_KIND = "um6p"
$env:MODEL_NAME = "um6p-lightgbm-campus"
$env:MODEL_STAGE = "Production"
$env:UM6P_MODEL_PATH = $model
$env:UM6P_ANOMALY_PATH = $anomaly
$env:UM6P_DRIFT_BASELINE_PATH = $drift
$env:ANOMALY_MODEL_NAME = "um6p-anomaly-if"
$env:MLFLOW_TRACKING_URI = "http://localhost:5000"
$env:TELEMETRY_LOOP_ENABLED = "1"
$env:TELEMETRY_DATA_MODE = "replay"
$env:TELEMETRY_INTERVAL_SEC = "3"
$env:TELEMETRY_FORECAST_PARQUET = (Join-Path $Artifacts "um6p_features_sample.parquet")
$env:TELEMETRY_ANOMALY_PARQUET = (Join-Path $Artifacts "um6p_anomaly_sample.parquet")
$env:KAFKA_BOOTSTRAP = "localhost:9092"
$env:EMQX_HOST = "localhost"
$env:EMQX_PORT = "1883"

Set-Location $Serving
Write-Host "Starting local API: http://localhost:$Port/docs" -ForegroundColor Green
Write-Host ("Model file: {0}" -f $model)
python -m uvicorn main:app --host 0.0.0.0 --port $Port
