# CAMPUS Ω — démarre chaque service dans sa propre fenêtre PowerShell
# Usage: powershell -File scripts/start_jury_separate_windows.ps1

$ErrorActionPreference = "Continue"
$Repo = Split-Path -Parent $PSScriptRoot
$MlApi = Join-Path $Repo "apps\ml-api"
$IotDocker = Join-Path $Repo "apps\iot-edge\infra\docker"
$IotRoot = Join-Path $Repo "apps\iot-edge"
$Brain = Join-Path $Repo "apps\brain"
$Frontend = Join-Path $Repo "apps\command-center"

function Open-Window {
    param([string]$Title, [string]$Command)
    Write-Host "[+] Fenêtre: $Title" -ForegroundColor Green
    Start-Process powershell -ArgumentList @(
        "-NoExit",
        "-Command",
        "`$Host.UI.RawUI.WindowTitle = '$Title'; $Command"
    ) | Out-Null
}

Write-Host ""
Write-Host "=== CAMPUS OMEGA — fenetres separees ===" -ForegroundColor Cyan
Write-Host ""

# Docker ML (Kafka, MLflow, Grafana, API container :8000)
Open-Window "CAMPUS-Omega | Docker ML" @"
Set-Location '$MlApi'
Write-Host 'Demarrage stack ML (Kafka, MLflow, Grafana, API :8000)...' -ForegroundColor Cyan
docker compose up -d
docker compose ps
Write-Host ''
Write-Host 'URLs: :8000/docs  :5000  :3000  :8080' -ForegroundColor Green
Write-Host 'Arreter: docker compose down' -ForegroundColor DarkGray
"@

Start-Sleep -Seconds 8

# MLflow :5000 — fenêtre dédiée + navigateur
Open-Window "CAMPUS-Omega | MLflow :5000" @"
Set-Location '$MlApi'
Write-Host 'MLflow UI -> http://localhost:5000' -ForegroundColor Green
Write-Host 'Experiences: UM6P-Campus-Energy · modeles um6p-lightgbm-campus' -ForegroundColor Cyan
Start-Sleep -Seconds 2
Start-Process 'http://localhost:5000'
Write-Host 'Logs MLflow (Ctrl+C pour quitter les logs, conteneur reste actif):' -ForegroundColor DarkGray
docker logs -f mlflow
"@

Start-Sleep -Seconds 1

# Grafana :3000 — fenêtre dédiée + navigateur
Open-Window "CAMPUS-Omega | Grafana :3000" @"
Set-Location '$MlApi'
Write-Host 'Grafana -> http://localhost:3000' -ForegroundColor Green
Write-Host 'Login: admin / smarteng123' -ForegroundColor Yellow
Start-Sleep -Seconds 2
Start-Process 'http://localhost:3000'
Write-Host 'Logs Grafana (Ctrl+C pour quitter les logs, conteneur reste actif):' -ForegroundColor DarkGray
docker logs -f grafana
"@

Start-Sleep -Seconds 1

# FastAPI :8000 — logs conteneur (Swagger)
Open-Window "CAMPUS-Omega | FastAPI :8000" @"
Set-Location '$MlApi'
Write-Host 'Swagger -> http://localhost:8000/docs' -ForegroundColor Green
Start-Sleep -Seconds 2
Start-Process 'http://localhost:8000/docs'
docker logs -f smart-eng-api
"@

Start-Sleep -Seconds 2
Open-Window "CAMPUS-Omega | Docker IoT" @"
Set-Location '$IotDocker'
Write-Host 'Demarrage EMQX + Redis...' -ForegroundColor Cyan
docker compose up -d
docker compose ps
Write-Host 'EMQX dashboard: http://localhost:18083' -ForegroundColor Green
"@

Start-Sleep -Seconds 2

# Brain :8091
Open-Window "CAMPUS-Omega | Brain :8091" @"
Set-Location '$Brain'
& '$Brain\scripts\start.ps1'
"@

Start-Sleep -Seconds 2

# Command Center :5173
Set-Content -Path (Join-Path $Frontend ".env.local") -Encoding utf8 -Value "VITE_ML_API_URL=http://localhost:8000"
Open-Window "CAMPUS-Omega | Command Center :5173" @"
Set-Location '$Frontend'
Write-Host 'npm run dev...' -ForegroundColor Cyan
npm run dev
"@

Start-Sleep -Seconds 2

# HorizonX MQTT dashboard :8888 (optionnel)
Open-Window "CAMPUS-Omega | HorizonX :8888" @"
Set-Location '$IotRoot'
Write-Host 'Dashboard MQTT live...' -ForegroundColor Cyan
python scripts/mqtt_live_dashboard.py
"@

Write-Host ""
Write-Host "Fenetres ouvertes. Attends ~30 sec puis teste:" -ForegroundColor Yellow
Write-Host "  http://localhost:5000   (MLflow)"
Write-Host "  http://localhost:3000   (Grafana admin/smarteng123)"
Write-Host "  http://localhost:8000/docs"
Write-Host "  http://localhost:8091/health"
Write-Host "  http://localhost:5173/command-center"
Write-Host ""
