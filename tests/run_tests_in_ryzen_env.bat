@echo off
REM Script to run NPU tests in the ryzen-ai-1.7.0 Conda environment

echo ========================================
echo Activating ryzen-ai-1.7.0 environment
echo ========================================
call conda activate ryzen-ai-1.7.0

echo.
echo ========================================
echo Setting environment variables
echo ========================================
set RYZEN_AI_INSTALLATION_PATH=C:\Program Files\RyzenAI\1.7.0
set VITIS_AI_PROFILER=1
set VOE_CONFIG=C:\Program Files\RyzenAI\1.7.0\voe-4.0-win_amd64\vaip_config.json

echo RYZEN_AI_INSTALLATION_PATH=%RYZEN_AI_INSTALLATION_PATH%
echo VITIS_AI_PROFILER=%VITIS_AI_PROFILER%
echo VOE_CONFIG=%VOE_CONFIG%

echo.
echo ========================================
echo Running NPU bugfix tests
echo ========================================
python -m pytest backend/npu/test_engine_bugfix.py -v -s --tb=short

echo.
echo ========================================
echo Test execution complete
echo ========================================
pause
