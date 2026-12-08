<#
.SYNOPSIS
  Rassemble les logos des technologies de la stack CAMPUS Omega pour la figure
  "Outils et technologies" du rapport PFE.

.DESCRIPTION
  Trois sources :
    1. PNG deja versionnes dans assets/logos/dlogos/  -> simple copie
    2. Wikimedia Commons via Special:FilePath?width=  -> rasterisation PNG cote serveur
    3. Depots officiels / simpleicons                 -> SVG, converti en PDF par svglib

  Le script est idempotent : un fichier deja present et non vide n'est pas
  retelecharge (utiliser -Force pour ecraser).

  Wikimedia repond 429 sans User-Agent descriptif et sur rafale : curl est
  utilise avec un UA explicite et une pause entre les requetes.

  NOTE : ce fichier est volontairement en ASCII pur. PowerShell 5.1 lit les
  scripts sans BOM en ANSI, ce qui transforme les caracteres accentues et les
  tirets cadratins en delimiteurs de chaine parasites.

.EXAMPLE
  powershell -File scripts/fetch_tool_logos.ps1
  powershell -File scripts/fetch_tool_logos.ps1 -Force
#>
[CmdletBinding()]
param(
  [switch]$Force,
  [int]$ThrottleMs = 1200
)

$ErrorActionPreference = 'Stop'

$RepoRoot  = Split-Path -Parent $PSScriptRoot
$SrcLogos  = Join-Path $RepoRoot 'assets\logos\dlogos'
$OutDir    = Join-Path $RepoRoot 'latex_report\pfe-template\figures\logos'
$TmpDir    = Join-Path $env:TEMP 'campus_omega_logos'
$UserAgent = 'CampusOmegaPFE/1.0 (rapport etudiant; logos stack technique)'

New-Item -ItemType Directory -Force -Path $OutDir, $TmpDir | Out-Null

$report = [System.Collections.Generic.List[object]]::new()
function Add-Result($Name, $Status, $Detail) {
  $report.Add([pscustomobject]@{ Logo = $Name; Statut = $Status; Detail = $Detail })
}

# Seuil bas par defaut : certains SVG d'icones (LangGraph, Qdrant) ne font que
# 200 a 300 octets tout en etant parfaitement valides.
function Test-Populated([string]$Path, [int]$MinBytes = 150) {
  return (Test-Path $Path) -and ((Get-Item $Path).Length -gt $MinBytes)
}

# =============================================================================
# 1. Logos deja presents dans le depot
# =============================================================================
Write-Host ''
Write-Host '[1/3] Copie des logos deja versionnes' -ForegroundColor Cyan

$fromRepo = [ordered]@{
  'kafka.png'    = 'kafka.png'
  'mqtt.png'     = 'mqtt.png'
  'spark.png'    = 'spark.png'
  'powerbi.png'  = 'powerbi.png'
  'gcp.png'      = 'gcp.png'
  'cloudrun.png' = 'cloudrun.png'
  'gcs.png'      = 'gcs.png'
  'pubsub.png'   = 'pubsub.png'
  'jupyter.png'  = 'jupyter.png'
  'ollama.png'   = 'ollama.png'
  'nvidia.png'   = 'nvidia.png'
}

foreach ($dest in $fromRepo.Keys) {
  $src = Join-Path $SrcLogos $fromRepo[$dest]
  $dst = Join-Path $OutDir $dest
  if (-not (Test-Path $src)) { Add-Result $dest 'ECHEC' "source absente : $src"; continue }
  if ((Test-Populated $dst) -and -not $Force) { Add-Result $dest 'DEJA' 'copie existante'; continue }
  Copy-Item $src $dst -Force
  Add-Result $dest 'OK' 'copie depuis assets/logos/dlogos'
}

# =============================================================================
# 1b. PNG servis directement par le projet officiel
# =============================================================================
Write-Host '[1b/3] Telechargement des PNG officiels' -ForegroundColor Cyan

$directPng = [ordered]@{
  'fastapi.png' = 'https://fastapi.tiangolo.com/img/logo-margin/logo-teal.png'
}

foreach ($dest in $directPng.Keys) {
  $dst = Join-Path $OutDir $dest
  if ((Test-Populated $dst) -and -not $Force) { Add-Result $dest 'DEJA' 'deja telecharge'; continue }
  $code = & curl.exe -s -L -A $UserAgent -o $dst -w '%{http_code}' $directPng[$dest]
  if ($code -eq '200' -and (Test-Populated $dst)) {
    Add-Result $dest 'OK' 'site officiel du projet'
  } else {
    Remove-Item $dst -ErrorAction SilentlyContinue
    Add-Result $dest 'ECHEC' "site officiel HTTP $code"
  }
  Start-Sleep -Milliseconds 300
}

# =============================================================================
# 2. Wikimedia Commons -> PNG (rasterisation serveur des SVG)
# =============================================================================
Write-Host '[2/3] Telechargement Wikimedia Commons (PNG)' -ForegroundColor Cyan

# nom de fichier local => nom du fichier sur Commons (deja URL-encode)
$wikimedia = [ordered]@{
  'python.png'     = 'Python-logo-notext.svg'
  'docker.png'     = 'Docker%20(container%20engine)%20logo.svg'
  'gitlab.png'     = 'GitLab%20logo.svg'
  'grafana.png'    = 'Grafana%20logo.svg'
  'prometheus.png' = 'Prometheus%20software%20logo.svg'
  'sklearn.png'    = 'Scikit_learn_logo_small.svg'
  'pandas.png'     = 'Pandas%20logo.svg'
  'react.png'      = 'React-icon.svg'
  'xgboost.png'    = 'XGBoost%20logo.png'
}

