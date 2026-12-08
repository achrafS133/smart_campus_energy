# Deploy FastAPI (UM6P campus) to Cloud Run (GCP)
param(
    [string]$ProjectId = $env:GCP_PROJECT_ID,
    [string]$Region = $env:GCP_REGION,
    [switch]$SkipIamFix,
    [switch]$SkipArtifactStage
)

$ErrorActionPreference = "Stop"

if (-not $ProjectId) { $ProjectId = "pfe-smart-eng-achraf" }
if (-not $Region) { $Region = "europe-west1" }

$gc = "C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd"
if (-not (Test-Path $gc)) { $gc = "C:\Program Files\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd" }

$CloudDir = Split-Path $PSScriptRoot -Parent
$SmartEngRoot = Split-Path $CloudDir -Parent
$ProjectRoot = Join-Path $SmartEngRoot "project"
$Serving = Join-Path $ProjectRoot "pipeline_2_ai\serving"
$StageScript = Join-Path $CloudDir "scripts\stage_um6p_serving_artifacts.ps1"

# gcloud logs success to stderr; with $ErrorActionPreference=Stop that aborts the script.
function Invoke-Gcloud {
    param([Parameter(ValueFromRemainingArguments = $true)][string[]]$GcloudArgs)
    $old = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    & $gc @GcloudArgs
    $exit = $LASTEXITCODE
    $ErrorActionPreference = $old
    if ($exit -ne 0) {
        throw "gcloud failed (exit $exit): gcloud $($GcloudArgs -join ' ')"
    }
}

function Grant-ProjectRole {
    param([string]$Member, [string]$Role)
    Invoke-Gcloud projects add-iam-policy-binding $ProjectId `
        --member=$Member `
        --role=$Role `
        --quiet
}

if (-not $SkipIamFix) {
    Write-Host "Ensuring Cloud Build / Cloud Run IAM roles..."
    Write-Host "Run these once if deploy fails with PERMISSION_DENIED:"
    Write-Host "  gcloud projects add-iam-policy-binding $ProjectId --member=serviceAccount:PROJECT_NUMBER-compute@developer.gserviceaccount.com --role=roles/storage.objectAdmin"
    Write-Host "  (see cloud/gcp/fix_cloud_build_iam.ps1 for full list)"

    $ProjectNumber = (Invoke-Gcloud projects describe $ProjectId --format="value(projectNumber)" | Select-Object -Last 1)
    $ComputeSa = "serviceAccount:${ProjectNumber}-compute@developer.gserviceaccount.com"
    $CloudBuildSa = "serviceAccount:${ProjectNumber}@cloudbuild.gserviceaccount.com"

    $roles = @(
        "roles/storage.objectAdmin",
        "roles/artifactregistry.writer",
        "roles/logging.logWriter",
        "roles/run.admin",
        "roles/iam.serviceAccountUser"
    )
    foreach ($role in $roles) {
        Grant-ProjectRole -Member $ComputeSa -Role $role
    }
    Grant-ProjectRole -Member $CloudBuildSa -Role "roles/run.admin"
    Grant-ProjectRole -Member $CloudBuildSa -Role "roles/iam.serviceAccountUser"
    Write-Host "IAM roles applied (may take ~1 min to propagate)."
    Start-Sleep -Seconds 15
}

if (-not $SkipArtifactStage) {
    Write-Host "Staging UM6P forecast + anomaly + drift artifacts for Cloud Run bake..."
    & $StageScript
}

$EnvVars = @(
    "MODEL_KIND=um6p",
    "MODEL_NAME=um6p-lightgbm-campus",
    "MODEL_STAGE=Production",
    "UM6P_MODEL_PATH=/app/um6p_artifacts/um6p_lightgbm_campus.pkl",
    "UM6P_ANOMALY_PATH=/app/um6p_artifacts/um6p_if_campus.pkl",
    "ANOMALY_MODEL_NAME=um6p-anomaly-if",
    "UM6P_DRIFT_BASELINE_PATH=/app/um6p_artifacts/um6p_drift_baseline.json"
) -join ","

Write-Host "Deploying UM6P FastAPI to Cloud Run (project $ProjectId, region $Region)..."
Invoke-Gcloud run deploy smart-eng-api `
    --source $Serving `
    --region $Region `
    --project $ProjectId `
    --allow-unauthenticated `
    --port 8000 `
    --memory 1Gi `
    --cpu 1 `
    --timeout 120 `
    --quiet `
    --set-env-vars $EnvVars

$ServiceUrl = Invoke-Gcloud run services describe smart-eng-api `
    --region $Region `
    --project $ProjectId `
    --format "value(status.url)" | Select-Object -Last 1

Write-Host ""
Write-Host "Service URL: $ServiceUrl"
Write-Host "Health:      $ServiceUrl/health?validate=true"
Write-Host "Swagger:     $ServiceUrl/docs"
Write-Host "Drift:       $ServiceUrl/drift"
