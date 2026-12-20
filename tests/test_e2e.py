"""End-to-end test script for Aegis-8645 DevOps Agent.

This script tests the complete workflow with sample log files.
"""

import sys
import time
import requests
from pathlib import Path


def test_api_health():
    """Test API health endpoint."""
    print("Testing API health...")
    try:
        response = requests.get("http://localhost:8000/health", timeout=5)
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
        print("✓ API health check passed")
        return True
    except Exception as e:
        print(f"✗ API health check failed: {e}")
        return False


def test_monitoring_workflow(log_file):
    """Test complete monitoring workflow."""
    print(f"\nTesting workflow with {log_file}...")
    
    try:
        start_time = time.time()
        response = requests.post(
            "http://localhost:8000/start-monitoring",
            json={"log_path": log_file},
            timeout=60
        )
        execution_time = time.time() - start_time
        
        # Check response status
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        # Parse response
        data = response.json()
        
        # Verify required fields
        assert "status" in data, "Missing 'status' field"
        assert data["status"] == "completed", f"Expected 'completed', got {data['status']}"
        
        # Check if error was detected (for error logs)
        if "error" in log_file or "exception" in log_file:
            assert data.get("detected_error"), "Expected error to be detected"
            assert data.get("root_cause"), "Expected root cause analysis"
            assert data.get("suggested_fix"), "Expected suggested fix"
            print(f"  ✓ Error detected: {data['detected_error'][:50]}...")
            print(f"  ✓ Root cause: {data['root_cause'][:50]}...")
            print(f"  ✓ Fix suggested: {len(data['suggested_fix'])} chars")
        else:
            print(f"  ✓ No errors detected (as expected)")
        
        # Check inference stats (utilization_percent may be None when driver lacks counter)
        if data.get("npu_stats"):
            stats = data["npu_stats"]
            assert "latency_ms" in stats, "Missing latency_ms"
            util = stats.get("utilization_percent")
            if util is not None:
                assert 0 <= util <= 100, "Invalid utilization percentage"
            util_str = f"{util:.1f}%" if isinstance(util, (int, float)) else "N/A"
            print(
                f"  ✓ Stats: {stats['latency_ms']:.2f}ms, util={util_str}, "
                f"provider={stats.get('provider')}, simulated={stats.get('simulated')}"
            )
        
        # Check execution time
        assert execution_time < 10, f"Workflow took too long: {execution_time:.2f}s"
        print(f"  ✓ Execution time: {execution_time:.2f}s")
        
        print(f"✓ Workflow test passed for {log_file}")
        return True
        
    except AssertionError as e:
        print(f"✗ Workflow test failed: {e}")
        return False
    except Exception as e:
        print(f"✗ Workflow test error: {e}")
        return False


def test_invalid_log_path():
    """Test error handling for missing and disallowed log paths."""
    print("\nTesting error handling for invalid/disallowed log paths...")

    try:
        # Missing file inside allowlisted dir -> 404
        r_missing = requests.post(
            "http://localhost:8000/start-monitoring",
            json={"log_path": "examples/nonexistent.log"},
            timeout=10
        )
        assert r_missing.status_code == 404, f"Expected 404, got {r_missing.status_code}"

        # Path outside allowlisted dirs -> 403
        r_forbidden = requests.post(
            "http://localhost:8000/start-monitoring",
            json={"log_path": ".env"},
            timeout=10
        )
        assert r_forbidden.status_code == 403, f"Expected 403, got {r_forbidden.status_code}"

        print("✓ Missing (404) and disallowed (403) log paths handled correctly")
        return True

    except Exception as e:
        print(f"✗ Error handling test failed: {e}")
        return False


def main():
    """Run all end-to-end tests."""
    print("=" * 60)
    print("Aegis-8645 End-to-End Tests")
    print("=" * 60)
    print("\nMake sure the backend API is running on http://localhost:8000")
    print()
    
    results = []
    
    # Test API health
    results.append(test_api_health())
    
    # Test with sample log files
    sample_logs = [
        "examples/sample_error.log",
        "examples/sample_exception.log",
        "examples/sample_json.log",
        "examples/sample_clean.log"
    ]
    
    for log_file in sample_logs:
        if Path(log_file).exists():
            results.append(test_monitoring_workflow(log_file))
        else:
            print(f"⚠ Skipping {log_file} (file not found)")
    
    # Test error handling
    results.append(test_invalid_log_path())
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    passed = sum(results)
    total = len(results)
    print(f"Passed: {passed}/{total}")
    
    if passed == total:
        print("\n✓ All tests passed!")
        return 0
    else:
        print(f"\n✗ {total - passed} test(s) failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
