# Setup PFE Brain chatbot
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
& .\.venv\Scripts\python.exe -m pip install -e .

if (-not (Test-Path ".env")) {
    $SecondBrainEnv = Join-Path (Split-Path $Root -Parent) "Second_Brain\.env"
    if (Test-Path $SecondBrainEnv) {
        Copy-Item $SecondBrainEnv .env
        (Get-Content .env) -replace 'API_PORT=\d+', 'API_PORT=8091' | Set-Content .env
        Write-Host "Copied NVIDIA config from Second Brain .env"
    } else {
        Copy-Item .env.example .env
        Write-Host "Created .env — set NVIDIA_API_KEY at https://build.nvidia.com/"
    }
}

Write-Host ""
Write-Host "PFE Brain ready!" -ForegroundColor Green
Write-Host "  Start API :  .\scripts\start.ps1"
Write-Host "  Dashboard   :  http://localhost:8091/"
Write-Host "  Or manually :  .\.venv\Scripts\python.exe -m uvicorn pfe_brain.api.main:create_app --factory --port 8091"
