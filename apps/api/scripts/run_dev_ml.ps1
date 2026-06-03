# run_dev_ml.ps1
# Backend con motor PyTorch activado.
# Usa puerto 8000; si está ocupado, usa 8001 automáticamente.

$env:USE_ML_MODEL      = "true"
$env:ML_ARTIFACTS_DIR  = "app/ml/artifacts"
$env:USE_DATABASE      = "false"
$env:ENVIRONMENT       = "development"

# Detectar puerto disponible
$port = 8000
$occupied = netstat -ano | Select-String ":$port\s" | Select-String "LISTENING"
if ($occupied) {
    Write-Host "[AVISO] Puerto $port ocupado. Usando 8001." -ForegroundColor Yellow
    $port = 8001
}

Write-Host ""
Write-Host "=== AquaGuardian API — Motor PyTorch ===" -ForegroundColor Cyan
Write-Host "  USE_ML_MODEL     = $env:USE_ML_MODEL"
Write-Host "  ML_ARTIFACTS_DIR = $env:ML_ARTIFACTS_DIR"
Write-Host "  Puerto           = $port"
Write-Host ""
Write-Host "  /ml/status  → http://localhost:$port/ml/status"
Write-Host "  Swagger     → http://localhost:$port/docs"
Write-Host ""

python -m uvicorn app.main:app --host 127.0.0.1 --port $port --reload
