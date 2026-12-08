# One-time IAM fix for Cloud Run source deploy (PERMISSION_DENIED on compute SA).
# Run as project Owner: powershell -File fix_cloud_build_iam.ps1

param(
    [string]$ProjectId = "pfe-smart-eng-achraf"
)

$ErrorActionPreference = "Stop"

$gc = "C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd"
if (-not (Test-Path $gc)) { $gc = "C:\Program Files\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd" }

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

$ProjectNumber = (Invoke-Gcloud projects describe $ProjectId --format="value(projectNumber)" | Select-Object -Last 1)
$ComputeSa = "serviceAccount:${ProjectNumber}-compute@developer.gserviceaccount.com"
$CloudBuildSa = "serviceAccount:${ProjectNumber}@cloudbuild.gserviceaccount.com"

Write-Host "Project: $ProjectId ($ProjectNumber)"
Write-Host "Granting roles to $ComputeSa and $CloudBuildSa ..."

$computeRoles = @(
    "roles/storage.objectAdmin",
    "roles/artifactregistry.writer",
    "roles/logging.logWriter",
    "roles/run.admin",
    "roles/iam.serviceAccountUser"
)
foreach ($role in $computeRoles) {
    Invoke-Gcloud projects add-iam-policy-binding $ProjectId --member=$ComputeSa --role=$role --quiet
}

$buildRoles = @(
    "roles/run.admin",
    "roles/iam.serviceAccountUser",
    "roles/storage.objectAdmin",
    "roles/artifactregistry.writer"
)
foreach ($role in $buildRoles) {
    Invoke-Gcloud projects add-iam-policy-binding $ProjectId --member=$CloudBuildSa --role=$role --quiet
}

Write-Host "Done. Wait ~30s then: powershell ..\cloud\gcp\deploy_api.ps1 -SkipIamFix"
