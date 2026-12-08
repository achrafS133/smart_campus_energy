# Wrapper: run from latex_report/ — delegates to repo scripts/preview_pdf.ps1
$repoRoot = Split-Path $PSScriptRoot -Parent
& (Join-Path $repoRoot "scripts\preview_pdf.ps1") @args
