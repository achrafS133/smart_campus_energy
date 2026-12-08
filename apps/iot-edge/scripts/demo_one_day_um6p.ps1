# UM6P digital twin - replay one representative campus day (24 hourly steps).
# Usage (from smart-campus-iot root):
#   powershell -File scripts/demo_one_day_um6p.ps1

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

Write-Host "=== UM6P Benguerir - 1-day digital twin demo ===" -ForegroundColor Cyan
Write-Host 'Campus: GU + School of Science + School of Engineering - 22 rooms'
Write-Host "Simulated week: 2024-11-15 -> 7 days (academic year 2024-2025)"
Write-Host ""

# Fetch Benguerir weather for demo day (Open-Meteo, no API key)
Write-Host "[1/3] Fetching Benguerir weather..."
python scripts/fetch_benguerir_weather.py --start 2024-11-15 --end 2024-11-21 `
  --output data/weather_benguerir.csv

$leak = "C:\Users\MSI\Desktop\PFE_IDEA\data\kaggle_kernel_output\leak.feather"
if (-not (Test-Path $leak)) {
    $leak = "C:\Users\MSI\Desktop\PFE_IDEA\data\leak.feather"
}
if (-not (Test-Path $leak)) {
    Write-Warning "leak.feather not found - set ASHRAE_LEAK_PATH manually"
}

Write-Host "[2/3] Environment"
$env:SIM_MODE = "ashrae"
$env:SIM_START_DATE = "2024-11-15"
$env:SIM_MAX_STEPS = "24"
$env:SIM_INTERVAL = "2.0"
$env:BENGUERIR_WEATHER_PATH = (Join-Path $Root "data\weather_benguerir.csv")
$env:EMQX_HOST = "localhost"
if (Test-Path $leak) { $env:ASHRAE_LEAK_PATH = $leak }

Write-Host "  SIM_START_DATE=$env:SIM_START_DATE"
Write-Host "  SIM_MAX_STEPS=$env:SIM_MAX_STEPS"
Write-Host "  BENGUERIR_WEATHER_PATH=$env:BENGUERIR_WEATHER_PATH"
Write-Host ""

Write-Host "[3/3] Starting edge gateway replay - Ctrl+C to stop"
python -m src.ingestion.edge_gateway_sim
