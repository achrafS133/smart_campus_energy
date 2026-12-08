# Smart-Eng GCP setup - compte: achraferrahouti47@gmail.com
# Run: powershell -ExecutionPolicy Bypass -File setup_gcp.ps1

$ErrorActionPreference = "Stop"
$GcpAccount = "achraferrahouti47@gmail.com"
$Project    = if ($env:GCP_PROJECT_ID) { $env:GCP_PROJECT_ID } else { "pfe-smart-eng-achraf" }
$Region     = "europe-west1"
$Root       = Split-Path $PSScriptRoot -Parent
$ProjectDir = Join-Path $Root "project"
$TfDir      = Join-Path $PSScriptRoot "gcp\terraform"

Write-Host "=== Smart-Eng GCP Setup ===" -ForegroundColor Cyan
Write-Host "Compte GCP : $GcpAccount"
Write-Host "Project ID : $Project"
Write-Host ""
Write-Host "IMPORTANT: connecte-toi avec achraferrahouti47@gmail.com dans le navigateur."
Write-Host ""

# 1. Auth
Write-Host "[1/7] Login GCP..."
gcloud auth login $GcpAccount
gcloud auth application-default login
gcloud config set account $GcpAccount

# 2. Create project if missing
Write-Host ""
Write-Host "[2/7] Project GCP..."
$projCheck = gcloud projects describe $Project 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "Creation du project $Project ..."
    gcloud projects create $Project --name="PFE Smart Eng"
    Start-Sleep -Seconds 5
}
gcloud config set project $Project

# 3. Billing
Write-Host ""
Write-Host "[3/7] Billing..."
Write-Host "Lie une carte ici si necessaire:"
Write-Host "https://console.cloud.google.com/billing/linkedaccount?project=$Project"
Write-Host "Appuie Entree quand billing est active..."
Read-Host | Out-Null

# 4. Enable APIs
Write-Host ""
Write-Host "[4/7] Activation des APIs..."
gcloud services enable storage.googleapis.com pubsub.googleapis.com dataproc.googleapis.com run.googleapis.com artifactregistry.googleapis.com --project=$Project

# 5. Terraform
Write-Host ""
Write-Host "[5/7] Terraform (GCS + Pub/Sub)..."
$tfvars = @"
project_id        = "$Project"
region            = "$Region"
raw_bucket_name   = "smart-eng-raw-$Project"
delta_bucket_name = "smart-eng-delta-$Project"
force_destroy     = true
"@
Set-Content -Path (Join-Path $TfDir "terraform.tfvars") -Value $tfvars -Encoding UTF8

Push-Location $TfDir
terraform init
if ($LASTEXITCODE -ne 0) { Pop-Location; exit 1 }
terraform apply -auto-approve
if ($LASTEXITCODE -ne 0) { Pop-Location; exit 1 }
Pop-Location

# 6. .env file
Write-Host ""
Write-Host "[6/7] Configuration .env..."
$envContent = @"
CLOUD_PROVIDER=gcp
GCP_PROJECT_ID=$Project
GCP_REGION=$Region
GCS_RAW_BUCKET=smart-eng-raw-$Project
GCS_DELTA_BUCKET=smart-eng-delta-$Project
PUBSUB_CONSUMPTION_TOPIC=raw_consumption
PUBSUB_WEATHER_TOPIC=raw_weather
MLFLOW_TRACKING_URI=http://localhost:5000
API_PORT=8000
"@
Set-Content -Path (Join-Path $ProjectDir ".env") -Value $envContent -Encoding UTF8
Set-Content -Path (Join-Path $ProjectDir ".env.gcp") -Value $envContent -Encoding UTF8

$env:CLOUD_PROVIDER = "gcp"
$env:GCP_PROJECT_ID = $Project
$env:GCP_REGION = $Region
$env:GCS_RAW_BUCKET = "smart-eng-raw-$Project"
$env:GCS_DELTA_BUCKET = "smart-eng-delta-$Project"

# 7. Upload data
Write-Host ""
Write-Host "[7/7] Upload ASHRAE + packages Python..."
$DataDir = Join-Path $ProjectDir "data"
if (Test-Path $DataDir) {
    gsutil -m cp -r "$DataDir\*" "gs://smart-eng-raw-$Project/ashrae/"
} else {
    Write-Warning "Dossier data/ manquant. Decompresse ashrae-energy-prediction.zip dans project/data/"
}
pip install -r (Join-Path $PSScriptRoot "requirements-cloud.txt")

Write-Host ""
Write-Host "=== TERMINE ===" -ForegroundColor Green
Write-Host "Console: https://console.cloud.google.com/home/dashboard?project=$Project"
Write-Host ""
Write-Host "Etapes suivantes:"
Write-Host '  cd apps\ml-api'
Write-Host '  python ..\..\infra\gcp\scripts\prepare_ml_data.py'
Write-Host '  python ..\..\infra\gcp\producers\pubsub_consumption_producer.py'
Write-Host '  powershell ..\..\infra\gcp\gcp\deploy_api.ps1'
