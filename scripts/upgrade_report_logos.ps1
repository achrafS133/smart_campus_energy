<#
.SYNOPSIS
  Upgrade tool logos for latex_report/figures/ch2_ch3/logos/ with official high-quality assets.
#>
[CmdletBinding()]
param([switch]$Force)

$ErrorActionPreference = 'Stop'
$RepoRoot = Split-Path -Parent $PSScriptRoot
$OutDir   = Join-Path $RepoRoot 'latex_report\figures\ch2_ch3\logos'
$TmpDir   = Join-Path $env:TEMP 'campus_omega_logo_upgrade'
$UserAgent = 'CampusOmegaPFE/1.0 (rapport etudiant; logos stack technique)'

New-Item -ItemType Directory -Force -Path $OutDir, $TmpDir | Out-Null

$report = [System.Collections.Generic.List[object]]::new()
function Add-R($Tool, $Action, $Source) {
  $report.Add([pscustomobject]@{ Tool = $Tool; Action = $Action; Source = $Source })
}

function Invoke-CurlOut($Url, $Dst) {
  $code = & curl.exe -s -L -A $UserAgent -o $Dst -w '%{http_code}' $Url
  if ($code -ne '200' -or -not (Test-Path $Dst) -or (Get-Item $Dst).Length -lt 200) {
    throw "HTTP $code for $Url"
  }
}

# Wikimedia + official PNG sources (width=512 rasterization)
$pngUpgrades = [ordered]@{
  'gcp.png'        = 'https://commons.wikimedia.org/wiki/Special:FilePath/Google%20Cloud%20logo.svg?width=512'
  'pubsub.png'     = 'https://commons.wikimedia.org/wiki/Special:FilePath/Google%20Cloud%20logo.svg?width=512'
  'kafka.png'      = 'https://commons.wikimedia.org/wiki/Special:FilePath/Apache%20Kafka%20Logo.svg?width=512'
  'spark.png'      = 'https://commons.wikimedia.org/wiki/Special:FilePath/Apache_Spark_logo.svg?width=512'
  'mqtt.png'       = 'https://commons.wikimedia.org/wiki/Special:FilePath/Eclipse_Mosquitto_logo.svg?width=512'
  'powerbi.png'    = 'https://commons.wikimedia.org/wiki/Special:FilePath/Power%20BI%20Logo.svg?width=512'
  'docker.png'     = 'https://commons.wikimedia.org/wiki/Special:FilePath/Docker%20(container%20engine)%20logo.svg?width=512'
  'gitlab.png'     = 'https://commons.wikimedia.org/wiki/Special:FilePath/GitLab%20logo.svg?width=512'
  'grafana.png'    = 'https://commons.wikimedia.org/wiki/Special:FilePath/Grafana%20logo.svg?width=512'
  'prometheus.png' = 'https://commons.wikimedia.org/wiki/Special:FilePath/Prometheus%20software%20logo.svg?width=512'
  'react.png'      = 'https://commons.wikimedia.org/wiki/Special:FilePath/React-icon.svg?width=512'
  'sklearn.png'    = 'https://commons.wikimedia.org/wiki/Special:FilePath/Scikit_learn_logo_small.svg?width=512'
  'xgboost.png'    = 'https://commons.wikimedia.org/wiki/Special:FilePath/XGBoost%20logo.png?width=512'
  'fastapi.png'    = 'https://fastapi.tiangolo.com/img/logo-margin/logo-teal.png'
  'ollama.png'     = 'https://ollama.com/public/ollama.png'
}

foreach ($dest in $pngUpgrades.Keys) {
  $dst = Join-Path $OutDir $dest
  try {
    Invoke-CurlOut $pngUpgrades[$dest] $dst
    Add-R ($dest -replace '\.png$','') 'UPGRADED' $pngUpgrades[$dest]
  } catch {
    Add-R ($dest -replace '\.png$','') 'KEPT' $_.Exception.Message
  }
  Start-Sleep -Milliseconds 800
}

# Local repo sources
$localPng = [ordered]@{
  'nvidia.png' = Join-Path $RepoRoot 'Nvidia-Logo-2006-present.jpg'
}
foreach ($dest in $localPng.Keys) {
  $src = $localPng[$dest]
  $dst = Join-Path $OutDir $dest
  if (Test-Path $src) {
    Copy-Item $src (Join-Path $TmpDir "nvidia_src.jpg") -Force
    Add-R 'nvidia' 'UPGRADED' 'Nvidia-Logo-2006-present.jpg'
  }
}

# SVG -> PDF upgrades (official full logos, not simpleicons)
$svgPdf = [ordered]@{
  'mlflow.pdf'    = 'https://raw.githubusercontent.com/mlflow/mlflow/master/assets/logo.svg'
  'minio.pdf'     = 'https://raw.githubusercontent.com/minio/minio/master/.github/logo.svg'
  'lightgbm.pdf'  = 'https://raw.githubusercontent.com/microsoft/LightGBM/master/docs/logo/LightGBM_logo_black_text.svg'
  'huggingface.pdf' = 'https://huggingface.co/front/assets/huggingface_logo-noborder.svg'
  'parquet.pdf'   = 'https://commons.wikimedia.org/wiki/Special:FilePath/Apache%20Parquet%20Logo.svg'
  'langgraph.pdf' = 'https://raw.githubusercontent.com/langchain-ai/langgraph/main/docs/docs/static/wordmark_dark.svg'
  'qdrant.pdf'    = 'https://qdrant.tech/images/logo-with-text.svg'
}

