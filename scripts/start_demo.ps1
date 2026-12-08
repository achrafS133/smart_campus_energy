# OMEGA jury demo — minimal stack + Command Center (~5 min)
# Usage:
#   powershell -File scripts/start_demo.ps1
#   powershell -File scripts/start_demo.ps1 -Replay
#   powershell -File scripts/start_demo.ps1 -LocalApi   # force local :8000 (required for Pipeline V2 online)
#   powershell -File scripts/demo_pipeline_v2.ps1       # after stack is up: /predict/online demo

param(
    [switch]$Replay,
    [switch]$LocalApi,
    [switch]$SkipFrontend
)

$ErrorActionPreference = "Continue"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$MlApi = Join-Path $RepoRoot "apps\ml-api"
$IotDocker = Join-Path $RepoRoot "apps\iot-edge\infra\docker"
$IotRoot = Join-Path $RepoRoot "apps\iot-edge"
$Frontend = Join-Path $RepoRoot "apps/command-center"
$Brain = Join-Path $RepoRoot "apps\brain"
$EnvLocal = Join-Path $Frontend ".env.local"

function Test-PortListen([int]$Port) {
    return [bool](Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
}

function Start-IfMissing {
    param([string]$Name, [scriptblock]$Start)
    if (& $Start) { return }
    Write-Host "[..] Starting $Name..." -ForegroundColor Yellow
    & $Start
}

Write-Host ""
Write-Host "=== CAMPUS OMEGA — Jury Demo ===" -ForegroundColor Cyan
Write-Host ""

# ML API target for Command Center
if ($LocalApi) {
    Set-Content -Path $EnvLocal -Encoding utf8 -Value "VITE_ML_API_URL=http://localhost:8000"
    Write-Host "[OK] Frontend -> local API :8000" -ForegroundColor Green
} elseif (-not (Test-Path $EnvLocal)) {
    Set-Content -Path $EnvLocal -Encoding utf8 -Value "VITE_ML_API_URL=https://smart-eng-api-dsutlwsmiq-ew.a.run.app"
    Write-Host "[OK] Frontend -> Cloud Run prod" -ForegroundColor Green
}

# 1 — ML API infra
Write-Host "[1/6] ML API Docker (Kafka, MLflow, Grafana, Prometheus)..." -ForegroundColor Yellow
Set-Location $MlApi
docker compose up -d zookeeper kafka kafka-ui mlflow prometheus grafana 2>&1 | Out-Null

# 2 — IoT infra (EMQX + Redis for MQTT)
Write-Host "[2/6] IoT Docker (EMQX, Redis)..." -ForegroundColor Yellow
Set-Location $IotDocker
docker compose up -d emqx redis 2>&1 | Out-Null

# 3 — Local FastAPI (needed for local mode + telemetry; harmless if cloud mode)
if ($LocalApi -or -not (Test-PortListen 8000)) {
    Write-Host "[3/6] FastAPI local (LightGBM)..." -ForegroundColor Yellow
    if (-not (Test-PortListen 8000)) {
        Start-Process powershell -ArgumentList @(
            "-NoExit", "-File", (Join-Path $MlApi "start_api_local.ps1")
        ) | Out-Null
        Start-Sleep -Seconds 12
    } else {
        Write-Host "  API already on :8000" -ForegroundColor DarkGray
    }
} else {
    Write-Host "[3/6] Skipping local API (Cloud Run mode, :8000 already up or not required)" -ForegroundColor DarkGray
}

# 4 — HorizonX live dashboard
Write-Host "[4/6] HorizonX MQTT dashboard :8888..." -ForegroundColor Yellow
if (-not (Test-PortListen 8888)) {
    Start-Process powershell -ArgumentList @(
        "-NoExit", "-Command",
        "Set-Location '$IotRoot'; python scripts/mqtt_live_dashboard.py"
    ) | Out-Null
    Start-Sleep -Seconds 5
}

# 5 — PFE Brain
Write-Host "[5/6] PFE Brain :8091..." -ForegroundColor Yellow
if (-not (Test-PortListen 8091)) {
    Start-Process powershell -ArgumentList @(
        "-NoExit", "-File", (Join-Path $Brain "scripts\start.ps1")
    ) | Out-Null
    Start-Sleep -Seconds 6
}

# 6 — Frontend
if (-not $SkipFrontend) {
    Write-Host "[6/6] Frontend Vite (Command Center)..." -ForegroundColor Yellow
    if (-not (Test-PortListen 5173) -and -not (Test-PortListen 5174)) {
        Start-Process powershell -ArgumentList @(
            "-NoExit", "-Command",
            "Set-Location '$Frontend'; npm run dev"
        ) | Out-Null
        Start-Sleep -Seconds 8
    }
}

# Health checks
Write-Host ""
Write-Host "=== Health ===" -ForegroundColor Cyan
$checks = @(
    @{ N = "API"; U = "http://localhost:8000/health" },
    @{ N = "Cloud Run"; U = "https://smart-eng-api-dsutlwsmiq-ew.a.run.app/health" },
    @{ N = "HorizonX"; U = "http://127.0.0.1:8888/health" },
    @{ N = "Brain"; U = "http://localhost:8091/health" },
    @{ N = "Grafana"; U = "http://localhost:3000/login" }
)
foreach ($c in $checks) {
    try {
        $null = Invoke-WebRequest $c.U -UseBasicParsing -TimeoutSec 6
        Write-Host "  [OK] $($c.N)" -ForegroundColor Green
    } catch {
        Write-Host "  [--] $($c.N)" -ForegroundColor DarkYellow
    }
}

$fePort = if (Test-PortListen 5173) { 5173 } elseif (Test-PortListen 5174) { 5174 } else { 5173 }
$ccUrl = "http://localhost:$fePort/command-center"

if ($Replay) {
    Write-Host ""
    Write-Host "[..] MQTT replay (1 day UM6P)..." -ForegroundColor Yellow
    Set-Location $IotRoot
    powershell -NoProfile -File (Join-Path $IotRoot "scripts\demo_one_day_um6p.ps1")
}

Write-Host ""
Write-Host "=== Demo URLs ===" -ForegroundColor Green
Write-Host "  Command Center  $ccUrl"
Write-Host "  HorizonX        http://localhost:8888/dashboard.html"
Write-Host "  Swagger local   http://localhost:8000/docs"
Write-Host "  Swagger prod    https://smart-eng-api-dsutlwsmiq-ew.a.run.app/docs"
Write-Host "  Grafana         http://localhost:3000  (admin / smarteng123)"
Write-Host "  Brain           http://localhost:8091/"
Write-Host ""
if ($LocalApi) {
    Write-Host "  Pipeline V2     http://localhost:8000/docs  (tag: Pipeline V2)" -ForegroundColor Cyan
    Write-Host "    GET  /pipeline/v2/status"
    Write-Host "    POST /predict/online   (needs telemetry or -Seed)"
    Write-Host "    Demo: powershell -File scripts/demo_pipeline_v2.ps1 -Seed"
} else {
    Write-Host "  Pipeline V2     use -LocalApi for /predict/online (local cache + telemetry)" -ForegroundColor DarkYellow
}
Write-Host ""
Write-Host "  Replay MQTT:    powershell -File scripts/start_demo.ps1 -Replay -LocalApi"
Write-Host ""

Start-Process $ccUrl | Out-Null
Write-Host "Opened Command Center in browser." -ForegroundColor Cyan
