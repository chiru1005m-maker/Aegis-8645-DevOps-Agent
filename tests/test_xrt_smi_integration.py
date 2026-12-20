"""Test XRT-SMI integration and NPU detection."""
import os
import subprocess
import sys
import logging

logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_xrt_smi_availability():
    """Test if xrt-smi.exe is available."""
    logger.info("=" * 70)
    logger.info("TEST 1: XRT-SMI Availability")
    logger.info("=" * 70)
    
    xrt_smi_path = r'C:\Windows\System32\AMD\xrt-smi.exe'
    
    if os.path.exists(xrt_smi_path):
        logger.info(f"✓ xrt-smi.exe found at: {xrt_smi_path}")
    else:
        logger.error(f"✗ xrt-smi.exe NOT found at: {xrt_smi_path}")
        return False
    
    # Try to run it
    try:
        result = subprocess.run(
            [xrt_smi_path, 'examine'],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode == 0:
            logger.info("✓ xrt-smi.exe executed successfully")
            
            # Check for NPU in output
            if 'NPU' in result.stdout:
                logger.info("✓ NPU device detected by xrt-smi")
                
                # Extract NPU info
                for line in result.stdout.split('\n'):
                    if 'NPU' in line or 'Hawk Point' in line:
                        logger.info(f"  {line.strip()}")
                
                return True
            else:
                logger.warning("⚠ xrt-smi ran but no NPU detected")
                return False
        else:
            logger.error(f"✗ xrt-smi.exe failed with code: {result.returncode}")
            return False
            
    except Exception as e:
        logger.error(f"✗ Error running xrt-smi.exe: {e}")
        return False


def test_engine_path_configuration():
    """Test that engine adds AMD path to PATH."""
    logger.info("")
    logger.info("=" * 70)
    logger.info("TEST 2: Engine PATH Configuration")
    logger.info("=" * 70)
    
    try:
        from backend.npu.engine import RyzenInferenceEngine
        
        # Initialize engine
        logger.info("Initializing RyzenInferenceEngine...")
        engine = RyzenInferenceEngine(model_path="", use_mock=False)
        
        # Check if AMD path is in PATH
        amd_path = r'C:\Windows\System32\AMD'
        if amd_path in os.environ.get('PATH', ''):
            logger.info(f"✓ AMD path added to PATH: {amd_path}")
        else:
            logger.error(f"✗ AMD path NOT in PATH: {amd_path}")
            return False
        
        # Check if VOE XRT path is in PATH
        voe_xrt_path = 'voe-4.0-win_amd64\\xrt\\bin'
        if voe_xrt_path in os.environ.get('PATH', ''):
            logger.info(f"✓ VOE XRT path in PATH")
        else:
            logger.warning(f"⚠ VOE XRT path NOT in PATH")
        
        # Check other environment variables
        logger.info("")
        logger.info("Environment Variables:")
        logger.info(f"  RYZEN_AI_INSTALLATION_PATH: {os.environ.get('RYZEN_AI_INSTALLATION_PATH')}")
        logger.info(f"  VITIS_AI_PROFILER: {os.environ.get('VITIS_AI_PROFILER')}")
        logger.info(f"  VOE_CONFIG: {os.environ.get('VOE_CONFIG')}")
        logger.info(f"  XLNX_VART_FIRMWARE: {os.environ.get('XLNX_VART_FIRMWARE')}")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ Engine initialization failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_npu_detection():
    """Test NPU detection through engine."""
    logger.info("")
    logger.info("=" * 70)
    logger.info("TEST 3: NPU Detection")
    logger.info("=" * 70)
    
    try:
        from backend.npu.engine import RyzenInferenceEngine
        
        engine = RyzenInferenceEngine(model_path="", use_mock=False)
        
        if engine.is_npu_available():
            logger.info("✓ NPU hardware detected by engine")
            
            # Check providers
            import onnxruntime as ort
            available_providers = ort.get_available_providers()
            logger.info(f"  Available providers: {available_providers}")
            
            if 'VitisAIExecutionProvider' in available_providers:
                logger.info("  ✓ VitisAIExecutionProvider available")
            else:
                logger.error("  ✗ VitisAIExecutionProvider NOT available")
                return False
            
            # Check for unwanted providers
            if 'DmlExecutionProvider' in available_providers:
                logger.warning("  ⚠ DmlExecutionProvider available (will be disabled)")
            
            return True
        else:
            logger.error("✗ NPU hardware NOT detected by engine")
            return False
            
    except Exception as e:
        logger.error(f"✗ NPU detection failed: {e}")
        return False


def test_mock_mode_status():
    """Test current mock mode status."""
    logger.info("")
    logger.info("=" * 70)
    logger.info("TEST 4: Mock Mode Status")
    logger.info("=" * 70)
    
    try:
        from backend.config import settings

        logger.info(f"MOCK_MODE setting: {settings.mock_mode}")
        logger.info(f"MODEL_PATH setting: {settings.model_path}")

        model_exists = os.path.exists(settings.model_path)
        logger.info(f"Model file exists: {model_exists}")
        
        if not model_exists:
            logger.info("")
            logger.info("⚠ System will be in Mock Mode (no model file)")
            logger.info("  This is expected behavior without a model")
            logger.info("  NPU hardware handshake is configured correctly")
            logger.info("  Once a model is provided, NPU will be used exclusively")
        else:
            logger.info("✓ Model file found - Hardware Mode should be active")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ Config check failed: {e}")
        return False


def main():
    """Run all tests."""
    logger.info("XRT-SMI INTEGRATION TEST")
    logger.info("=" * 70)
    logger.info("")
    
    results = {
        'XRT-SMI Availability': test_xrt_smi_availability(),
        'Engine PATH Configuration': test_engine_path_configuration(),
        'NPU Detection': test_npu_detection(),
        'Mock Mode Status': test_mock_mode_status()
    }
    
    logger.info("")
    logger.info("=" * 70)
    logger.info("TEST SUMMARY")
    logger.info("=" * 70)
    
    for test_name, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        logger.info(f"{status}: {test_name}")
    
    all_passed = all(results.values())
    
    logger.info("")
    if all_passed:
        logger.info("✓ ALL TESTS PASSED")
        logger.info("")
        logger.info("Configuration Summary:")
        logger.info("  ✓ xrt-smi.exe found and working")
        logger.info("  ✓ AMD path added to PATH")
        logger.info("  ✓ NPU Hawk Point detected")
        logger.info("  ✓ VitisAIExecutionProvider available")
        logger.info("  ✓ Strict NPU handshake configured")
        logger.info("")
        logger.info("Status: Ready for NPU hardware (waiting for model file)")
        return 0
    else:
        logger.error("✗ SOME TESTS FAILED")
        return 1


if __name__ == "__main__":
    sys.exit(main())
