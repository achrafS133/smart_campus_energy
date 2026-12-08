# Start local Smart-Eng stack (UM6P API + MLflow + Grafana + Prometheus + Kafka)
param(
    [switch]$SkipKafka,
    [switch]$RebuildApi
)

$ErrorActionPreference = "Stop"
$ProjectRoot = $PSScriptRoot
Set-Location $ProjectRoot

function Stop-DockerContainerIfExists {
    param([string]$Name)
    $id = docker ps -aq --filter "name=^/${Name}$" 2>$null
    if (-not $id) { return }
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "SilentlyContinue"
    docker stop $Name 2>&1 | Out-Null
    docker rm -f $Name 2>&1 | Out-Null
    $ErrorActionPreference = $prev
}

$Artifacts = Join-Path $ProjectRoot "pipeline_2_ai\artifacts\um6p\um6p_lightgbm_campus.pkl"
if (-not (Test-Path $Artifacts)) {
    $Artifacts = Join-Path $ProjectRoot "pipeline_2_ai\artifacts\um6p\um6p_best_campus.pkl"
}
if (-not (Test-Path $Artifacts)) {
    Write-Host "UM6P LightGBM model not found - training first..." -ForegroundColor Yellow
    python workflow.py --step um6p
    if ($LASTEXITCODE -ne 0) { throw "Training failed (workflow.py --step um6p)" }
}

function Remove-StaleContainer {
    param([string]$Name)
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "SilentlyContinue"
    $status = docker ps -a --filter "name=^/${Name}$" --format "{{.Status}}" 2>$null
    if ($status -match "^Exited") {
        Write-Host "Removing stale container: $Name" -ForegroundColor Yellow
        docker rm -f $Name 2>&1 | Out-Null
    }
    $ErrorActionPreference = $prev
}

foreach ($name in @("prometheus", "grafana", "smart-eng-api", "kafka-ui", "kafka", "zookeeper", "mlflow")) {
    Remove-StaleContainer -Name $name
}

# Never use Docker API until image is rebuilt with lightgbm.
Stop-DockerContainerIfExists -Name "smart-eng-api"

if ($RebuildApi) {
    Write-Host "Rebuilding API image..." -ForegroundColor Cyan
    docker compose build api
} else {
    Write-Host "Starting stack (UM6P model mounted via volume - no heavy rebuild)..." -ForegroundColor Cyan
}

$services = @("zookeeper", "kafka", "kafka-ui", "mlflow", "prometheus", "grafana")
if ($SkipKafka) {
    $services = @("mlflow", "prometheus", "grafana")
}

docker compose up -d @services

# Prometheus depends_on api — compose may restart Docker API; prefer local LightGBM.
Stop-DockerContainerIfExists -Name "smart-eng-api"

Write-Host "Starting local FastAPI (LightGBM)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList @(
    "-NoExit", "-File", (Join-Path $ProjectRoot "start_api_local.ps1")
) | Out-Null
Start-Sleep -Seconds 10

Start-Sleep -Seconds 8

Write-Host ""
Write-Host "=== Smart-Eng local stack (UM6P) ===" -ForegroundColor Green
Write-Host "API Swagger: http://localhost:8000/docs"
Write-Host "API Health:  http://localhost:8000/health?validate=true"
Write-Host "MLflow:      http://localhost:5000"
Write-Host "Kafka UI:    http://localhost:8080"
Write-Host "Grafana:     http://localhost:3000  (admin / smarteng123)"
Write-Host "Prometheus:  http://localhost:9090"
Write-Host ""
Write-Host "Workflow:"
Write-Host "  python workflow.py --step dev-check     # lint + tests (pre-MR)"
Write-Host "  python workflow.py --step register-um6p # MLflow Production"
Write-Host ""

try {
    $health = Invoke-RestMethod "http://localhost:8000/health" -TimeoutSec 10
    $info = Invoke-RestMethod "http://localhost:8000/model-info" -TimeoutSec 10
    Write-Host ("API: {0} | model: {1} | loaded: {2}" -f $health.status, $info.name, $health.model_loaded) -ForegroundColor Cyan
} catch {
    Write-Host "API not ready yet - wait 10s and retry /health" -ForegroundColor Yellow
}
