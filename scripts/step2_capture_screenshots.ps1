# Step 2 - Capture screenshots for memoire / presentation
# Usage: powershell -File scripts/step2_capture_screenshots.ps1

$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

Write-Host ""
Write-Host "=== Step 2 - Screenshots ===" -ForegroundColor Cyan
Write-Host ""

# Ensure IoT dashboard has fresh data (optional quick replay)
$health = $null
try { $health = Invoke-RestMethod "http://127.0.0.1:8888/health" -TimeoutSec 3 } catch {}
if (-not $health -or $health.total_messages -lt 100) {
  Write-Host "[..] Running short IoT replay for HorizonX..." -ForegroundColor Yellow
  Set-Location (Join-Path $Root "apps\iot-edge")
  powershell -NoProfile -File scripts\demo_one_day_um6p.ps1
  Set-Location $Root
}

Write-Host "[..] Capturing screenshots (Playwright)..." -ForegroundColor Yellow
python scripts/capture_rapport_screenshots.py
$code = $LASTEXITCODE

Write-Host ""
if ($code -eq 0) {
  Write-Host "Screenshots saved to: assets/screenshots/" -ForegroundColor Green
  Get-ChildItem (Join-Path $Root "assets\screenshots\*.png") | ForEach-Object {
    $sizeKb = [math]::Round($_.Length / 1024)
    Write-Host ("  - {0} ({1} KB)" -f $_.Name, $sizeKb)
  }
  Write-Host ""
  Write-Host "Step 2 done. Use these in rapport_avancement.tex and soutenance slides." -ForegroundColor Green
  Write-Host "Say next for Step 3 (memoire outline)." -ForegroundColor Green
} else {
  Write-Host "Capture had errors. Install Playwright if needed:" -ForegroundColor Yellow
  Write-Host '  pip install playwright; playwright install chromium'
}

exit $code
