"""Script to wake up NPU telemetry and populate dashboard with real metrics.

This script runs sustained inferences on the NPU to activate telemetry collection
and populate the dashboard with live utilization and latency data.
"""

import os
import sys
import time
import requests
from pathlib import Path

# Set environment variables BEFORE importing anything
os.environ['RYZEN_AI_INSTALLATION_PATH'] = 'C:\\Program Files\\RyzenAI\\1.7.0'
os.environ['VITIS_AI_PROFILER'] = '1'
os.environ['VOE_CONFIG'] = 'C:\\Program Files\\RyzenAI\\1.7.0\\voe-4.0-win_amd64\\vaip_config.json'

print("=" * 70)
print("NPU TELEMETRY WAKE-UP SCRIPT")
print("=" * 70)
print()
print("Environment Configuration:")
print(f"  RYZEN_AI_INSTALLATION_PATH: {os.environ['RYZEN_AI_INSTALLATION_PATH']}")
print(f"  VITIS_AI_PROFILER: {os.environ['VITIS_AI_PROFILER']}")
print(f"  VOE_CONFIG: {os.environ['VOE_CONFIG']}")
print()

# Check if backend is running
print("Checking backend status...")
try:
    response = requests.get("http://localhost:8000/docs", timeout=5)
    if response.status_code == 200:
        print("✓ Backend is running at http://localhost:8000")
    else:
        print(f"⚠️  Backend returned status code: {response.status_code}")
except requests.exceptions.ConnectionError:
    print("❌ Backend is not running!")
    print("   Please start the backend first:")
    print("   conda activate ryzen-ai-1.7.0")
    print("   python -m uvicorn backend.api.main:app --reload")
    sys.exit(1)
except Exception as e:
    print(f"❌ Error checking backend: {e}")
    sys.exit(1)

print()

# Check if we have a sample log file
log_file = "examples/sample_error.log"
if not Path(log_file).exists():
    print(f"⚠️  Sample log file not found: {log_file}")
    print("   Creating a sample log file...")
    
    # Create sample log with errors
    sample_log_content = """2024-01-15 10:23:45 INFO Starting application
2024-01-15 10:23:46 INFO Database connection established
2024-01-15 10:24:12 ERROR HTTP 500 Internal Server Error at /api/users
2024-01-15 10:24:12 ERROR Traceback (most recent call last):
2024-01-15 10:24:12 ERROR   File "api/users.py", line 45, in get_user
2024-01-15 10:24:12 ERROR     user = db.query(User).filter(User.id == user_id).first()
2024-01-15 10:24:12 ERROR AttributeError: 'NoneType' object has no attribute 'query'
2024-01-15 10:24:13 INFO Request completed with status 500
2024-01-15 10:25:00 INFO New request received
2024-01-15 10:25:01 ERROR Database connection lost
2024-01-15 10:25:01 ERROR Failed to execute query: connection timeout
"""
    
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    with open(log_file, 'w') as f:
        f.write(sample_log_content)
    
    print(f"✓ Created sample log file: {log_file}")

print()
print("=" * 70)
print("RUNNING SUSTAINED INFERENCE LOOP")
print("=" * 70)
print()
print("This will run 100 inferences to wake up NPU telemetry...")
print("Each inference will analyze the sample log file.")
print()

# Run sustained monitoring loop
num_inferences = 100
successful_inferences = 0
failed_inferences = 0
total_latency = 0
npu_metrics_collected = []

print(f"Starting {num_inferences} inferences...")
print()

