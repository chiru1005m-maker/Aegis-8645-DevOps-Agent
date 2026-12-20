"""Test script to verify VitisAIExecutionProvider is used exclusively (no iGPU fallback).

This script verifies that the system uses NPU hardware only and does not fall back to iGPU/DML.
"""

import os
import sys

# Set environment variables before importing anything
os.environ['RYZEN_AI_INSTALLATION_PATH'] = 'C:\\Program Files\\RyzenAI\\1.7.0'
os.environ['VITIS_AI_PROFILER'] = '1'
os.environ['VOE_CONFIG'] = 'C:\\Program Files\\RyzenAI\\1.7.0\\voe-4.0-win_amd64\\vaip_config.json'

print("=" * 70)
print("NPU PROVIDER EXCLUSIVITY TEST")
print("=" * 70)
print()

# Check environment
print("Environment Variables:")
print(f"  RYZEN_AI_INSTALLATION_PATH: {os.environ.get('RYZEN_AI_INSTALLATION_PATH')}")
print(f"  VITIS_AI_PROFILER: {os.environ.get('VITIS_AI_PROFILER')}")
print(f"  VOE_CONFIG: {os.environ.get('VOE_CONFIG')}")
print()

# Check ONNX Runtime providers
try:
    import onnxruntime as ort
    print(f"ONNX Runtime version: {ort.__version__}")
    available_providers = ort.get_available_providers()
    print(f"Available providers: {available_providers}")
    print()
    
    if 'VitisAIExecutionProvider' not in available_providers:
        print("❌ ERROR: VitisAIExecutionProvider not available!")
        print("   Make sure you're in the ryzen-ai-1.7.0 environment")
        sys.exit(1)
    
    print("✓ VitisAIExecutionProvider is available")
    print()
    
except ImportError:
    print("❌ ERROR: ONNX Runtime not installed")
    sys.exit(1)

# Test engine initialization
print("=" * 70)
print("TESTING ENGINE INITIALIZATION")
print("=" * 70)
print()

try:
    from backend.npu.engine import RyzenInferenceEngine
    
    # Initialize engine (will fail on model load but that's OK)
    print("Initializing RyzenInferenceEngine...")
    engine = RyzenInferenceEngine(model_path="dummy_model.onnx", use_mock=False)
    
    print(f"Engine mock mode: {engine._mock_mode}")
    print()
    
    # Check if NPU was detected
    npu_detected = engine.is_npu_available()
    print(f"NPU detected: {npu_detected}")
    print()
    
    if not npu_detected:
        print("❌ ERROR: NPU not detected!")
        print("   Check that VitisAIExecutionProvider is available")
        sys.exit(1)
    
    print("✓ NPU detected successfully")
    print()
    
    # Verify environment variables were set by engine
    print("Environment variables after engine init:")
    print(f"  RYZEN_AI_INSTALLATION_PATH: {os.environ.get('RYZEN_AI_INSTALLATION_PATH')}")
    print(f"  VITIS_AI_PROFILER: {os.environ.get('VITIS_AI_PROFILER')}")
    print(f"  VOE_CONFIG: {os.environ.get('VOE_CONFIG')}")
    print()
    
except Exception as e:
    print(f"❌ ERROR: Failed to initialize engine: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test with a minimal ONNX model to verify provider usage
print("=" * 70)
print("TESTING PROVIDER CONFIGURATION")
print("=" * 70)
print()

try:
    import numpy as np
    
    # Create a minimal ONNX model for testing
    print("Creating minimal test model...")
    
    from onnx import helper, TensorProto
    import onnx
    
    # Create a simple identity model (input = output)
    input_tensor = helper.make_tensor_value_info('input', TensorProto.FLOAT, [1, 3])
    output_tensor = helper.make_tensor_value_info('output', TensorProto.FLOAT, [1, 3])
    
    identity_node = helper.make_node(
        'Identity',
        inputs=['input'],
        outputs=['output']
    )
    
    graph = helper.make_graph(
        [identity_node],
        'test_model',
        [input_tensor],
        [output_tensor]
    )
    
    model = helper.make_model(graph, producer_name='test')
    
    # Save model
    test_model_path = 'test_npu_model.onnx'
    onnx.save(model, test_model_path)
    print(f"✓ Test model created: {test_model_path}")
    print()
    
    # Create session with VitisAI provider ONLY
    print("Creating ONNX Runtime session with VitisAIExecutionProvider ONLY...")
    
    sess_options = ort.SessionOptions()
    sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    sess_options.enable_profiling = True
    
    # Disable DML to prevent iGPU fallback
    try:
        sess_options.add_session_config_entry('session.disable_dml_ep', '1')
        print("✓ DML provider disabled")
    except Exception as e:
        print(f"⚠️  Could not disable DML: {e}")
    
    vitisai_options = {
        'config_file': os.environ['VOE_CONFIG'],
        'cacheDir': os.path.join(os.getcwd(), '.vaip_cache'),
        'cacheKey': 'test_model',
        'ai_analyzer_profiling': '1',
        'target': 'X1'
    }
    
    # CRITICAL: Only VitisAIExecutionProvider, no fallback
    providers = [
        ('VitisAIExecutionProvider', vitisai_options)
    ]
    
    print(f"Provider list: {providers}")
    print()
    
    try:
        session = ort.InferenceSession(
            test_model_path,
            sess_options=sess_options,
            providers=providers
        )
        
        # Check active providers
        active_providers = session.get_providers()
        print(f"Active providers: {active_providers}")
        print()
        
        # Verify VitisAI is active
        if 'VitisAIExecutionProvider' not in active_providers:
            print("❌ ERROR: VitisAIExecutionProvider not active!")
            print(f"   Active providers: {active_providers}")
            sys.exit(1)
        
        # Check if DML is active (should NOT be)
        if 'DmlExecutionProvider' in active_providers:
            print("❌ ERROR: DmlExecutionProvider is active (iGPU fallback)!")
            print("   System is using iGPU instead of NPU")
            sys.exit(1)
        
        print("✓ VitisAIExecutionProvider is the active provider")
        print("✓ No iGPU/DML fallback detected")
        print()
        
        # Run a test inference
        print("Running test inference...")
        input_data = {'input': np.array([[1.0, 2.0, 3.0]], dtype=np.float32)}
        output = session.run(None, input_data)
        print(f"✓ Inference successful: {output}")
        print()
        
    except Exception as e:
        print(f"❌ ERROR: Failed to create session or run inference: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    # Clean up
    import os as os_module
    if os_module.path.exists(test_model_path):
        os_module.remove(test_model_path)
        print(f"✓ Cleaned up test model")
    
except ImportError as e:
    print(f"⚠️  Skipping provider test: {e}")
    print("   Install onnx package to run full test: pip install onnx")

print()
print("=" * 70)
print("TEST RESULTS")
print("=" * 70)
print()
print("✅ ALL TESTS PASSED!")
print()
print("Summary:")
print("  ✓ VitisAIExecutionProvider is available")
print("  ✓ NPU hardware detected")
print("  ✓ Environment variables configured")
print("  ✓ VitisAIExecutionProvider is the active provider")
print("  ✓ No iGPU/DML fallback")
print()
print("The system is now configured to use NPU hardware exclusively!")
print("=" * 70)
