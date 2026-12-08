param([int]$Port = 8091)
$Base = "http://localhost:$Port"
Write-Host "PFE Brain API Tests - $Base"
Write-Host ("-" * 50)

$passed = 0
$total = 0

$total = $total + 1
try {
    $h = Invoke-RestMethod "$Base/health"
    Write-Host "  [PASS] Health - LLM: $($h.llm_provider) / $($h.llm_model) chunks: $($h.knowledge_chunks)" -ForegroundColor Green
    $passed = $passed + 1
} catch {
    Write-Host "  [FAIL] Health - $_" -ForegroundColor Red
}

$total = $total + 1
try {
    $r = Invoke-WebRequest "$Base/" -UseBasicParsing
    Write-Host "  [PASS] Dashboard" -ForegroundColor Green
    $passed = $passed + 1
} catch {
    Write-Host "  [FAIL] Dashboard - $_" -ForegroundColor Red
}

$total = $total + 1
try {
    $body = '{"query":"Pourquoi XGBoost en production?","session_id":"test-1","language":"fr"}'
    $q = Invoke-RestMethod "$Base/query" -Method POST -Body $body -ContentType "application/json" -TimeoutSec 180
    Write-Host "  [PASS] Query" -ForegroundColor Green
    Write-Host "         $($q.answer.Substring(0, [Math]::Min(100, $q.answer.Length)))..."
    $passed = $passed + 1
} catch {
    Write-Host "  [FAIL] Query - $_" -ForegroundColor Red
}

Write-Host ("-" * 50)
Write-Host "$passed / $total tests passed"
