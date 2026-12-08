# Smart-Eng cloud deploy scripts (Azure ACR + optional AKS)

param(
    [string]$ResourceGroup = $env:AZURE_RESOURCE_GROUP,
    [string]$AcrName = $env:AZURE_ACR_NAME
)

if (-not $ResourceGroup) { $ResourceGroup = "smart-eng-rg" }
if (-not $AcrName) { $AcrName = "smartengacr001" }

$Serving = Join-Path $PSScriptRoot "..\..\project\pipeline_2_ai\serving"
$Image = "$AcrName.azurecr.io/smart-eng-api:latest"

Write-Host "Building and pushing to ACR..."
az acr login --name $AcrName
docker build -t $Image $Serving
docker push $Image

Write-Host "Image pushed: $Image"
Write-Host "Deploy to AKS: kubectl apply -f cloud/k8s/smart-eng-api.yaml"
Write-Host "Update image in k8s yaml to: $Image"
