# Sync Power BI PNG exports -> assets/screenshots (for LaTeX rapport)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Src  = Join-Path $Root "deliverables\powerbi\exports"
$Dst  = Join-Path $Root "assets\screenshots"

if (-not (Test-Path $Src)) {
    Write-Error "Missing folder: $Src"
}

New-Item -ItemType Directory -Force -Path $Dst | Out-Null

$count = 0
Get-ChildItem -Path $Src -Filter "powerbi_*.png" | ForEach-Object {
    Copy-Item -Path $_.FullName -Destination (Join-Path $Dst $_.Name) -Force
    Write-Host "Synced $($_.Name)"
    $count++
}

if ($count -eq 0) {
    Write-Warning "No powerbi_*.png in $Src — run: python scripts\generate_powerbi_dashboard_views.py"
} else {
    Write-Host "Done: $count file(s) -> assets\screenshots\"
}
