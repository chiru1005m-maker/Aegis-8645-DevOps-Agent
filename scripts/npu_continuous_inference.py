"""Continuous NPU Inference Script for Telemetry Population.

This script runs continuous inference on AMD Ryzen AI NPU to populate
telemetry data and verify NPU metrics are being collected properly.
"""

import argparse
import time
import logging
import os
import json
import numpy as np
from pathlib import Path
from datetime import datetime
from typing import Dict, List

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class NPUTelemetryMonitor:
    """Monitor for continuous NPU inference and telemetry collection."""
    
    def __init__(self, model_path: str, use_npu: bool = True):
        """Initialize NPU telemetry monitor.
        
        Args:
            model_path: Path to ONNX model file
            use_npu: Whether to use NPU (VitisAI) or CPU
        """
        self.model_path = model_path
        self.use_npu = use_npu
        self.session = None
        self.metrics_history: List[Dict] = []
        
    def setup_session(self):
        """Setup ONNX Runtime session with VitisAI provider."""
        try:
            import onnxruntime as ort
            
            logger.info("Setting up ONNX Runtime session...")
            
            # FIX 3.7: Inject environment variables before session creation
            os.environ['RYZEN_AI_INSTALLATION_PATH'] = os.getenv(
                'RYZEN_AI_INSTALLATION_PATH',
                'C:\\Program Files\\RyzenAI\\1.7.0'
            )
            os.environ['VITIS_AI_PROFILER'] = '1'
            
            ryzen_ai_path = os.environ['RYZEN_AI_INSTALLATION_PATH']
            
            # STRICT NPU HANDSHAKE: Add XRT bin paths to system PATH
            # Add VOE XRT bin path
            xrt_bin_path = os.path.join(ryzen_ai_path, 'voe-4.0-win_amd64', 'xrt', 'bin')
            if xrt_bin_path not in os.environ.get('PATH', ''):
                os.environ['PATH'] = f"{xrt_bin_path};{os.environ.get('PATH', '')}"
                logger.info(f"Added VOE XRT bin to PATH: {xrt_bin_path}")
            
            # Add Windows System32 AMD path (xrt-smi.exe location)
            amd_system_path = r'C:\Windows\System32\AMD'
            if amd_system_path not in os.environ.get('PATH', ''):
                os.environ['PATH'] = f"{amd_system_path};{os.environ.get('PATH', '')}"
                logger.info(f"Added AMD system path to PATH: {amd_system_path}")
            
            voe_config_path = os.path.join(ryzen_ai_path, 'voe-4.0-win_amd64', 'vaip_config.json')
            os.environ['VOE_CONFIG'] = voe_config_path
            
            # STRICT NPU HANDSHAKE: Point to specific xclbin file
            xclbin_path = os.path.join(ryzen_ai_path, 'voe-4.0-win_amd64', '1x4.xclbin')
            os.environ['XLNX_VART_FIRMWARE'] = xclbin_path
            logger.info(f"XLNX_VART_FIRMWARE set to: {xclbin_path}")
            
            logger.info(f"RYZEN_AI_INSTALLATION_PATH: {os.environ['RYZEN_AI_INSTALLATION_PATH']}")
            logger.info(f"VITIS_AI_PROFILER: {os.environ['VITIS_AI_PROFILER']}")
            logger.info(f"VOE_CONFIG: {os.environ['VOE_CONFIG']}")
            
            # Configure session options
            sess_options = ort.SessionOptions()
            sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            sess_options.enable_profiling = True
            
            # Set log level
            sess_options.log_severity_level = 2  # Warning
            
            # STRICT NPU HANDSHAKE: Disable ALL fallback providers
            if self.use_npu:
                try:
                    sess_options.add_session_config_entry('session.disable_dml_ep', '1')
                    sess_options.add_session_config_entry('session.disable_cpu_ep', '1')
                    logger.info("Disabled DML and CPU execution providers - NPU ONLY mode")
                except Exception as e:
                    logger.warning(f"Could not disable fallback providers: {e}")
            
            if self.use_npu:
                # Configure VitisAI Execution Provider for Ryzen AI NPU
                # STRICT NPU HANDSHAKE: Point to specific xclbin file
                xclbin_path = os.path.join(ryzen_ai_path, 'voe-4.0-win_amd64', '1x4.xclbin')
                
                vitisai_options = {
                    'config_file': os.environ['VOE_CONFIG'],
                    'cacheDir': os.path.join(os.getcwd(), '.vaip_cache'),
                    'cacheKey': f'telemetry_{datetime.now().strftime("%Y%m%d")}',
                    'ai_analyzer_profiling': '1',  # Enable NPU profiling
                    'target': 'X1',  # Ryzen AI target
                    'xclbin': xclbin_path  # Explicit xclbin file for NPU hardware
                }
                
                # STRICT NPU HANDSHAKE: VitisAIExecutionProvider ONLY - NO FALLBACKS
                providers = [
                    ('VitisAIExecutionProvider', vitisai_options)
                ]
                
                logger.info(f"VitisAI options: {vitisai_options}")
                logger.info("STRICT NPU MODE: VitisAIExecutionProvider ONLY (no CPU, no DML, no iGPU)")
            else:
                providers = ['CPUExecutionProvider']
            
            # Create inference session
            self.session = ort.InferenceSession(
                self.model_path,
                sess_options=sess_options,
                providers=providers
            )
            
            # Verify providers
            active_providers = self.session.get_providers()
            logger.info(f"Active providers after session creation: {active_providers}")
            
            if self.use_npu:
                if 'VitisAIExecutionProvider' not in active_providers:
                    logger.error("CRITICAL: VitisAI provider NOT active!")
                    logger.error("NPU hardware handshake FAILED")
                else:
                    # Check for unwanted fallback providers
                    unwanted_providers = ['DmlExecutionProvider', 'CPUExecutionProvider']
                    found_unwanted = [p for p in unwanted_providers if p in active_providers]
                    if found_unwanted:
                        logger.warning(f"WARNING: Fallback providers detected: {found_unwanted}")
                        logger.warning("System may be using iGPU/CPU instead of NPU")
                    else:
                        logger.info("✓ STRICT NPU MODE CONFIRMED: No fallback providers active")
                        logger.info("✓ NPU hardware handshake complete")
            
            # Get model info
            inputs = self.session.get_inputs()
            outputs = self.session.get_outputs()
            
            logger.info(f"Model inputs: {[i.name for i in inputs]}")
            logger.info(f"Model outputs: {[o.name for o in outputs]}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to setup session: {e}")
            return False
    
    def generate_dummy_input(self) -> Dict[str, np.ndarray]:
        """Generate dummy input for the model.
        
        Returns:
            Dictionary of input tensors
        """
        inputs = {}
        for input_meta in self.session.get_inputs():
            shape = input_meta.shape
            dtype = input_meta.type
            
            # Replace dynamic dimensions with fixed values
            fixed_shape = []
            for dim in shape:
                if isinstance(dim, str) or dim is None:
                    fixed_shape.append(1)
                else:
                    fixed_shape.append(dim)
            
            # Generate random input based on dtype
            if 'float' in dtype:
                inputs[input_meta.name] = np.random.randn(*fixed_shape).astype(np.float32)
            elif 'int64' in dtype:
                inputs[input_meta.name] = np.random.randint(0, 100, size=fixed_shape).astype(np.int64)
            else:
                inputs[input_meta.name] = np.random.randn(*fixed_shape).astype(np.float32)
        
        return inputs
    
    def run_inference(self) -> Dict:
        """Run single inference and collect metrics.
        
        Returns:
            Dictionary with inference metrics
        """
        try:
            # Generate input
            inputs = self.generate_dummy_input()
            
            # Run inference with timing
            start_time = time.time()
            outputs = self.session.run(None, inputs)
            end_time = time.time()
            
            latency_ms = (end_time - start_time) * 1000
            
            metrics = {
                'timestamp': datetime.now().isoformat(),
                'latency_ms': latency_ms,
                'success': True
            }
            
            logger.info(f"Inference completed: {latency_ms:.2f}ms")
            
            return metrics
            
        except Exception as e:
            logger.error(f"Inference failed: {e}")
            return {
                'timestamp': datetime.now().isoformat(),
                'latency_ms': 0,
                'success': False,
                'error': str(e)
            }
    
    def parse_profiling_data(self) -> Dict:
        """Parse ONNX Runtime profiling data.
        
        Returns:
            Dictionary with NPU metrics
        """
        try:
            # Find most recent profiling file
            profile_files = list(Path('.').glob('onnxruntime_profile_*.json'))
            if not profile_files:
                logger.warning("No profiling files found")
                return {}
            
            latest_profile = max(profile_files, key=lambda p: p.stat().st_mtime)
            
            with open(latest_profile, 'r') as f:
                data = json.load(f)
            
            # Extract NPU-specific operations
            npu_ops = [op for op in data if 'VitisAI' in op.get('provider', '')]
            
            if not npu_ops:
                logger.warning("No VitisAI operations found in profiling data")
                return {}
            
            total_time = sum(op['dur'] for op in npu_ops)
            avg_time = total_time / len(npu_ops)
            
            metrics = {
                'total_npu_time_ms': total_time / 1000,
                'avg_op_time_ms': avg_time / 1000,
                'npu_op_count': len(npu_ops),
                'npu_utilization_percent': min(100, (total_time / 1000000) * 100)  # Estimate
            }
            
            logger.info(f"NPU metrics: {metrics}")
            
            return metrics
            
        except Exception as e:
            logger.error(f"Failed to parse profiling data: {e}")
            return {}
    
    def run_continuous(self, duration_seconds: int = 300, interval_seconds: float = 1.0):
        """Run continuous inference for specified duration.
        
        Args:
            duration_seconds: Total duration to run (seconds)
            interval_seconds: Interval between inferences (seconds)
        """
        logger.info(f"Starting continuous inference for {duration_seconds} seconds...")
        logger.info(f"Inference interval: {interval_seconds} seconds")
        
        start_time = time.time()
        inference_count = 0
        
        while (time.time() - start_time) < duration_seconds:
            # Run inference
            metrics = self.run_inference()
            self.metrics_history.append(metrics)
            inference_count += 1
            
            # Parse profiling data periodically
            if inference_count % 10 == 0:
                npu_metrics = self.parse_profiling_data()
                if npu_metrics:
                    logger.info(f"NPU Metrics: {npu_metrics}")
            
            # Wait for next inference
            time.sleep(interval_seconds)
        
        elapsed_time = time.time() - start_time
        logger.info(f"Completed {inference_count} inferences in {elapsed_time:.2f} seconds")
        
        # Calculate summary statistics
        self.print_summary()
    
    def print_summary(self):
        """Print summary statistics."""
        if not self.metrics_history:
            logger.warning("No metrics collected")
            return
        
        successful = [m for m in self.metrics_history if m['success']]
        latencies = [m['latency_ms'] for m in successful]
        
        if latencies:
            avg_latency = sum(latencies) / len(latencies)
            min_latency = min(latencies)
            max_latency = max(latencies)
            
            logger.info("=" * 60)
            logger.info("SUMMARY STATISTICS")
            logger.info("=" * 60)
            logger.info(f"Total inferences: {len(self.metrics_history)}")
            logger.info(f"Successful: {len(successful)}")
            logger.info(f"Failed: {len(self.metrics_history) - len(successful)}")
            logger.info(f"Average latency: {avg_latency:.2f}ms")
            logger.info(f"Min latency: {min_latency:.2f}ms")
            logger.info(f"Max latency: {max_latency:.2f}ms")
            logger.info(f"Throughput: {len(successful) / (max(latencies) / 1000):.2f} inferences/sec")
            logger.info("=" * 60)
        
        # Save metrics to file
        output_file = f"npu_metrics_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(output_file, 'w') as f:
            json.dump(self.metrics_history, f, indent=2)
        
        logger.info(f"Metrics saved to: {output_file}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='NPU Continuous Inference Monitor')
    parser.add_argument('--model', type=str, required=True, help='Path to ONNX model')
    parser.add_argument('--duration', type=int, default=300, help='Duration in seconds (default: 300)')
    parser.add_argument('--interval', type=float, default=1.0, help='Interval between inferences (default: 1.0)')
    parser.add_argument('--cpu-only', action='store_true', help='Use CPU instead of NPU')
    
    args = parser.parse_args()
    
    # Verify model exists
    if not Path(args.model).exists():
        logger.error(f"Model file not found: {args.model}")
        return 1
    
    # Create monitor
    monitor = NPUTelemetryMonitor(args.model, use_npu=not args.cpu_only)
    
    # Setup session
    if not monitor.setup_session():
        logger.error("Failed to setup inference session")
        return 1
    
    # Run continuous inference
    try:
        monitor.run_continuous(args.duration, args.interval)
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
        monitor.print_summary()
    
    return 0


if __name__ == "__main__":
    exit(main())
