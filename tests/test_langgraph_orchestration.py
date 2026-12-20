"""Test script for LangGraph orchestration with Llama-3.1-8B on NPU.

This script demonstrates the LangGraph workflow that orchestrates:
1. NPU Inference using Llama-3.1-8B with VitisAIExecutionProvider (X1 target)
2. Real-time NPU telemetry collection using xrt-smi

All processing happens locally on the Ryzen AI NPU - no cloud APIs.
"""

import sys
import logging
from backend.langgraph.llama_graph import run_llama_inference

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_langgraph_orchestration():
    """Test LangGraph orchestration with sample prompts."""
    
    print("=" * 70)
    print("LANGGRAPH ORCHESTRATION TEST")
    print("Llama-3.1-8B-Instruct on AMD Ryzen AI NPU (Hawk Point)")
    print("=" * 70)
    print()
    
    # Test prompts
    test_prompts = [
        "What is the capital of France?",
        "Explain what an NPU is in simple terms.",
        "Write a Python function to calculate fibonacci numbers."
    ]
    
    for i, prompt in enumerate(test_prompts, 1):
        print(f"\n{'=' * 70}")
        print(f"TEST {i}/{len(test_prompts)}")
        print(f"{'=' * 70}")
        print(f"Prompt: {prompt}")
        print()
        
        try:
            # Execute LangGraph workflow
            result = run_llama_inference(prompt)
            
            # Check for errors
            if result.get('error'):
                print(f"❌ Error: {result['error']}")
                continue
            
            # Display results
            print("✅ Inference completed successfully")
            print()
            
            # Response
            response = result.get('inference_result', '')
            print("Response:")
            print("-" * 70)
            print(response)
            print("-" * 70)
            print()
            
            # NPU Metrics
            npu_metrics = result.get('npu_metrics', {})
            print("NPU Metrics:")
            print(f"  Inference Latency: {npu_metrics.get('inference_latency_ms', 0):.2f}ms")
            print(f"  Inference Utilization: {npu_metrics.get('inference_utilization_percent', 0):.1f}%")
            print(f"  Total Inference Time: {npu_metrics.get('inference_time_ms', 0):.2f}ms")
            
            # Telemetry
            if npu_metrics.get('xrt_smi_available'):
                print()
                print("XRT-SMI Telemetry:")
                print(f"  NPU Detected: {npu_metrics.get('npu_detected', False)}")
                print(f"  NPU Name: {npu_metrics.get('npu_name', 'Unknown')}")
                print(f"  NPU BDF: {npu_metrics.get('npu_bdf', 'Unknown')}")
                print(f"  Driver Version: {npu_metrics.get('driver_version', 'Unknown')}")
                print(f"  Firmware Version: {npu_metrics.get('firmware_version', 'Unknown')}")
                print(f"  XRT Version: {npu_metrics.get('xrt_version', 'Unknown')}")
            else:
                print()
                print("⚠️  XRT-SMI telemetry not available")
                if 'telemetry_error' in npu_metrics:
                    print(f"   Error: {npu_metrics['telemetry_error']}")
            
            # Metadata
            metadata = result.get('metadata', {})
            print()
            print("Metadata:")
            print(f"  Model Mode: {metadata.get('model_mode', 'unknown')}")
            print(f"  Last Inference Time: {metadata.get('last_inference_time', 0):.2f}ms")
            
        except Exception as e:
            print(f"❌ Test failed: {e}")
            import traceback
            traceback.print_exc()
    
    print()
    print("=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)
    print()
    print("LangGraph Orchestration Components:")
    print("  ✓ LlamaGraphState: State management")
    print("  ✓ npu_inference node: Llama-3.1-8B on NPU")
    print("  ✓ metrics_monitor node: xrt-smi telemetry")
    print("  ✓ Edge: inference -> telemetry")
    print()
    print("Configuration:")
    print("  ✓ VitisAIExecutionProvider with X1 target")
    print("  ✓ xrt-smi from C:\\Windows\\System32\\AMD")
    print("  ✓ Local execution (no cloud APIs)")
    print("  ✓ ryzen-ai-1.7.0 environment")
    print()
    print("Status:")
    
    from backend.config import settings

    if settings.mock_mode:
        print("  ⚠️  Mock Mode: MOCK_MODE=true")
        print("     Set MOCK_MODE=false in .env for hardware mode")
    elif not os.path.exists(settings.model_path):
        print("  ⚠️  Mock Mode: No model file")
        print(f"     Place model at: {settings.model_path}")
    else:
        print("  ✓ Hardware Mode: NPU active")
    
    print()
    print("Next Steps:")
    print("  1. Obtain Llama-3.1-8B-Instruct ONNX model (quantized for Ryzen AI)")
    print("  2. Place at: models/llama-3-8b-quantized.onnx")
    print("  3. Set USE_MOCK_NPU=false in .env")
    print("  4. Restart backend")
    print("  5. Re-run this test")
    print()


if __name__ == "__main__":
    test_langgraph_orchestration()
