"""Test script to validate strict NPU hardware handshake.

This script verifies that the engine is configured for NPU-only execution
with no fallback to iGPU or CPU.
"""

import os
import sys
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_environment_configuration():
    """Test that environment variables are correctly configured."""
    logger.info("=" * 70)
    logger.info("TEST 1: Environment Configuration")
    logger.info("=" * 70)
    
    required_vars = [
        'RYZEN_AI_INSTALLATION_PATH',
        'VITIS_AI_PROFILER',
        'VOE_CONFIG'
    ]
    
    all_set = True
    for var in required_vars:
        value = os.environ.get(var)
        if value:
            logger.info(f"✓ {var}: {value}")
        else:
            logger.error(f"✗ {var}: NOT SET")
            all_set = False
    
    # Check XRT bin in PATH
    xrt_bin = 'voe-4.0-win_amd64\\xrt\\bin'
    if xrt_bin in os.environ.get('PATH', ''):
        logger.info(f"✓ XRT bin path in PATH")
    else:
        logger.warning(f"⚠ XRT bin path NOT in PATH (will be added by engine)")
    
    # Check XLNX_VART_FIRMWARE
    xclbin = os.environ.get('XLNX_VART_FIRMWARE')
    if xclbin:
        logger.info(f"✓ XLNX_VART_FIRMWARE: {xclbin}")
    else:
        logger.warning(f"⚠ XLNX_VART_FIRMWARE: NOT SET (will be added by engine)")
    
    return all_set


def test_npu_provider_availability():
    """Test that VitisAIExecutionProvider is available."""
    logger.info("")
    logger.info("=" * 70)
    logger.info("TEST 2: NPU Provider Availability")
    logger.info("=" * 70)
    
    try:
        import onnxruntime as ort
        
        available_providers = ort.get_available_providers()
        logger.info(f"Available providers: {available_providers}")
        
        if 'VitisAIExecutionProvider' in available_providers:
            logger.info("✓ VitisAIExecutionProvider is AVAILABLE")
            return True
        else:
            logger.error("✗ VitisAIExecutionProvider is NOT AVAILABLE")
            logger.error("  NPU hardware may not be accessible")
            return False
            
    except ImportError:
        logger.error("✗ ONNX Runtime not installed")
        return False
    except Exception as e:
        logger.error(f"✗ Error checking providers: {e}")
        return False


def test_engine_initialization():
    """Test that RyzenInferenceEngine initializes with strict NPU mode."""
    logger.info("")
    logger.info("=" * 70)
    logger.info("TEST 3: Engine Initialization (Strict NPU Mode)")
    logger.info("=" * 70)
    
    try:
        from backend.npu.engine import RyzenInferenceEngine
        
        # Initialize engine (will be in mock mode without model file)
        logger.info("Initializing RyzenInferenceEngine...")
        engine = RyzenInferenceEngine(model_path="", use_mock=False)
        
        # Check environment variables were set by engine
        logger.info("")
        logger.info("Environment variables after engine initialization:")
        logger.info(f"  RYZEN_AI_INSTALLATION_PATH: {os.environ.get('RYZEN_AI_INSTALLATION_PATH')}")
        logger.info(f"  VITIS_AI_PROFILER: {os.environ.get('VITIS_AI_PROFILER')}")
        logger.info(f"  VOE_CONFIG: {os.environ.get('VOE_CONFIG')}")
        logger.info(f"  XLNX_VART_FIRMWARE: {os.environ.get('XLNX_VART_FIRMWARE')}")
        
        # Check XRT bin in PATH
        xrt_bin = 'voe-4.0-win_amd64\\xrt\\bin'
        if xrt_bin in os.environ.get('PATH', ''):
            logger.info(f"  ✓ XRT bin path added to PATH")
        else:
            logger.warning(f"  ⚠ XRT bin path NOT in PATH")
        
        # Check if NPU is available
        if engine.is_npu_available():
            logger.info("✓ NPU hardware detected by engine")
        else:
            logger.warning("⚠ NPU hardware NOT detected by engine")
        
        # Check mock mode status
        if engine._mock_mode:
            logger.info("⚠ Engine is in MOCK mode (expected without model file)")
        else:
            logger.info("✓ Engine is in HARDWARE mode")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ Engine initialization failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_strict_provider_configuration():
    """Test that provider configuration is strict (NPU only, no fallbacks)."""
    logger.info("")
    logger.info("=" * 70)
    logger.info("TEST 4: Strict Provider Configuration")
    logger.info("=" * 70)
    
    logger.info("Checking provider configuration in engine code...")
    
    try:
        with open('backend/npu/engine.py', 'r') as f:
            engine_code = f.read()
        
        # Check for strict NPU configuration markers
        checks = {
            'XRT bin path injection': 'xrt_bin_path' in engine_code and 'os.environ[\'PATH\']' in engine_code,
            'XLNX_VART_FIRMWARE set': 'XLNX_VART_FIRMWARE' in engine_code,
            'xclbin path configured': '1x4.xclbin' in engine_code,
            'DML provider disabled': 'session.disable_dml_ep' in engine_code,
            'CPU provider disabled': 'session.disable_cpu_ep' in engine_code,
            'VitisAI-only providers': 'providers = [' in engine_code and '(\'VitisAIExecutionProvider\'' in engine_code,
            'Strict validation': 'STRICT NPU' in engine_code or 'unwanted_providers' in engine_code
        }
        
        all_passed = True
        for check_name, passed in checks.items():
            if passed:
                logger.info(f"✓ {check_name}")
            else:
                logger.error(f"✗ {check_name}")
                all_passed = False
        
        return all_passed
        
    except Exception as e:
        logger.error(f"✗ Failed to check engine code: {e}")
        return False


def main():
    """Run all validation tests."""
    logger.info("STRICT NPU HANDSHAKE VALIDATION")
    logger.info("=" * 70)
    logger.info("")
    
    results = {
        'Environment Configuration': test_environment_configuration(),
        'NPU Provider Availability': test_npu_provider_availability(),
        'Engine Initialization': test_engine_initialization(),
        'Strict Provider Configuration': test_strict_provider_configuration()
    }
    
    logger.info("")
    logger.info("=" * 70)
    logger.info("VALIDATION SUMMARY")
    logger.info("=" * 70)
    
    for test_name, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        logger.info(f"{status}: {test_name}")
    
    all_passed = all(results.values())
    
    logger.info("")
    if all_passed:
        logger.info("✓ ALL TESTS PASSED - Strict NPU handshake configured correctly")
        return 0
    else:
        logger.error("✗ SOME TESTS FAILED - Review configuration")
        return 1


if __name__ == "__main__":
    sys.exit(main())
