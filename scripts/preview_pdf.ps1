# Local HTTP server for LaTeX PDF preview (agent browser + user).
# Serves from latex_report/ on a fixed port so cursor-ide-browser can open PDFs
# (file:// URLs are blocked by the MCP browser).
#
# Usage:
#   powershell -File scripts/preview_pdf.ps1 -Rapport          # preview incrémental (défaut avec -Compile)
#   powershell -File scripts/preview_pdf.ps1 -Compile          # idem : preview_rapport.pdf
#   powershell -File scripts/preview_pdf.ps1 -FrontMatter      # alias de -Rapport
#   powershell -File scripts/preview_pdf.ps1 -CoverOnly        # page de garde seule
#   powershell -File scripts/preview_pdf.ps1 -PdfPath latex_report/main.pdf
#   powershell -File scripts/preview_pdf.ps1 -OpenBrowser
#   powershell -File scripts/stop_pdf_server.ps1

param(
    [string]$PdfPath = "latex_report/preview_rapport.pdf",
    [int]$Port = 8765,
    [switch]$OpenBrowser,
    [switch]$Compile,
    [switch]$Rapport,
    [switch]$FrontMatter,
    [switch]$CoverOnly
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$ServeRoot = Join-Path $RepoRoot "latex_report"
$PidFile = Join-Path $ServeRoot ".pdf-preview-server.pid"

function Test-PortListen([int]$ListenPort) {
    return [bool](Get-NetTCPConnection -LocalPort $ListenPort -State Listen -ErrorAction SilentlyContinue)
}

function Resolve-PdfPath([string]$InputPath) {
    if ([System.IO.Path]::IsPathRooted($InputPath)) {
        return (Resolve-Path $InputPath).Path
    }
    return (Resolve-Path (Join-Path $RepoRoot $InputPath) -ErrorAction SilentlyContinue).Path
}

function Get-RelativePdfUrl([string]$AbsolutePdfPath) {
    $serveRootNorm = $ServeRoot.TrimEnd('\', '/')
    $pdfNorm = $AbsolutePdfPath.TrimEnd('\', '/')
    if ($pdfNorm.StartsWith($serveRootNorm, [StringComparison]::OrdinalIgnoreCase)) {
        $relative = $pdfNorm.Substring($serveRootNorm.Length).TrimStart('\', '/')
    }
    else {
        $relative = Split-Path -Leaf $AbsolutePdfPath
    }
    return ($relative -replace "\\", "/")
}

function Start-PdfPreviewServer([int]$ListenPort) {
    $python = Get-Command python -ErrorAction SilentlyContinue
    if (-not $python) {
        throw "Python not found on PATH. Install Python 3 or add it to PATH."
    }

    $proc = Start-Process -FilePath $python.Source `
        -ArgumentList @("-m", "http.server", "$ListenPort", "--directory", $ServeRoot) `
        -WindowStyle Hidden `
        -PassThru

    $proc.Id | Set-Content -Path $PidFile -Encoding ascii
    Start-Sleep -Seconds 1

    if (-not (Test-PortListen $ListenPort)) {
        throw "Failed to start HTTP server on port $ListenPort."
    }

    Write-Host "[OK] PDF preview server started (PID $($proc.Id), port $ListenPort)" -ForegroundColor Green
}

function Get-PdfPageCount([string]$PdfFilePath) {
    $logPath = [System.IO.Path]::ChangeExtension($PdfFilePath, ".log")
    if (Test-Path $logPath) {
        $match = Select-String -Path $logPath -Pattern "Output written on .* \((\d+) page" | Select-Object -Last 1
        if ($match -and $match.Matches[0].Groups.Count -gt 1) {
            return [int]$match.Matches[0].Groups[1].Value
        }
    }
    return $null
}

function Compile-LatexPreview([string]$TexFile, [string]$PdfFile) {
    Write-Host "[..] Compiling $TexFile ..." -ForegroundColor Yellow
    Push-Location $ServeRoot
    try {
        & pdflatex -interaction=nonstopmode $TexFile | Out-Null
        if ($LASTEXITCODE -ne 0) {
            throw "pdflatex failed for $TexFile (exit $LASTEXITCODE)."
        }
        $outputPath = Join-Path $ServeRoot $PdfFile
        if (-not (Test-Path $outputPath)) {
            throw "$PdfFile was not produced."
        }
        $pageCount = Get-PdfPageCount -PdfFilePath $outputPath
        if ($null -ne $pageCount) {
            Write-Host "[OK] $PdfFile compiled ($pageCount page(s))" -ForegroundColor Green
        }
        else {
            Write-Host "[OK] $PdfFile compiled" -ForegroundColor Green
        }
        return $pageCount
    }
    finally {
        Pop-Location
    }
}

function Compile-PreviewCover {
    Compile-LatexPreview -TexFile "preview_cover.tex" -PdfFile "preview_cover.pdf" | Out-Null
}

function Compile-PreviewRapport {
    return Compile-LatexPreview -TexFile "preview_rapport.tex" -PdfFile "preview_rapport.pdf"
}

if (-not (Test-Path $ServeRoot)) {
    throw "Serve root not found: $ServeRoot"
}

$shouldCompileRapport = $Rapport -or $FrontMatter -or ($Compile -and -not $CoverOnly)
$shouldCompileCover = $CoverOnly

if ($shouldCompileRapport) {
    $PdfPath = "latex_report/preview_rapport.pdf"
    $pageCount = Compile-PreviewRapport
    $OpenBrowser = $true
}
elseif ($shouldCompileCover) {
    $PdfPath = "latex_report/preview_cover.pdf"
    Compile-PreviewCover
    $OpenBrowser = $true
}

$fullPdfPath = Resolve-PdfPath $PdfPath
if (-not $fullPdfPath) {
    if ($Compile) {
        $pageCount = Compile-PreviewRapport
        $fullPdfPath = Join-Path $ServeRoot "preview_rapport.pdf"
        $OpenBrowser = $true
    }
    else {
        throw "PDF not found: $PdfPath"
    }
}
elseif ($Compile -and -not $shouldCompileRapport -and -not $shouldCompileCover) {
    $pageCount = Compile-PreviewRapport
    $fullPdfPath = Resolve-PdfPath $PdfPath
    $OpenBrowser = $true
}

if (-not (Test-Path $fullPdfPath)) {
    throw "PDF not found: $fullPdfPath"
}

if (-not $fullPdfPath.StartsWith($ServeRoot, [StringComparison]::OrdinalIgnoreCase)) {
    Write-Warning "PDF is outside latex_report/. Copy or symlink it there, or pass a path under latex_report/."
}

if (Test-PortListen $Port) {
    Write-Host "[OK] PDF preview server already listening on port $Port" -ForegroundColor Green
}
else {
    Start-PdfPreviewServer -ListenPort $Port
}

$relPdf = Get-RelativePdfUrl $fullPdfPath
$viewerUrl = "http://127.0.0.1:$Port/preview/pdf-viewer.html?pdf=$relPdf"
$directUrl = "http://127.0.0.1:$Port/$relPdf"

if ($null -eq $pageCount) {
    $pageCount = Get-PdfPageCount -PdfFilePath $fullPdfPath
}

Write-Host ""
Write-Host "=== LaTeX PDF preview ===" -ForegroundColor Cyan
Write-Host "Serve root : $ServeRoot"
Write-Host "PDF file   : $fullPdfPath"
if ($null -ne $pageCount) {
    Write-Host "Pages      : $pageCount"
}
Write-Host ""
Write-Host "Agent / browser (PDF.js viewer):" -ForegroundColor Yellow
Write-Host "  $viewerUrl"
Write-Host ""
Write-Host "Direct PDF URL:" -ForegroundColor Yellow
Write-Host "  $directUrl"
Write-Host ""
Write-Host "Stop server: powershell -File scripts/stop_pdf_server.ps1" -ForegroundColor DarkGray

if ($OpenBrowser -or $Compile -or $Rapport -or $FrontMatter -or $CoverOnly) {
    Start-Process $viewerUrl
    Write-Host "[OK] Browser opened: $viewerUrl" -ForegroundColor Green
}
