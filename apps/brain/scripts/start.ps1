# Start PFE Brain API
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    Write-Host "Run setup first: .\scripts\setup.ps1" -ForegroundColor Yellow
    exit 1
}

function Test-PortFree([int]$Port) {
    $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    return -not $conn
}

$Port = 8091
if (Test-Path (Join-Path $Root ".env")) {
    $envLine = Get-Content (Join-Path $Root ".env") | Where-Object { $_ -match '^API_PORT=' } | Select-Object -First 1
    if ($envLine -match 'API_PORT=(\d+)') { $Port = [int]$Matches[1] }
}

if (-not (Test-PortFree $Port)) {
    Write-Host "Port $Port is busy - trying 8094..." -ForegroundColor Yellow
    $Port = 8094
    if (-not (Test-PortFree $Port)) {
        Write-Host "Ports busy. Run: .\scripts\stop.ps1" -ForegroundColor Red
        exit 1
    }
}

Write-Host "Starting PFE Brain on http://localhost:$Port/" -ForegroundColor Green
Write-Host 'Press Ctrl+C to stop.'
& $Python -m uvicorn pfe_brain.api.main:create_app --factory --host 0.0.0.0 --port $Port
