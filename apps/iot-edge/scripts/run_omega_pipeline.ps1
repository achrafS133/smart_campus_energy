# OMEGA OS V2 — ENTSO-E + Medallion + Feast pipeline
# Usage:
#   powershell -File scripts/run_omega_pipeline.ps1 -EntsoeOnce
# Requires: ENTSOE_API_KEY in .env, Kafka + MinIO + Redis up

param(
    [switch]$EntsoeOnce,
    [switch]$SkipFeast,
    [switch]$SkipMedallion
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

if (Test-Path (Join-Path $Root ".env")) {
    Get-Content (Join-Path $Root ".env") | ForEach-Object {
        if ($_ -match '^\s*([^#=]+)=(.*)$') {
            [System.Environment]::SetEnvironmentVariable($Matches[1].Trim(), $Matches[2].Trim(), "Process")
        }
    }
}

Write-Host "=== OMEGA OS Pipeline ===" -ForegroundColor Cyan

# Windows: local PySpark is unreliable — use lite medallion (Kafka -> Parquet)
if (-not $env:ENTSOE_MEDALLION_MODE) {
    $env:ENTSOE_MEDALLION_MODE = "lite"
}
Write-Host "Medallion mode: $env:ENTSOE_MEDALLION_MODE" -ForegroundColor DarkGray

# Ensure Kafka topic exists (Smart-Eng or IoT stack)
$topic = $env:ENTSOE_KAFKA_TOPIC
if (-not $topic) { $topic = "entsoe.actual_load.raw" }

Write-Host "[1] Kafka topic: $topic" -ForegroundColor Yellow
$dockerOk = $false
try {
    & docker info 2>&1 | Out-Null
    if ($LASTEXITCODE -eq 0) { $dockerOk = $true }
} catch {
    $dockerOk = $false
}

if ($dockerOk) {
    & docker exec kafka kafka-topics --bootstrap-server localhost:9092 `
        --create --if-not-exists --topic $topic --partitions 1 --replication-factor 1 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "  Topic create skipped (kafka container may still be starting)" -ForegroundColor DarkYellow
    }
} else {
    Write-Host "  Docker offline - skip topic create (start Docker + kafka first)" -ForegroundColor DarkYellow
}

$pythonArgs = @("-m", "src.processing.medallion_orchestrator")
if ($EntsoeOnce) { $pythonArgs += "--entsoe-once" }
if ($SkipFeast) { $pythonArgs += "--skip-feast" }
if ($SkipMedallion) { $pythonArgs += "--skip-medallion" }

Write-Host "[2] Medallion + Feast..." -ForegroundColor Yellow
& python @pythonArgs
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host ""
Write-Host "OMEGA pipeline complete." -ForegroundColor Green
Write-Host "  ENTSO-E metrics : http://localhost:9108/metrics"
Write-Host "  Worker (daemon) : python -m src.ingestion.entsoe_worker"
