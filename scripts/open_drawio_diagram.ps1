# open_drawio_diagram.ps1 — Ouvrir un diagramme CAMPUS Ω (.drawio) sans draw.io portable cassé.
param(
    [Parameter(Position = 0)]
    [string]$DiagramName = "gcp_reference"
)

$ErrorActionPreference = "Continue"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$DrawioDir = Join-Path $RepoRoot "docs\architecture\drawio"
$PngDir = Join-Path $RepoRoot "latex_report\figures\pipelines"

$DiagramCatalog = @{
    "gcp_reference"           = @{ drawio = "campus_omega_gcp_reference.drawio"; png = "architecture-gcp-reference.png" }
    "architecture_global"     = @{ drawio = "campus_omega_architecture_global.drawio"; png = "architecture-globale.png" }
    "data_sources"            = @{ drawio = "campus_omega_data_sources_org.drawio"; png = "sources-data-organisation.png" }
    "etl_gcp"                 = @{ drawio = "campus_omega_etl_gcp_medallion.drawio"; png = "etl-gcp-medallion.png" }
    "etl_local"               = @{ drawio = "campus_omega_etl_local_medallion.drawio"; png = "etl-local-medallion.png" }
    "phase1_local"            = @{ drawio = "campus_omega_phase1_local.drawio"; png = "phase1-prototype-local.png" }
    "phase2_gcp"              = @{ drawio = "campus_omega_phase2_gcp.drawio"; png = "phase2-gcp-cloud.png" }
}

$key = $DiagramName.ToLowerInvariant()
if (-not $DiagramCatalog.ContainsKey($key)) {
    $byFile = $DiagramCatalog.GetEnumerator() | Where-Object { $_.Value.drawio -eq $DiagramName -or $_.Value.drawio -eq "$DiagramName.drawio" }
    if ($byFile) { $key = $byFile.Name } else {
        Write-Host "[ERREUR] Diagramme inconnu: $DiagramName" -ForegroundColor Red
        Write-Host "Noms disponibles: $($DiagramCatalog.Keys -join ', ')"
        exit 1
    }
}

$entry = $DiagramCatalog[$key]
$drawioPath = Join-Path $DrawioDir $entry.drawio
$pngPath = Join-Path $PngDir $entry.png

if (-not (Test-Path $drawioPath)) {
    Write-Host "[ERREUR] Fichier introuvable: $drawioPath" -ForegroundColor Red
    exit 1
}

Write-Host "CAMPUS Ω — ouverture: $($entry.drawio)" -ForegroundColor Cyan
Write-Host "  Source .drawio : $drawioPath"
Write-Host "  Aperçu PNG     : $pngPath"
Write-Host ""

function Get-EditorCli {
    $candidates = @(
        "${env:LOCALAPPDATA}\Programs\cursor\resources\app\bin\cursor.cmd",
        "C:\Program Files\cursor\resources\app\bin\cursor.cmd",
        "${env:LOCALAPPDATA}\Programs\Microsoft VS Code\bin\code.cmd",
        "C:\Program Files\Microsoft VS Code\bin\code.cmd"
    )
    foreach ($c in $candidates) {
        if (Test-Path $c) { return $c }
    }
    return $null
}

function Find-DrawIoDesktop {
    $paths = @(
        "C:\Program Files\draw.io\draw.io.exe",
        "${env:ProgramFiles}\draw.io\draw.io.exe",
        "${env:ProgramFiles}\Diagrams\draw.io.exe",
        "${env:ProgramFiles(x86)}\draw.io\draw.io.exe",
        "${env:LOCALAPPDATA}\Programs\draw.io\draw.io.exe",
        "${env:LOCALAPPDATA}\draw.io-updater\draw.io.exe"
    )
    foreach ($p in $paths) {
        if (Test-Path $p) {
            $icu = Join-Path (Split-Path $p) "icudtl.dat"
            if (Test-Path $icu) { return $p }
        }
    }
    return $null
}

$opened = $false
$repoPortableExe = Join-Path $RepoRoot "draw.io.exe"

$desktop = Find-DrawIoDesktop
if ($desktop) {
    Write-Host "[1/3] draw.io Desktop (Program Files / install MSI)..." -ForegroundColor Yellow
    Write-Host "      Exe: $desktop"
    Start-Process -FilePath $desktop -ArgumentList "`"$drawioPath`""
    Start-Sleep -Seconds 3
    $running = Get-Process -Name "draw.io" -ErrorAction SilentlyContinue
    if ($running) {
        Write-Host "[OK] draw.io Desktop lance (PID $($running.Id -join ','))." -ForegroundColor Green
        $opened = $true
    }
} else {
    Write-Host "[1/3] Aucune installation draw.io valide (Program Files ou %LOCALAPPDATA%\Programs\draw.io + icudtl.dat)." -ForegroundColor DarkYellow
    if (Test-Path $repoPortableExe) {
        Write-Host "      Ignorer PFE_IDEA\draw.io.exe (copie loose / erreur ICU)." -ForegroundColor DarkYellow
    }
}

if (-not $opened) {
    $editor = Get-EditorCli
    if ($editor) {
        Write-Host "[2/3] Cursor / VS Code + extension Draw.io (hediet.vscode-drawio)..." -ForegroundColor Yellow
        Write-Host "      Dans l''explorateur : clic sur le .drawio -> editeur integre."
        Write-Host "      Ou : cursor `"$drawioPath`""
        & $editor $drawioPath
        if ($LASTEXITCODE -eq 0 -or $?) {
            Write-Host "[OK] Ouvert dans l''editeur." -ForegroundColor Green
            $opened = $true
        }
    }
}

if (-not $opened -and (Test-Path $pngPath)) {
    Write-Host "[3/3] Aperçu PNG (lecture seule)..." -ForegroundColor Yellow
    Start-Process $pngPath
    Write-Host "[OK] PNG ouvert avec l''application par défaut." -ForegroundColor Green
    $opened = $true
} elseif (-not $opened) {
    Write-Host "[3/3] PNG absent: $pngPath" -ForegroundColor DarkYellow
}

Write-Host ""
Write-Host "--- Si draw.io.exe portable à la racine du projet plante (erreur ICU) ---" -ForegroundColor Magenta
Write-Host "Ne pas utiliser PFE_IDEA\draw.io.exe seul : il manque icudtl.dat et le dossier resources."
Write-Host "Réinstaller depuis: https://github.com/jgraph/drawio-desktop/releases"
Write-Host "  → draw.io-x64-31.3.2.msi (recommandé) ou l''installateur .exe, PAS une copie loose."
Write-Host ""
Write-Host "--- Export PNG manuel (après édition) ---" -ForegroundColor Magenta
Write-Host "Draw.io intégré : Fichier → Exporter → PNG → enregistrer sous:"
Write-Host "  $pngPath"
Write-Host "Desktop draw.io : Fichier → Exporter → PNG (même chemin)."
Write-Host ""

if (-not $opened) { exit 2 }
