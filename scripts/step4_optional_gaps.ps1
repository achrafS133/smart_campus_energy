# Step 4 - Optional gaps (MAD study, anomaly gate, git prep)
# Usage: powershell -File scripts/step4_optional_gaps.ps1

$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

Write-Host ""
Write-Host "=== Step 4 - Optional Gaps ===" -ForegroundColor Cyan
Write-Host ""

Write-Host "[4a] Economic study (MAD)..." -ForegroundColor Yellow
python scripts/generate_economic_study_mad.py
if ($LASTEXITCODE -ne 0) {
  Write-Host "  [FAIL] economic study generator" -ForegroundColor Red
} else {
  Write-Host "  [OK] deliverables/reports/economic_study_mad.md" -ForegroundColor Green
}

Write-Host ""
Write-Host "[4b] Anomaly detector gate..." -ForegroundColor Yellow
$metricsPath = Join-Path $Root "apps\iot-edge\metrics\anomaly_metrics.json"
if (Test-Path $metricsPath) {
  $m = Get-Content $metricsPath -Raw | ConvertFrom-Json
  $f1pct = [math]::Round($m.f1_score * 100, 1)
  Write-Host "  F1 score    : $f1pct %" -ForegroundColor White
  if ($m.passes_staging) {
    Write-Host "  Staging     : OK (seuil 35 %)" -ForegroundColor Green
  } else {
    Write-Host "  Staging     : FAIL (seuil 35 %)" -ForegroundColor Red
  }
  if ($m.passes_gate) {
    Write-Host "  Production  : OK (seuil 75 %)" -ForegroundColor Green
  } else {
    Write-Host "  Production  : not reached (seuil 75 %)" -ForegroundColor Yellow
    Write-Host "  -> ONNX staging only (memoire perspective)" -ForegroundColor Gray
  }
} else {
  Write-Host "  [SKIP] anomaly_metrics.json not found" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "[4c] Git repository..." -ForegroundColor Yellow
$gitDir = Join-Path $Root ".git"
if (-not (Test-Path $gitDir)) {
  Write-Host "  [INFO] No .git folder. Run: git init" -ForegroundColor Yellow
} else {
  $branch = git -C $Root rev-parse --abbrev-ref HEAD 2>$null
  $commitCount = git -C $Root rev-list --count HEAD 2>$null
  if (-not $commitCount -or $commitCount -eq "0") {
    Write-Host "  [TODO] No commits yet" -ForegroundColor Yellow
  } else {
    Write-Host "  Branch: $branch ($commitCount commits)" -ForegroundColor Green
  }
  $remote = git -C $Root remote -v 2>$null
  if (-not $remote) {
    Write-Host "  [TODO] No remote configured" -ForegroundColor Yellow
  } else {
    Write-Host "  Remotes configured" -ForegroundColor Green
  }
}

Write-Host ""
Write-Host "Deliverables:" -ForegroundColor Cyan
Write-Host "  deliverables/reports/economic_study_mad.md"
Write-Host "  deliverables/reports/economic_study_mad_snippet.tex"
Write-Host "  docs/memoire/STEP4_OPTIONAL_GAPS.md"
Write-Host ""
Write-Host "Git when ready (manual):" -ForegroundColor Cyan
Write-Host '  git add .'
Write-Host '  git commit -m "feat: Smart Campus Energy PFE deliverables"'
Write-Host '  git remote add origin <url>'
Write-Host '  git push -u origin master'
Write-Host ""
Write-Host "Step 4 done. Say next for Step 5 (soutenance prep)." -ForegroundColor Green
