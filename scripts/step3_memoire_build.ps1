# Step 3 - Build memoire PDF and writing checklist
# Usage: powershell -File scripts/step3_memoire_build.ps1

$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Memoire = Join-Path $Root "platform\memoire"
$OutPdf = Join-Path $Memoire "main.pdf"

Write-Host ""
Write-Host "=== Step 3 - Memoire ===" -ForegroundColor Cyan
Write-Host ""

# Preflight: screenshots from Step 2
$shots = Join-Path $Root "assets\screenshots"
$required = @("portal_home.png", "chatbot_campus_advisor.png", "horizonx_um6p_dashboard.png", "fastapi_swagger_docs.png")
$missing = @()
foreach ($f in $required) {
  if (-not (Test-Path (Join-Path $shots $f))) { $missing += $f }
}
if ($missing.Count -gt 0) {
  Write-Host "[WARN] Missing screenshots (run Step 2 first):" -ForegroundColor Yellow
  foreach ($f in $missing) { Write-Host "  - $f" }
  Write-Host ""
}

# Preflight: garde page placeholders
$garde = Join-Path $Memoire "chapters\00_garde.tex"
$gardeText = Get-Content $garde -Raw
if ($gardeText -match "\[Nom") {
  Write-Host "[TODO] Edit chapters/00_garde.tex: encadrant + jury names" -ForegroundColor Yellow
}
if (-not (Test-Path (Join-Path $Root "assets\logos\logo_um6p.png"))) {
  Write-Host "[WARN] logo_um6p.png not found in assets/logos/" -ForegroundColor Yellow
}

Set-Location $Memoire
Write-Host "[..] Compiling memoire (pdflatex + biber)..." -ForegroundColor Yellow

$pdflatex = Get-Command pdflatex -ErrorAction SilentlyContinue
$biber = Get-Command biber -ErrorAction SilentlyContinue
if (-not $pdflatex) {
  Write-Host "[FAIL] pdflatex not in PATH. Install TeX Live or MiKTeX." -ForegroundColor Red
  Write-Host "  https://miktex.org/download" -ForegroundColor Gray
  exit 1
}

pdflatex -interaction=nonstopmode main.tex | Out-Null
if ($biber) {
  biber main 2>$null | Out-Null
} else {
  Write-Host "[WARN] biber not found; bibliography may be incomplete" -ForegroundColor Yellow
}
pdflatex -interaction=nonstopmode main.tex | Out-Null
pdflatex -interaction=nonstopmode main.tex | Out-Null

Set-Location $Root

if (Test-Path $OutPdf) {
  $sizeMb = [math]::Round((Get-Item $OutPdf).Length / 1MB, 2)
  Write-Host ""
  Write-Host "Memoire PDF: platform/memoire/main.pdf ($sizeMb MB)" -ForegroundColor Green
  Write-Host ""
  Write-Host "Writing guide: docs/memoire/STEP3_CHECKLIST.md" -ForegroundColor Green
  Write-Host "Next: personalize garde + remerciements, then say next for Step 4." -ForegroundColor Green
  exit 0
} else {
  Write-Host "[FAIL] Compilation failed. Check platform/memoire/main.log" -ForegroundColor Red
  exit 1
}
