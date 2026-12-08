# End-to-end smoke test for the OMEGA / Smart-Eng local stack.
$ErrorActionPreference = "Continue"
$failed = 0

function Test-Endpoint {
    param([string]$Name, [string]$Url, [int[]]$Ok = @(200))
    try {
        $r = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 10
        if ($Ok -contains $r.StatusCode) {
            Write-Host "[OK] $Name ($($r.StatusCode))" -ForegroundColor Green
            return $true
        }
        Write-Host "[FAIL] $Name expected $($Ok -join '|') got $($r.StatusCode)" -ForegroundColor Red
        return $false
    } catch {
        Write-Host "[FAIL] $Name - $($_.Exception.Message)" -ForegroundColor Red
        return $false
    }
}

function Test-Json {
    param([string]$Name, [string]$Url, [scriptblock]$Assert)
    try {
        $j = Invoke-RestMethod -Uri $Url -TimeoutSec 10
        if (& $Assert $j) {
            Write-Host "[OK] $Name" -ForegroundColor Green
            return $true
        }
        Write-Host "[FAIL] $Name assertion" -ForegroundColor Red
        return $false
    } catch {
        Write-Host "[FAIL] $Name - $($_.Exception.Message)" -ForegroundColor Red
        return $false
    }
}

Write-Host "`n=== OMEGA Stack Smoke Test ===" -ForegroundColor Cyan

if (-not (Test-Json "API health" "http://localhost:8000/health" { $args[0].status -eq "healthy" -and $args[0].model_loaded })) { $failed++ }
if (-not (Test-Json "Telemetry loop" "http://localhost:8000/telemetry/status" { $args[0].running -eq $true -and $args[0].ticks -gt 0 })) { $failed++ }

$predict = @{
    building_id = 1
    features    = @{
        hour_sin = 0.5; hour_cos = 0.866; dow_sin = 0.782; dow_cos = 0.623
        month_sin = -0.5; month_cos = -0.866; doy_sin = 0.3; doy_cos = 0.95
        is_weekend = 0; is_break = 0
        load_lag_1h = 240.0; load_lag_24h = 235.0; load_lag_168h = 230.0
        rolling_mean_24h = 238.0; rolling_std_24h = 10.0; rolling_mean_168h = 236.0
        temperature_c = 24.0; relative_humidity_pct = 40.0; temp_x_hour = 336.0
        HDD = 0.0; CDD = 6.0; temp_x_humidity = 960.0; wind_speed = 3.5
    }
} | ConvertTo-Json -Depth 5 -Compress
try {
    $p = Invoke-RestMethod -Uri "http://localhost:8000/predict" -Method Post -Body $predict -ContentType "application/json" -TimeoutSec 10
    if ($p.predicted_kwh -gt 0) { Write-Host "[OK] POST /predict ($($p.predicted_kwh) kW)" -ForegroundColor Green } else { $failed++; Write-Host "[FAIL] predict" -ForegroundColor Red }
} catch { $failed++; Write-Host "[FAIL] POST /predict - $($_.Exception.Message)" -ForegroundColor Red }

$metrics = (Invoke-WebRequest "http://localhost:8000/metrics" -UseBasicParsing -TimeoutSec 10).Content
if ($metrics -match "predictions_total") { Write-Host "[OK] Prometheus metrics exposed" -ForegroundColor Green } else { $failed++; Write-Host "[FAIL] metrics missing predictions_total" -ForegroundColor Red }

if (-not (Test-Endpoint "MLflow" "http://localhost:5000")) { $failed++ }
if (-not (Test-Endpoint "Grafana" "http://localhost:3000/login")) { $failed++ }
if (-not (Test-Endpoint "Prometheus" "http://localhost:9090/-/healthy")) { $failed++ }
if (-not (Test-Endpoint "Kafka UI" "http://localhost:8080")) { $failed++ }
if (-not (Test-Endpoint "Frontend" "http://localhost:5173")) { $failed++ }
if (-not (Test-Endpoint "PFE Brain" "http://localhost:8091/health")) { $failed++ }
if (-not (Test-Endpoint "HorizonX" "http://localhost:8888/health")) { $failed++ }

try {
    $prom = Invoke-RestMethod "http://localhost:9090/api/v1/query?query=predictions_total" -TimeoutSec 10
    $val = [double]$prom.data.result[0].value[1]
    if ($val -gt 0) { Write-Host "[OK] Prometheus scraped predictions_total=$val" -ForegroundColor Green }
    else { $failed++; Write-Host "[FAIL] predictions_total is 0 in Prometheus" -ForegroundColor Red }
} catch { $failed++; Write-Host "[FAIL] Prometheus query - $($_.Exception.Message)" -ForegroundColor Red }

Write-Host ""
if ($failed -eq 0) {
    Write-Host "ALL SMOKE TESTS PASSED" -ForegroundColor Green
    exit 0
}
Write-Host "$failed SMOKE TEST(S) FAILED" -ForegroundColor Red
exit 1
