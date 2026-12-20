"""Simple NPU metrics test script.

This script demonstrates NPU metrics collection using the RyzenInferenceEngine
in mock mode (since real NPU hardware may not be available).
"""

import sys
import time
from backend.npu.engine import RyzenInferenceEngine

def test_npu_metrics():
    """Test NPU metrics collection."""
    print("=" * 70)
    print("AMD Ryzen AI NPU Metrics Test")
    print("=" * 70)
    print()
    
    # Initialize engine in mock mode
    print("Initializing RyzenInferenceEngine (mock mode)...")
    engine = RyzenInferenceEngine(use_mock=True)
    print(f"✓ Engine initialized in {'MOCK' if engine._mock_mode else 'REAL'} mode")
    print()
    
    # Test prompts
    test_prompts = [
        "Analyze this error: HTTP 500 Internal Server Error",
        "Generate a fix for NullPointerException",
        "Review this log entry for issues"
    ]
    
    print("Running inference tests...")
    print("-" * 70)
    
    all_metrics = []
    
    for i, prompt in enumerate(test_prompts, 1):
        print(f"\nTest {i}/3: {prompt[:50]}...")
        
        # Run inference
        start_time = time.time()
        response, npu_stats = engine.run_inference(prompt)
        elapsed = time.time() - start_time
        
        # Display results
        print(f"  Response: {response[:80]}...")
        print(f"  Latency: {npu_stats['latency_ms']:.2f} ms")
        print(f"  NPU Utilization: {npu_stats['utilization_percent']:.1f}%")
        print(f"  Total Time: {elapsed*1000:.2f} ms")
        
        all_metrics.append(npu_stats)
        
        # Small delay between tests
        time.sleep(0.5)
    
    print()
    print("-" * 70)
    print("NPU METRICS SUMMARY")
    print("-" * 70)
    
    # Calculate averages
    avg_latency = sum(m['latency_ms'] for m in all_metrics) / len(all_metrics)
    avg_util = sum(m['utilization_percent'] for m in all_metrics) / len(all_metrics)
    min_latency = min(m['latency_ms'] for m in all_metrics)
    max_latency = max(m['latency_ms'] for m in all_metrics)
    
    print(f"Total Inferences: {len(all_metrics)}")
    print(f"Average Latency: {avg_latency:.2f} ms")
    print(f"Min Latency: {min_latency:.2f} ms")
    print(f"Max Latency: {max_latency:.2f} ms")
    print(f"Average NPU Utilization: {avg_util:.1f}%")
    print()
    
    # Display metrics matrix
    print("DETAILED METRICS MATRIX")
    print("-" * 70)
    print(f"{'Test':<6} {'Latency (ms)':<15} {'Utilization (%)':<18} {'Status':<10}")
    print("-" * 70)
    
    for i, metrics in enumerate(all_metrics, 1):
        status = "✓ OK" if metrics['latency_ms'] < 1000 else "⚠ SLOW"
        print(f"{i:<6} {metrics['latency_ms']:<15.2f} {metrics['utilization_percent']:<18.1f} {status:<10}")
    
    print("-" * 70)
    print()
    
    # Performance assessment
    print("PERFORMANCE ASSESSMENT")
    print("-" * 70)
    
    if avg_latency < 200:
        perf_rating = "EXCELLENT"
        perf_icon = "🟢"
    elif avg_latency < 400:
        perf_rating = "GOOD"
        perf_icon = "🟡"
    else:
        perf_rating = "ACCEPTABLE"
        perf_icon = "🟠"
    
    print(f"{perf_icon} Overall Performance: {perf_rating}")
    print(f"   Average Response Time: {avg_latency:.2f} ms")
    print(f"   NPU Efficiency: {avg_util:.1f}%")
    
    if engine._mock_mode:
        print()
        print("ℹ️  Note: Running in MOCK mode (simulated NPU)")
        print("   For real NPU metrics, set USE_MOCK_NPU=false in .env")
        print("   and ensure AMD Ryzen AI hardware is available.")
    
    print()
    print("=" * 70)
    print("Test completed successfully!")
    print("=" * 70)
    
    return 0

if __name__ == "__main__":
    try:
        sys.exit(test_npu_metrics())
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
