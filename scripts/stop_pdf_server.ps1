# Stop the local LaTeX PDF preview HTTP server (port 8765 by default).
#
# Usage:
#   powershell -File scripts/stop_pdf_server.ps1
#   powershell -File scripts/stop_pdf_server.ps1 -Port 8765

param(
    [int]$Port = 8765
)

$ErrorActionPreference = "Continue"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$PidFile = Join-Path $RepoRoot "latex_report\.pdf-preview-server.pid"

function Stop-ProcessSafe([int]$ProcessId) {
    $proc = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
    if ($proc) {
        Stop-Process -Id $ProcessId -Force -ErrorAction SilentlyContinue
        return $true
    }
    return $false
}

$stopped = $false

if (Test-Path $PidFile) {
    $savedPid = [int](Get-Content $PidFile -ErrorAction SilentlyContinue)
    if ($savedPid -gt 0) {
        $stopped = Stop-ProcessSafe -ProcessId $savedPid
        if ($stopped) {
            Write-Host "[OK] Stopped PDF preview server (PID $savedPid)" -ForegroundColor Green
        }
    }
    Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
}

$listeners = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
foreach ($conn in $listeners) {
    if ($conn.OwningProcess -and (Stop-ProcessSafe -ProcessId $conn.OwningProcess)) {
        Write-Host "[OK] Stopped process on port $Port (PID $($conn.OwningProcess))" -ForegroundColor Green
        $stopped = $true
    }
}

if (-not $stopped) {
    Write-Host "[..] No PDF preview server found on port $Port" -ForegroundColor DarkGray
}
