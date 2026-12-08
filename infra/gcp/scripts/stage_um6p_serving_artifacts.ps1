# Copy UM6P forecast / anomaly / drift artifacts into the serving folder for Cloud Run bake.
param(
    [string]$ArtifactsDir = (Join-Path (Split-Path $PSScriptRoot -Parent | Split-Path -Parent) "project\pipeline_2_ai\artifacts\um6p"),
    [string]$ServingDir = (Join-Path (Split-Path $PSScriptRoot -Parent | Split-Path -Parent) "project\pipeline_2_ai\serving\um6p_artifacts")
)

$ErrorActionPreference = "Stop"

$files = @(
    "um6p_lightgbm_campus.pkl",
    "um6p_if_campus.pkl",
    "um6p_drift_baseline.json"
)

New-Item -ItemType Directory -Force -Path $ServingDir | Out-Null

foreach ($name in $files) {
    $src = Join-Path $ArtifactsDir $name
    if (-not (Test-Path $src)) {
        throw "Missing $src - run: python workflow.py --step um6p"
    }
    Copy-Item -Force $src (Join-Path $ServingDir $name)
    Write-Host "  staged $name"
}

Write-Host "UM6P serving artifacts ready in $ServingDir"
exit 0
