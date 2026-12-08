# Validates Power BI files without manual Desktop trial-and-error.
# Usage:
#   powershell -File scripts/validate_powerbi.ps1           # both CLEAN.pbix + PBIP
#   powershell -File scripts/validate_powerbi.ps1 -PbipOnly
#   powershell -File scripts/validate_powerbi.ps1 -CleanOnly

param(
    [switch]$PbipOnly,
    [switch]$CleanOnly
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$PbiTools = Join-Path $Root "tools\pbi-tools\pbi-tools.exe"
$CleanPbix = Join-Path $Root "campus_energy_CLEAN.pbix"
$Pbip = Join-Path $Root "powerbi\campus_energy\campus_energy_NV.pbip"

if (-not (Test-Path $PbiTools)) {
    Write-Error "pbi-tools introuvable: $PbiTools"
}

function Get-PbiToolsInfo {
    $raw = (& $PbiTools info 2>&1 | Out-String)
    $start = $raw.IndexOf('{')
    if ($start -lt 0) {
        throw "pbi-tools info: JSON introuvable"
    }
    return ($raw.Substring($start) | ConvertFrom-Json)
}
function Stop-PbiDesktop {
    Get-Process PBIDesktop -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
}

function Test-PbiModel {
    param(
        [string]$Label,
        [string]$Path,
        [int]$WaitSeconds = 14
    )

    Write-Host "`n=== $Label ===" -ForegroundColor Cyan
    if (-not (Test-Path $Path)) {
        Write-Host "SKIP: fichier absent -> $Path" -ForegroundColor Yellow
        return $false
    }

    Stop-PbiDesktop
    & $PbiTools launch-pbi $Path | Out-Null
    Start-Sleep -Seconds $WaitSeconds

    $info = Get-PbiToolsInfo
    $session = $info.pbiSessions | Select-Object -First 1
    if (-not $session) {
        Write-Host "FAIL: aucune session Power BI Desktop" -ForegroundColor Red
        return $false
    }

    Write-Host "PID $($session.ProcessId) | Port $($session.Port) | PbixPath: $($session.PbixPath)"

    $loaded = $false
    if ($session.PbixPath) {
        $loaded = $true
        Write-Host "OK: fichier charge dans Desktop" -ForegroundColor Green
    }

    $tables = @()
    try {
        $output = & $PbiTools export-data -port $session.Port 2>&1 | ForEach-Object { "$_" }
        foreach ($line in $output) {
            if ($line -match "Extracted \d+ records from table (.+)$") {
                $tables += $Matches[1]
            }
        }
    } catch {
        $output = @("$($_.Exception.Message)")
    }

    if ($tables.Count -ge 8) {
        $loaded = $true
        Write-Host "OK: $($tables.Count) tables dans le modele" -ForegroundColor Green
        $tables | ForEach-Object { Write-Host "  - $_" }
    } elseif (-not $loaded) {
        Write-Host "FAIL: modele non charge (tables: $($tables.Count))" -ForegroundColor Red
        $output | Select-Object -Last 8 | ForEach-Object { Write-Host $_ }
        return $false
    }

    return $true
}

$ok = $true
if (-not $PbipOnly) {
    if (-not (Test-PbiModel -Label "campus_energy_CLEAN.pbix (reference jury)" -Path $CleanPbix)) {
        $ok = $false
    }
}
if (-not $CleanOnly) {
    if (-not (Test-PbiModel -Label "campus_energy_NV.pbip (source PBIP)" -Path $Pbip)) {
        $ok = $false
    }
}

Stop-PbiDesktop

if ($ok) {
    Write-Host "`nValidation Power BI: OK" -ForegroundColor Green
    exit 0
}

Write-Host "`nValidation Power BI: ECHEC" -ForegroundColor Red
Write-Host "Conseil: ouvrir campus_energy_CLEAN.pbix (racine repo) - fichier Desktop signe, stable pour le jury."
exit 1
