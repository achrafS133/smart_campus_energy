# Export a clean submission copy — code only, no data/secrets/reports.
$ErrorActionPreference = "Stop"
$src = "C:\Users\MSI\Desktop\PFE_IDEA"
$dst = "C:\Users\MSI\Desktop\smart_campus_energy"

if (Test-Path $dst) {
    Write-Host "Removing existing $dst ..."
    Remove-Item -LiteralPath $dst -Recurse -Force
}
New-Item -ItemType Directory -Path $dst | Out-Null

$copyDirs = @(
    "apps",
    "docs",
    "infra",
    "scripts",
    "assets",
    "powerbi"
)

$excludeDirPattern = '(\\|/)(node_modules|\.venv|venv|dist|\.next|__pycache__|\.pytest_cache|\.mypy_cache|\.ruff_cache|mlflow_local|\.flashrank_cache|\.git|smart-campus-hub)(\\|/|$)'

function Copy-TreeFiltered($rel) {
    $from = Join-Path $src $rel
    $to = Join-Path $dst $rel
    if (-not (Test-Path $from)) { return }
    Get-ChildItem -LiteralPath $from -Recurse -Force -ErrorAction SilentlyContinue | ForEach-Object {
        $full = $_.FullName
        if ($full -match $excludeDirPattern) { return }
        $relPath = $full.Substring($from.Length).TrimStart('\')
        $target = Join-Path $to $relPath
        if ($_.PSIsContainer) {
            if (-not (Test-Path $target)) { New-Item -ItemType Directory -Path $target -Force | Out-Null }
        } else {
            $ext = $_.Extension.ToLower()
            if ($ext -eq ".env" -or $_.Name -eq ".env.local" -or $_.Name -eq ".env.gcp") { return }
            if ($ext -in @(".pkl", ".onnx", ".parquet", ".feather")) { return }
            # Exclude only datasets — keep UI images (png/jpg) under apps/
            $relFromRoot = $full.Substring($src.Length).TrimStart('\')
            if ($relFromRoot -match '^data\\' -and $ext -in @(".csv", ".json", ".parquet", ".feather", ".pkl")) { return }
            if ($relFromRoot -match '^apps\\ml-api\\data\\' -and $_.Name -ne "building_metadata.csv") { return }
            if ($relFromRoot -match '^apps\\ml-api\\pipeline_2_ai\\artifacts\\' -and $ext -in @(".png", ".jpg")) { return }
            $parent = Split-Path $target -Parent
            if (-not (Test-Path $parent)) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }
            Copy-Item -LiteralPath $full -Destination $target -Force
        }
    }
}

foreach ($d in $copyDirs) {
    Write-Host "Copying $d ..."
    Copy-TreeFiltered $d
}

# Root files
@(
    ".gitignore",
    ".gitlab-ci.yml",
    "CONTRIBUTING.md",
    "README.md"
) | ForEach-Object {
    $f = Join-Path $src $_
    if (Test-Path $f) { Copy-Item -LiteralPath $f -Destination (Join-Path $dst $_) -Force }
}

# Power BI canonical file
$pbix = Join-Path $src "campus_energy_CLEAN.pbix"
if (Test-Path $pbix) {
    Copy-Item -LiteralPath $pbix -Destination (Join-Path $dst "powerbi\campus_energy_CLEAN.pbix") -Force
}

# Empty data/ with notice
$dataDir = Join-Path $dst "data"
New-Item -ItemType Directory -Path $dataDir -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $dataDir "powerbi_exports") -Force | Out-Null

@"
DONNEES — NE PAS PARTAGER
=========================

Ce dossier est volontairement vide dans la copie de soumission.

Les jeux de donnees (jumeau numerique UM6P, exports Power BI, parquet Gold)
sont volumineux et soumis a confidentialite institutionnelle.

Pour regenerer localement :
  1. cd apps/ml-api
  2. make gold-um6p   (ou workflow.py --step gold-um6p)
  3. python scripts/export_powerbi_data.py  (depuis la racine du monorepo)

Ne jamais committer ni uploader sur Drive public :
  - *.parquet, *.pkl, *.onnx
  - exports CSV contenant des series energetiques
  - fichiers .env avec cles API

Contact : Achraf ER-RAHOUTI — PFE CAMPUS Omega (UMI / UM6P AIDA)
"@ | Set-Content -Path (Join-Path $dataDir "LISEZMOI_DONNEES.txt") -Encoding UTF8

# Trim scripts: remove internal cleanup/export-only helpers from submission copy
$trimScripts = @(
    "cleanup_repo_submission.ps1",
    "export_submission_copy.ps1"
)
foreach ($s in $trimScripts) {
    $p = Join-Path $dst "scripts\$s"
    if (Test-Path $p) { Remove-Item -LiteralPath $p -Force }
}

# Submission README patch
$readme = Join-Path $dst "README.md"
if (Test-Path $readme) {
    $content = Get-Content -LiteralPath $readme -Raw -Encoding UTF8
    $content = $content -replace 'PFE_IDEA/', 'smart_campus_energy/'
    $content = $content -replace 'mémoire LaTeX et livrables jury restent à part \(`latex_report/`, `deliverables/`\)\.', 'copie code plateforme uniquement (sans mémoire ni livrables jury).'
    Set-Content -LiteralPath $readme -Value $content -Encoding UTF8 -NoNewline
}

Write-Host "`nDone: $dst"
Write-Host "Excluded: latex_report, deliverables, _archive, notebooks, data binaries, .env, caches"