for i in range(1, num_inferences + 1):
    try:
        # Call the monitoring endpoint
        start_time = time.time()
        
        response = requests.post(
            "http://localhost:8000/start-monitoring",
            json={"log_path": log_file},
            timeout=30
        )
        
        end_time = time.time()
        request_latency = (end_time - start_time) * 1000
        
        if response.status_code == 200:
            result = response.json()
            successful_inferences += 1
            
            # Extract NPU metrics if available
            if 'npu_stats' in result and result['npu_stats']:
                npu_stats = result['npu_stats']
                npu_metrics_collected.append(npu_stats)
                
                latency_ms = npu_stats.get('latency_ms', 0)
                utilization = npu_stats.get('utilization_percent', 0)
                total_latency += latency_ms
                
                # Print progress every 10 inferences
                if i % 10 == 0:
                    avg_latency = total_latency / successful_inferences if successful_inferences > 0 else 0
                    print(f"[{i}/{num_inferences}] ✓ Latency: {latency_ms:.2f}ms, "
                          f"Utilization: {utilization:.1f}%, "
                          f"Avg: {avg_latency:.2f}ms")
            else:
                if i % 10 == 0:
                    print(f"[{i}/{num_inferences}] ⚠️  No NPU metrics in response (mock mode?)")
        else:
            failed_inferences += 1
            if i % 10 == 0:
                print(f"[{i}/{num_inferences}] ❌ Request failed: {response.status_code}")
    
    except requests.exceptions.Timeout:
        failed_inferences += 1
        if i % 10 == 0:
            print(f"[{i}/{num_inferences}] ❌ Request timeout")
    
    except Exception as e:
        failed_inferences += 1
        if i % 10 == 0:
            print(f"[{i}/{num_inferences}] ❌ Error: {e}")
    
    # Small delay between requests
    time.sleep(0.1)

print()
print("=" * 70)
print("INFERENCE LOOP COMPLETE")
print("=" * 70)
print()

# Print summary
print("Summary:")
print(f"  Total inferences: {num_inferences}")
print(f"  Successful: {successful_inferences}")
print(f"  Failed: {failed_inferences}")
print(f"  Success rate: {(successful_inferences/num_inferences)*100:.1f}%")
print()

if npu_metrics_collected:
    print("NPU Metrics Collected:")
    print(f"  Total metrics: {len(npu_metrics_collected)}")
    
    # Calculate statistics
    latencies = [m['latency_ms'] for m in npu_metrics_collected]
    utilizations = [m['utilization_percent'] for m in npu_metrics_collected]
    
    avg_latency = sum(latencies) / len(latencies)
    min_latency = min(latencies)
    max_latency = max(latencies)
    
    avg_util = sum(utilizations) / len(utilizations)
    min_util = min(utilizations)
    max_util = max(utilizations)
    
    print(f"  Latency (ms):")
    print(f"    Average: {avg_latency:.2f}")
    print(f"    Min: {min_latency:.2f}")
    print(f"    Max: {max_latency:.2f}")
    print(f"  Utilization (%):")
    print(f"    Average: {avg_util:.1f}")
    print(f"    Min: {min_util:.1f}")
    print(f"    Max: {max_util:.1f}")
    print()
    
    # Check if metrics look like mock data
    if 100 <= avg_latency <= 500 and 40 <= avg_util <= 80:
        print("⚠️  WARNING: Metrics appear to be MOCK data!")
        print("   Latency range (100-500ms) and utilization range (40-80%)")
        print("   suggest the system is still in mock mode.")
        print()
        print("   This means:")
        print("   - No actual model file is loaded")
        print("   - NPU hardware is not being used")
        print("   - System is simulating metrics")
        print()
        print("   To fix:")
        print("   1. Provide a real ONNX model file")
        print("   2. Update model_path in the engine initialization")
        print("   3. Restart the backend")
    else:
        print("✓ Metrics appear to be REAL NPU data!")
        print("  The system is using actual NPU hardware.")
else:
    print("❌ NO NPU metrics collected!")
    print("   The system is likely in mock mode or not using NPU hardware.")
    print()
    print("   Possible reasons:")
    print("   1. No model file is loaded (engine falls back to mock mode)")
    print("   2. VitisAIExecutionProvider is not active")
    print("   3. NPU hardware is not accessible")
    print()
    print("   Check:")
    print("   - Backend logs for 'Mock mode' messages")
    print("   - Model file exists and is valid ONNX format")
    print("   - VitisAIExecutionProvider is in active providers")

print()
print("=" * 70)
print("Dashboard Status:")
print("  URL: http://localhost:8501")
print("  The dashboard should now show the collected metrics")
print("  (if any real NPU metrics were collected)")
print("=" * 70)
