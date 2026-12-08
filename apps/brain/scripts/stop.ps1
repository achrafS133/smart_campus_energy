# Stop PFE Brain API (frees ports 8091-8094)
$ports = 8091, 8092, 8093, 8094
$killed = 0
foreach ($port in $ports) {
    Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue |
        ForEach-Object {
            Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue
            Write-Host "Stopped PID $($_.OwningProcess) on port $port" -ForegroundColor Yellow
            $killed++
        }
}
if ($killed -eq 0) {
    Write-Host "No PFE Brain server running on ports 8091-8094." -ForegroundColor Green
} else {
    Write-Host "Done. Start again with: .\scripts\start.ps1" -ForegroundColor Green
}