$svgToConvert = @()
foreach ($pdfName in $svgPdf.Keys) {
  $base = [System.IO.Path]::GetFileNameWithoutExtension($pdfName)
  $svg = Join-Path $TmpDir "$base.svg"
  try {
    Invoke-CurlOut $svgPdf[$pdfName] $svg
    $svgToConvert += [pscustomobject]@{ Name = $base; Svg = $svg; Pdf = (Join-Path $OutDir $pdfName) }
    Add-R $base 'UPGRADED' $svgPdf[$pdfName]
  } catch {
    Add-R $base 'KEPT' $_.Exception.Message
  }
  Start-Sleep -Milliseconds 400
}

# MLflow fallback: local PNG if SVG fails
$mlflowLocal = Join-Path $RepoRoot 'MLflow-logo-final-black.png'
if (Test-Path $mlflowLocal) {
  Copy-Item $mlflowLocal (Join-Path $TmpDir 'mlflow_local.png') -Force
}

# Python: resize PNGs (max 512px), convert nvidia jpg, PNG->PDF for mlflow if needed, SVG->PDF
$pyScript = @'
import sys, os
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    import subprocess
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--quiet', 'Pillow'])
    from PIL import Image

out_dir = Path(r''' + ($OutDir -replace '\\', '\\\\') + ''')
tmp_dir = Path(r''' + ($TmpDir -replace '\\', '\\\\') + ''')
max_px = 512

def resize_png(path):
    img = Image.open(path)
    if img.mode in ('RGBA', 'P'):
        img = img.convert('RGBA')
    else:
        img = img.convert('RGB')
    w, h = img.size
    if max(w, h) > max_px:
        ratio = max_px / max(w, h)
        img = img.resize((int(w * ratio), int(h * ratio)), Image.Resampling.LANCZOS)
    if str(path).lower().endswith('.jpg') or img.mode == 'RGB':
        out = path.with_suffix('.png')
        img.save(out, 'PNG', optimize=True)
        if out != path:
            path.unlink(missing_ok=True)
        return out
    img.save(path, 'PNG', optimize=True)
    return path

# NVIDIA from JPG
nv_src = tmp_dir / 'nvidia_src.jpg'
if nv_src.exists():
    dst = out_dir / 'nvidia.png'
    img = Image.open(nv_src).convert('RGBA')
    w, h = img.size
    if max(w, h) > max_px:
        ratio = max_px / max(w, h)
        img = img.resize((int(w * ratio), int(h * ratio)), Image.Resampling.LANCZOS)
    # white background for print
    bg = Image.new('RGB', img.size, (255, 255, 255))
    if img.mode == 'RGBA':
        bg.paste(img, mask=img.split()[3])
    else:
        bg.paste(img)
    bg.save(dst, 'PNG', optimize=True)

# Resize all PNGs in out_dir
for p in list(out_dir.glob('*.png')):
    try:
        resize_png(p)
    except Exception as e:
        print(f'WARN resize {p.name}: {e}', file=sys.stderr)

# SVG -> PDF via svglib
try:
    from svglib.svglib import svg2rlg
    from reportlab.graphics import renderPDF
except ImportError:
    import subprocess
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--quiet', 'svglib'])
    from svglib.svglib import svg2rlg
    from reportlab.graphics import renderPDF

for svg in tmp_dir.glob('*.svg'):
    pdf = out_dir / f'{svg.stem}.pdf'
    try:
        drawing = svg2rlg(str(svg))
        if drawing is None:
            print(f'WARN svg2rlg None: {svg.name}', file=sys.stderr)
            continue
        renderPDF.drawToFile(drawing, str(pdf))
    except Exception as e:
        print(f'WARN pdf {svg.name}: {e}', file=sys.stderr)

# MLflow PNG fallback
ml_png = tmp_dir / 'mlflow_local.png'
ml_pdf = out_dir / 'mlflow.pdf'
if ml_png.exists() and (not ml_pdf.exists() or ml_pdf.stat().st_size < 3000):
    try:
        from reportlab.lib.utils import ImageReader
        from reportlab.pdfgen import canvas
        img = Image.open(ml_png)
        w, h = img.size
        scale = min(200 / w, 200 / h)
        pw, ph = w * scale, h * scale
        c = canvas.Canvas(str(ml_pdf), pagesize=(pw + 4, ph + 4))
        c.drawImage(ImageReader(ml_png), 2, 2, width=pw, height=ph, mask='auto')
        c.save()
    except Exception as e:
        print(f'WARN mlflow pdf: {e}', file=sys.stderr)

print('OK python processing')
'@

& python -c $pyScript
if ($LASTEXITCODE -ne 0) { throw 'Python logo processing failed' }

Write-Host ''
Write-Host '=== Logo upgrade report ===' -ForegroundColor Cyan
$report | Sort-Object Tool | Format-Table -AutoSize
Write-Host "Destination: $OutDir"
