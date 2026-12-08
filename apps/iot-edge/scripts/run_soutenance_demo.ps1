# Full soutenance demo: dashboard server + 1-day UM6P replay
# Usage: powershell -File scripts/run_soutenance_demo.ps1

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

Write-Host "=== UM6P Soutenance Demo ===" -ForegroundColor Cyan

Write-Host "[1/4] Starting EMQX..."
docker start docker-emqx-1 2>$null | Out-Null
Start-Sleep -Seconds 2

Write-Host "[2/4] Starting dashboard bridge on http://localhost:8888 ..."
$dashJob = Start-Job -ScriptBlock {
    Set-Location $using:Root
    python scripts/mqtt_live_dashboard.py
}

Start-Sleep -Seconds 3
try {
    $health = Invoke-RestMethod "http://127.0.0.1:8888/health" -TimeoutSec 5
    Write-Host "  Dashboard OK (mqtt_ready=$($health.mqtt_ready))"
} catch {
    Write-Host "  WARNING: dashboard not ready yet - open http://localhost:8888/dashboard.html manually"
}

Write-Host "[3/4] OPEN IN BROWSER: http://localhost:8888/dashboard.html"
Write-Host "[4/4] Running 1-day replay in 5 seconds..."
Start-Sleep -Seconds 5

powershell -NoProfile -File (Join-Path $Root "scripts\demo_one_day_um6p.ps1")

Write-Host ""
Write-Host "Demo finished. Dashboard still running in background job."
Write-Host "Stop with: Stop-Job -Id $($dashJob.Id); Remove-Job -Id $($dashJob.Id)"
