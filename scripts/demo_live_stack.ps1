# Step 1 - Verify / start live demo stack (soutenance)
# Usage: powershell -File scripts/demo_live_stack.ps1
#        powershell -File scripts/demo_live_stack.ps1 -Replay

param([switch]$Replay)

$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$IotRoot = Join-Path $Root "apps\iot-edge"

Write-Host ""
Write-Host "=== Smart Campus Energy - Demo Stack (Step 1) ===" -ForegroundColor Cyan
Write-Host ""

function Test-Url($name, $url) {
  try {
    $null = Invoke-WebRequest $url -UseBasicParsing -TimeoutSec 5
    Write-Host "  [OK]  $name" -ForegroundColor Green
    return $true
  } catch {
    Write-Host "  [FAIL] $name - $($_.Exception.Message)" -ForegroundColor Red
    return $false
  }
}

$emqx = docker ps --format "{{.Names}}" 2>$null | Select-String "emqx"
if (-not $emqx) {
  Write-Host "[..] Starting EMQX..." -ForegroundColor Yellow
  docker start docker-emqx-1 2>$null | Out-Null
  Start-Sleep -Seconds 3
}

$dash = netstat -ano 2>$null | Select-String ":8888.*LISTENING"
if (-not $dash) {
  Write-Host "[..] Starting HorizonX dashboard on :8888..." -ForegroundColor Yellow
  Start-Process powershell -ArgumentList "-NoProfile -Command Set-Location '$IotRoot'; python scripts/mqtt_live_dashboard.py" -WindowStyle Minimized
  Start-Sleep -Seconds 4
}

Write-Host "Services:" -ForegroundColor Cyan
$ok = $true
if (-not (Test-Url "Portal Next.js http://localhost:3000" "http://localhost:3000/")) { $ok = $false }
if (-not (Test-Url "Chatbot http://localhost:8091" "http://localhost:8091/")) { $ok = $false }
if (-not (Test-Url "HorizonX http://localhost:8888/dashboard.html" "http://127.0.0.1:8888/dashboard.html")) { $ok = $false }
if (-not (Test-Url "FastAPI http://localhost:8000/docs" "http://localhost:8000/docs")) { $ok = $false }

try {
  $h = Invoke-RestMethod "http://127.0.0.1:8888/health" -TimeoutSec 5
  $color = if ($h.mqtt_ready) { "Green" } else { "Yellow" }
  Write-Host "  [MQTT] ready=$($h.mqtt_ready) messages=$($h.total_messages) rooms=$($h.active_rooms)" -ForegroundColor $color
} catch {
  Write-Host "  [MQTT] health unavailable" -ForegroundColor Yellow
}

if ($Replay) {
  Write-Host ""
  Write-Host "[..] Launching 1-day UM6P replay (~1 min)..." -ForegroundColor Yellow
  Set-Location $IotRoot
  powershell -NoProfile -File scripts\demo_one_day_um6p.ps1
}

Write-Host ""
Write-Host "=== Demo script (5-8 min) ===" -ForegroundColor Cyan
Write-Host "  1. Portal   -> http://localhost:3000"
Write-Host "  2. HorizonX -> http://localhost:8888/dashboard.html"
Write-Host "  3. Chatbot  -> http://localhost:8091"
Write-Host "  4. API      -> http://localhost:8000/docs (optional)"
Write-Host ""
Write-Host "  Replay IoT: powershell -File scripts/demo_live_stack.ps1 -Replay"

if (-not $ok) {
  Write-Host ""
  Write-Host "Some services are down. Start them, then re-run this script." -ForegroundColor Yellow
  exit 1
}

Write-Host ""
Write-Host "Step 1 stack OK." -ForegroundColor Green
