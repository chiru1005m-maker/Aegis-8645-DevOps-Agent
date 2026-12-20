# Script to run NPU tests in the ryzen-ai-1.7.0 Conda environment

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Activating ryzen-ai-1.7.0 environment" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Activate conda environment
conda activate ryzen-ai-1.7.0

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Setting environment variables" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$env:RYZEN_AI_INSTALLATION_PATH = "C:\Program Files\RyzenAI\1.7.0"
$env:VITIS_AI_PROFILER = "1"
$env:VOE_CONFIG = "C:\Program Files\RyzenAI\1.7.0\voe-4.0-win_amd64\vaip_config.json"

Write-Host "RYZEN_AI_INSTALLATION_PATH=$env:RYZEN_AI_INSTALLATION_PATH" -ForegroundColor Green
Write-Host "VITIS_AI_PROFILER=$env:VITIS_AI_PROFILER" -ForegroundColor Green
Write-Host "VOE_CONFIG=$env:VOE_CONFIG" -ForegroundColor Green

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Running NPU bugfix tests" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

python -m pytest backend/npu/test_engine_bugfix.py -v -s --tb=short

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Test execution complete" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