foreach ($dest in $wikimedia.Keys) {
  $dst = Join-Path $OutDir $dest
  if ((Test-Populated $dst) -and -not $Force) { Add-Result $dest 'DEJA' 'deja telecharge'; continue }

  $url = "https://commons.wikimedia.org/wiki/Special:FilePath/$($wikimedia[$dest])?width=400"
  $ok = $false
  foreach ($attempt in 1..3) {
    $code = & curl.exe -s -L -A $UserAgent -o $dst -w '%{http_code}' $url
    if ($code -eq '200' -and (Test-Populated $dst)) { $ok = $true; break }
    Write-Host ("    {0} : HTTP {1} (tentative {2}/3)" -f $dest, $code, $attempt) -ForegroundColor DarkYellow
    Start-Sleep -Milliseconds ($ThrottleMs * 2 * $attempt)
  }

  if ($ok) {
    Add-Result $dest 'OK' 'Wikimedia Commons'
  } else {
    Remove-Item $dst -ErrorAction SilentlyContinue
    Add-Result $dest 'ECHEC' 'Wikimedia injoignable ou 429 persistant'
  }
  Start-Sleep -Milliseconds $ThrottleMs
}

# =============================================================================
# 3. Sources officielles SVG -> PDF (via svglib)
# =============================================================================
Write-Host '[3/3] Telechargement des SVG et conversion en PDF' -ForegroundColor Cyan

$svgSources = [ordered]@{
  'minio'    = 'https://raw.githubusercontent.com/minio/minio/master/.github/logo.svg'
  'lightgbm' = 'https://raw.githubusercontent.com/microsoft/LightGBM/master/docs/logo/LightGBM_logo_black_text.svg'
  'mlflow'    = 'https://cdn.simpleicons.org/mlflow/0194E2'
  'parquet'   = 'https://cdn.simpleicons.org/apacheparquet/50ABF1'
  'huggingface' = 'https://huggingface.co/front/assets/huggingface_logo-noborder.svg'
  'langgraph' = 'https://cdn.simpleicons.org/langgraph/1C3C3C'
  'qdrant'    = 'https://cdn.simpleicons.org/qdrant/DC244C'
}

$svgToConvert = @()
foreach ($name in $svgSources.Keys) {
  $pdf = Join-Path $OutDir "$name.pdf"
  if ((Test-Populated $pdf) -and -not $Force) { Add-Result "$name.pdf" 'DEJA' 'deja converti'; continue }

  $svg = Join-Path $TmpDir "$name.svg"
  $code = & curl.exe -s -L -A $UserAgent -o $svg -w '%{http_code}' $svgSources[$name]
  if ($code -eq '200' -and (Test-Populated $svg)) {
    $svgToConvert += [pscustomobject]@{ Name = $name; Svg = $svg; Pdf = $pdf }
  } else {
    Add-Result "$name.pdf" 'ECHEC' "telechargement SVG HTTP $code"
  }
  Start-Sleep -Milliseconds 300
}

if ($svgToConvert.Count -gt 0) {
  # svglib est pur Python : pas de dependance native, contrairement a cairosvg
  $hasSvglib = (& python -c "import importlib.util as u; print(1 if u.find_spec('svglib') else 0)") -eq '1'
  if (-not $hasSvglib) {
    Write-Host '    installation de svglib...' -ForegroundColor DarkGray
    & python -m pip install --quiet --disable-pip-version-check svglib
  }

  foreach ($item in $svgToConvert) {
    $py = @"
import sys
from svglib.svglib import svg2rlg
from reportlab.graphics import renderPDF
drawing = svg2rlg(r'$($item.Svg)')
if drawing is None:
    sys.exit('svg2rlg a renvoye None')
renderPDF.drawToFile(drawing, r'$($item.Pdf)')
"@
    $out = & python -c $py 2>&1
    if (Test-Populated $item.Pdf) {
      Add-Result "$($item.Name).pdf" 'OK' 'SVG converti en PDF'
    } else {
      Add-Result "$($item.Name).pdf" 'ECHEC' ('conversion : ' + ($out -join ' '))
    }
  }
}

# =============================================================================
# Recapitulatif
# =============================================================================
Write-Host ''
Write-Host '=== Recapitulatif ===' -ForegroundColor Cyan
$report | Sort-Object Statut, Logo | Format-Table -AutoSize

$failed = @($report | Where-Object Statut -eq 'ECHEC')
Write-Host ('Destination : {0}' -f $OutDir)
Write-Host ('OK/deja : {0}   Echecs : {1}' -f (@($report | Where-Object Statut -ne 'ECHEC').Count), $failed.Count)

if ($failed.Count -gt 0) {
  Write-Host ''
  Write-Host 'Logos manquants - la figure bascule sur un badge texte pour ceux-ci :' -ForegroundColor Yellow
  foreach ($f in $failed) {
    Write-Host ('  - {0} ({1})' -f $f.Logo, $f.Detail) -ForegroundColor Yellow
  }
  exit 1
}

exit 0
