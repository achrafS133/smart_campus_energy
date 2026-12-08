# Step 5 - Soutenance prep (demo script + jury Q&A)
# Usage: powershell -File scripts/step5_soutenance_prep.ps1
#        powershell -File scripts/step5_soutenance_prep.ps1 -Replay

param([switch]$Replay)

$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)

Write-Host ""
Write-Host "=== Step 5 - Soutenance Prep ===" -ForegroundColor Cyan
Write-Host ""

# Delegate stack check to Step 1 script
$step1 = Join-Path $Root "scripts\demo_live_stack.ps1"
if ($Replay) {
  & $step1 -Replay
} else {
  & $step1
}
$stackOk = $LASTEXITCODE -eq 0

Write-Host ""
Write-Host "--- Pre-flight checklist ---" -ForegroundColor Cyan

$checks = @(
  @{ Name = "Presentation PPTX"; Path = "deliverables\presentation\Presentation_PFE_Energie.pptx" },
  @{ Name = "Memoire PDF"; Path = "platform\memoire\main.pdf" },
  @{ Name = "Rapport avancement PDF"; Path = "deliverables\reports\rapport_avancement.pdf" },
  @{ Name = "Screenshots"; Path = "assets\screenshots\portal_home.png" },
  @{ Name = "Soutenance guide"; Path = "docs\soutenance\STEP5_SOUTENANCE_GUIDE.md" },
  @{ Name = "Jury Q&A cheatsheet"; Path = "docs\soutenance\JURY_QA_CHEATSHEET.md" }
)

foreach ($c in $checks) {
  $full = Join-Path $Root $c.Path
  if (Test-Path $full) {
    Write-Host "  [OK]  $($c.Name)" -ForegroundColor Green
  } else {
    Write-Host "  [MISS] $($c.Name) -> $($c.Path)" -ForegroundColor Yellow
  }
}

Write-Host ""
Write-Host "--- Demo timing (5-8 min) ---" -ForegroundColor Cyan
Write-Host "  0:00  Intro + objectif (slides 01-03)"
Write-Host "  1:00  Architecture Medallion (slides 04-08)"
Write-Host "  2:00  PORTAL localhost:3000 (30 sec)"
Write-Host "  2:30  HORIZONX localhost:8888 (2 min) <- coeur demo IoT"
Write-Host "  4:30  CHATBOT localhost:8091 (2 min) <- question + export PDF"
Write-Host "  6:30  ML resultats slide 05-06 (1 min)"
Write-Host "  7:30  Conclusion + perspectives (slide 07)"
Write-Host ""
Write-Host "Full script: docs/soutenance/STEP5_SOUTENANCE_GUIDE.md"
Write-Host "Jury answers: docs/soutenance/JURY_QA_CHEATSHEET.md"
Write-Host ""

if ($stackOk) {
  Write-Host "Step 5 ready. Practice the demo 2-3 times before soutenance." -ForegroundColor Green
  exit 0
} else {
  Write-Host "Fix stack issues first, then re-run this script." -ForegroundColor Yellow
  exit 1
}
