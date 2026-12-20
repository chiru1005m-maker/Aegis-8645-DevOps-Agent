"""Verification script to check NPU setup and environment configuration.

This script verifies that all required components are in place for NPU hardware mode.
"""

import os
import sys
from pathlib import Path


def check_environment_variables():
    """Check if required environment variables are set."""
    print("=" * 60)
    print("CHECKING ENVIRONMENT VARIABLES")
    print("=" * 60)
    
    required_vars = {
        'RYZEN_AI_INSTALLATION_PATH': 'C:\\Program Files\\RyzenAI\\1.7.0',
        'VITIS_AI_PROFILER': '1',
        'VOE_CONFIG': 'C:\\Program Files\\RyzenAI\\1.7.0\\voe-4.0-win_amd64\\vaip_config.json'
    }
    
    all_set = True
    for var, expected in required_vars.items():
        value = os.environ.get(var)
        if value:
            print(f"✓ {var} = {value}")
        else:
            print(f"✗ {var} NOT SET (expected: {expected})")
            all_set = False
    
    print()
    return all_set


def check_paths():
    """Check if required paths exist."""
    print("=" * 60)
    print("CHECKING FILE PATHS")
    print("=" * 60)
    
    paths_to_check = [
        ('RYZEN_AI_INSTALLATION_PATH', os.environ.get('RYZEN_AI_INSTALLATION_PATH', 'C:\\Program Files\\RyzenAI\\1.7.0')),
        ('VOE_CONFIG', os.environ.get('VOE_CONFIG', 'C:\\Program Files\\RyzenAI\\1.7.0\\voe-4.0-win_amd64\\vaip_config.json')),
        ('Fallback Config', 'config/vaip_config_template.json')
    ]
    
    all_exist = True
    for name, path in paths_to_check:
        if Path(path).exists():
            print(f"✓ {name}: {path}")
        else:
            print(f"✗ {name} NOT FOUND: {path}")
            if name != 'Fallback Config':
                all_exist = False
    
    print()
    return all_exist


def check_onnx_runtime():
    """Check if ONNX Runtime is available and has VitisAI provider."""
    print("=" * 60)
    print("CHECKING ONNX RUNTIME")
    print("=" * 60)
    
    try:
        import onnxruntime as ort
        print(f"✓ ONNX Runtime version: {ort.__version__}")
        
        available_providers = ort.get_available_providers()
        print(f"✓ Available providers: {available_providers}")
        
        if 'VitisAIExecutionProvider' in available_providers:
            print("✓ VitisAIExecutionProvider is AVAILABLE")
            vitisai_available = True
        else:
            print("✗ VitisAIExecutionProvider is NOT AVAILABLE")
            print("  This means you're likely not in the ryzen-ai-1.7.0 environment")
            vitisai_available = False
        
        print()
        return vitisai_available
        
    except ImportError:
        print("✗ ONNX Runtime is NOT INSTALLED")
        print()
        return False


def check_conda_environment():
    """Check if running in the correct Conda environment."""
    print("=" * 60)
    print("CHECKING CONDA ENVIRONMENT")
    print("=" * 60)
    
    conda_env = os.environ.get('CONDA_DEFAULT_ENV', 'unknown')
    print(f"Current environment: {conda_env}")
    
    if conda_env == 'ryzen-ai-1.7.0':
        print("✓ Running in ryzen-ai-1.7.0 environment")
        correct_env = True
    else:
        print("✗ NOT running in ryzen-ai-1.7.0 environment")
        print("  Please activate: conda activate ryzen-ai-1.7.0")
        correct_env = False
    
    print()
    return correct_env


def check_engine_initialization():
    """Check if RyzenInferenceEngine can be initialized."""
    print("=" * 60)
    print("CHECKING ENGINE INITIALIZATION")
    print("=" * 60)
    
    try:
        from backend.npu.engine import RyzenInferenceEngine
        
        # Try to initialize engine without forcing mock mode
        engine = RyzenInferenceEngine(model_path="dummy_model.onnx", use_mock=False)
        
        if engine._mock_mode:
            print("✗ Engine initialized in MOCK mode")
            print(f"  This means NPU hardware connection failed")
            success = False
        else:
            print("✓ Engine initialized in HARDWARE mode")
            success = True
        
        # Check environment variables set by engine
        print(f"  RYZEN_AI_INSTALLATION_PATH: {os.environ.get('RYZEN_AI_INSTALLATION_PATH')}")
        print(f"  VITIS_AI_PROFILER: {os.environ.get('VITIS_AI_PROFILER')}")
        print(f"  VOE_CONFIG: {os.environ.get('VOE_CONFIG')}")
        
        print()
        return success
        
    except Exception as e:
        print(f"✗ Failed to initialize engine: {e}")
        print()
        return False


def main():
    """Run all verification checks."""
    print("\n" + "=" * 60)
    print("NPU SETUP VERIFICATION")
    print("=" * 60)
    print()
    
    results = {
        'Conda Environment': check_conda_environment(),
        'Environment Variables': check_environment_variables(),
        'File Paths': check_paths(),
        'ONNX Runtime': check_onnx_runtime(),
        'Engine Initialization': check_engine_initialization()
    }
    
    print("=" * 60)
    print("VERIFICATION SUMMARY")
    print("=" * 60)
    
    all_passed = True
    for check, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status}: {check}")
        if not passed:
            all_passed = False
    
    print("=" * 60)
    
    if all_passed:
        print("\n✓ ALL CHECKS PASSED - NPU hardware mode should work!")
        print("  You can now run: pytest backend/npu/test_engine_bugfix.py")
        return 0
    else:
        print("\n✗ SOME CHECKS FAILED - Please fix the issues above")
        print("\nQuick fixes:")
        print("  1. Activate environment: conda activate ryzen-ai-1.7.0")
        print("  2. Set environment variables:")
        print("     $env:RYZEN_AI_INSTALLATION_PATH = 'C:\\Program Files\\RyzenAI\\1.7.0'")
        print("     $env:VITIS_AI_PROFILER = '1'")
        print("     $env:VOE_CONFIG = 'C:\\Program Files\\RyzenAI\\1.7.0\\voe-4.0-win_amd64\\vaip_config.json'")
        print("  3. Or use the provided script: .\\run_tests_in_ryzen_env.ps1")
        return 1


if __name__ == "__main__":
    sys.exit(main())
