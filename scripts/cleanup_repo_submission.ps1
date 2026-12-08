# CAMPUS Ω — one-shot repo cleanup for administration submission.
# Safe: moves legacy to _archive/, removes regenerable caches only.
$ErrorActionPreference = "Continue"
$root = Split-Path $PSScriptRoot -Parent
if (-not (Test-Path "$root\apps\ml-api")) {
    throw "Repo root not found: $root"
}

# Preserve metrics JSON for Brain RAG before archiving platform/
$metricsSrc = Join-Path $root "platform\eda\model_comparison_metrics.json"
$metricsDst = Join-Path $root "deliverables\reports\model_comparison_metrics.json"
if ((Test-Path $metricsSrc) -and -not (Test-Path $metricsDst)) {
    Copy-Item -LiteralPath $metricsSrc -Destination $metricsDst -Force
    Write-Host "COPIED metrics JSON to deliverables/reports/"
}
$arch = Join-Path $root "_archive"

$dirs = @(
    "$arch\legacy-backend",
    "$arch\platform",
    "$arch\smart-eng-full",
    "$arch\duplicate-rapports",
    "$arch\root-clutter\pbix-variants",
    "$arch\root-clutter\images",
    "$arch\root-clutter\misc",
    "$arch\pbix-extracts",
    "$arch\presentation-builders"
)
foreach ($d in $dirs) { New-Item -ItemType Directory -Force -Path $d | Out-Null }

function Move-IfExists($src, $dst) {
    if (Test-Path $src) {
        $parent = Split-Path $dst -Parent
        if ($parent) { New-Item -ItemType Directory -Force -Path $parent | Out-Null }
        Move-Item -LiteralPath $src -Destination $dst -Force
        Write-Host "MOVED $src -> $dst"
    }
}

Move-IfExists "$root\backend" "$arch\legacy-backend\backend"
Move-IfExists "$root\platform" "$arch\platform\platform"
Move-IfExists "$root\Smart-Eng" "$arch\smart-eng-full\Smart-Eng"
Move-IfExists "$root\rapport_PFE_finalinsperition" "$arch\duplicate-rapports\rapport_PFE_finalinsperition"
Move-IfExists "$root\_tmp_clean_extract" "$arch\pbix-extracts\_tmp_clean_extract"

@("vibe_agent", "temp_pbix_backup", "temp_pbix_v2") | ForEach-Object {
    $p = Join-Path $root $_
    if (Test-Path $p) {
        Remove-Item -LiteralPath $p -Recurse -Force
        Write-Host "REMOVED empty/temp $p"
    }
}

Get-ChildItem -LiteralPath $root -File -Filter "*.pbix*" -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -ne "campus_energy_CLEAN.pbix" } |
    ForEach-Object {
        Move-Item -LiteralPath $_.FullName -Destination "$arch\root-clutter\pbix-variants\" -Force
        Write-Host "ARCHIVED PBIX $($_.Name)"
    }

Move-IfExists "$root\rapport_PFE_final__2_ (2).zip" "$arch\duplicate-rapports\rapport_PFE_final__2_ (2).zip"
Move-IfExists "$root\temp_pbix.zip" "$arch\root-clutter\misc\temp_pbix.zip"

Get-ChildItem -LiteralPath $root -File -ErrorAction SilentlyContinue |
    Where-Object {
        $_.Extension -match '^\.(png|jpe?g|webp|gif)$' -and
        $_.Name -ne "campus_energy_CLEAN.pbix"
    } |
    ForEach-Object {
        Move-Item -LiteralPath $_.FullName -Destination "$arch\root-clutter\images\" -Force
        Write-Host "ARCHIVED image $($_.Name)"
    }

@("debug.log", ".DS_Store") | ForEach-Object {
    $p = Join-Path $root $_
    if (Test-Path $p) { Remove-Item -LiteralPath $p -Force; Write-Host "REMOVED $p" }
}

$keepBuilders = @("build_jury_minimal.py", "build_presentation_um6p_notebook.py")
Get-ChildItem "$root\deliverables\presentation\build_*.py" -ErrorAction SilentlyContinue |
    Where-Object { $keepBuilders -notcontains $_.Name } |
    ForEach-Object {
        Move-Item -LiteralPath $_.FullName -Destination "$arch\presentation-builders\" -Force
        Write-Host "ARCHIVED builder $($_.Name)"
    }

$cachePaths = @(
    "$root\apps\brain\.venv",
    "$root\apps\command-center\node_modules",
    "$root\apps\command-center\dist",
    "$root\apps\command-center\smart-campus-hub\node_modules",
    "$root\apps\command-center\smart-campus-hub\.next",
    "$root\tools\pbir-cli\node_modules",
    "$root\.flashrank_cache",
    "$root\.kilo"
)
foreach ($p in $cachePaths) {
    if (Test-Path $p) {
        Remove-Item -LiteralPath $p -Recurse -Force
        Write-Host "REMOVED cache $p"
    }
}

Get-ChildItem -LiteralPath $root -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue |
    ForEach-Object {
        Remove-Item -LiteralPath $_.FullName -Recurse -Force
    }
Write-Host "REMOVED all __pycache__ directories"

Write-Host "`nCleanup complete. Reinstall: apps/brain venv + apps/command-center npm install"
