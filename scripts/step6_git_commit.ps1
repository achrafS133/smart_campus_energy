# Step 6 - First git commit (safe defaults)
# Usage: powershell -File scripts/step6_git_commit.ps1

$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

Write-Host ""
Write-Host "=== Git - First Commit ===" -ForegroundColor Cyan
Write-Host ""

$commitCount = 0
try { $commitCount = [int](git rev-list --count HEAD 2>$null) } catch {}
if ($commitCount -gt 0) {
  Write-Host "Repository already has commits. Skipping." -ForegroundColor Yellow
  git status -sb
  exit 0
}

if (Test-Path (Join-Path $Root ".env")) {
  Write-Host "[FAIL] .env exists - do not commit secrets." -ForegroundColor Red
  exit 1
}

Write-Host "[..] git add..." -ForegroundColor Yellow
git add .

$big = git diff --cached --name-only | Where-Object { $_ -match 'train\.csv|test\.csv|um6p_digital_twin|node_modules|\.venv' }
if ($big) {
  Write-Host "[FAIL] Large paths staged — check .gitignore:" -ForegroundColor Red
  $big | ForEach-Object { Write-Host "  $_" }
  git reset
  exit 1
}

Write-Host ""
Write-Host "Staged summary:" -ForegroundColor Cyan
git diff --cached --stat | Select-Object -Last 8

$msg = "feat: Smart Campus Energy PFE - demo stack, memoire, ML/IoT pipelines"
git commit -m $msg

Write-Host ""
Write-Host "[OK] Initial commit created." -ForegroundColor Green
git log -1 --oneline
Write-Host ""
Write-Host "To push:" -ForegroundColor Cyan
Write-Host '  git remote add origin https://gitlab.com/<user>/pfe-smart-campus.git'
Write-Host '  git push -u origin master'
