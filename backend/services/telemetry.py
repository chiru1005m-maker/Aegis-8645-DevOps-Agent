"""Telemetry Service for collecting honest CPU, memory, and NPU metrics.

Provides shared xrt-smi execution/parsing helpers reused by both the FastAPI
/stats endpoint and the LangGraph metrics_monitor node. Never fabricates NPU
utilization percentages when driver counters are unavailable.
"""

from contextlib import contextmanager
import logging
import re
import subprocess
import threading
import time
from typing import Dict, Any, Optional

import psutil

from backend.config import settings

logger = logging.getLogger(__name__)

# Thread-safe in-process inference activity tracker (replaces .npu_active file)
_activity_lock = threading.Lock()
_active_inferences = 0


@contextmanager
def track_inference_activity():
    """Mark an inference call as active for the duration of the block."""
    global _active_inferences
    with _activity_lock:
        _active_inferences += 1
    try:
        yield
    finally:
        with _activity_lock:
            _active_inferences = max(0, _active_inferences - 1)


def is_npu_active() -> bool:
    """Return True if at least one inference call is currently executing."""
    with _activity_lock:
        return _active_inferences > 0


def parse_xrt_smi_output(output: str) -> Dict[str, Any]:
    """Parse ``xrt-smi examine`` output without altering device names or faking load.

    Note: ``xrt-smi examine`` on Ryzen AI XDNA1 exposes device identity and
    driver/firmware versions, not live utilization percentages. Accordingly
    ``npu_load`` is always ``None`` until a real profiler/driver counter is wired.
    """
    metrics: Dict[str, Any] = {
        "npu_detected": False,
        "npu_name": None,
        "npu_bdf": None,
        "driver_version": None,
        "firmware_version": None,
        "xrt_version": None,
        "npu_load": None,
        "npu_load_status": "unavailable",
    }

    try:
        npu_match = re.search(r"\[([0-9a-fA-F:\.]+)\]\s*\|\s*(NPU\s+[^\|\r\n]+)", output)
        if npu_match:
            metrics["npu_detected"] = True
            metrics["npu_bdf"] = npu_match.group(1)
            metrics["npu_name"] = npu_match.group(2).strip()
            metrics["npu_load_status"] = "unsupported"

        driver_match = re.search(r"NPU Driver Version\s+:\s+([\d\.]+)", output)
        if driver_match:
            metrics["driver_version"] = driver_match.group(1)

        firmware_match = re.search(r"NPU Firmware Version\s+:\s+([\d\.]+)", output)
        if firmware_match:
            metrics["firmware_version"] = firmware_match.group(1)

        xrt_match = re.search(r"Version\s+:\s+([\d\.]+)", output)
        if xrt_match:
            metrics["xrt_version"] = xrt_match.group(1)
    except Exception as exc:
        logger.error("Error parsing xrt-smi output: %s", exc)

    return metrics


def collect_npu_telemetry(
    xrt_smi_path: Optional[str] = None,
    timeout: float = 5.0,
) -> Dict[str, Any]:
    """Run ``xrt-smi examine`` and return parsed device metadata and status."""
    exe_path = xrt_smi_path or settings.xrt_smi_path
    telemetry: Dict[str, Any] = {
        "collection_time": time.time(),
        "xrt_smi_available": False,
        "metrics": {
            "npu_detected": False,
            "npu_name": None,
            "npu_bdf": None,
            "driver_version": None,
            "firmware_version": None,
            "xrt_version": None,
            "npu_load": None,
            "npu_load_status": "unavailable",
        },
    }

    try:
        logger.debug("Running xrt-smi from: %s", exe_path)
        result = subprocess.run(
            [exe_path, "examine"],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )

        if result.returncode == 0:
            telemetry["xrt_smi_available"] = True
            telemetry["metrics"] = parse_xrt_smi_output(result.stdout)
        else:
            logger.warning("xrt-smi returned non-zero exit code: %s", result.returncode)
            telemetry["error"] = f"xrt-smi failed with code {result.returncode}"

    except FileNotFoundError:
        logger.warning("xrt-smi not found at: %s", exe_path)
        telemetry["error"] = "xrt-smi not found"
    except subprocess.TimeoutExpired:
        logger.error("xrt-smi command timed out after %.1fs", timeout)
        telemetry["error"] = "xrt-smi timeout"
    except Exception as exc:
        logger.error("Error collecting NPU telemetry: %s", exc, exc_info=True)
        telemetry["error"] = str(exc)

    return telemetry


def parse_nvidia_smi_output(output: str) -> Dict[str, Any]:
    """Parse ``nvidia-smi --query-gpu=... --format=csv,noheader,nounits`` output."""
    gpu: Dict[str, Any] = {
        "gpu_detected": False,
        "gpu_name": None,
        "gpu_utilization_percent": None,
        "gpu_memory_used_mb": None,
        "gpu_memory_total_mb": None,
    }
    first_line = next((line.strip() for line in output.splitlines() if line.strip()), "")
    if not first_line:
        return gpu

    parts = [p.strip() for p in first_line.split(",")]
    if len(parts) < 4:
        return gpu

    def _to_float(val: str) -> Optional[float]:
        try:
            return float(val)
        except ValueError:
            return None

    gpu["gpu_detected"] = True
    gpu["gpu_name"] = parts[0] or None
    gpu["gpu_utilization_percent"] = _to_float(parts[1])
    gpu["gpu_memory_used_mb"] = _to_float(parts[2])
    gpu["gpu_memory_total_mb"] = _to_float(parts[3])
    return gpu


def collect_gpu_telemetry(
    nvidia_smi_path: Optional[str] = None,
    timeout: float = 5.0,
) -> Dict[str, Any]:
    """Collect optional RTX GPU utilization and VRAM via ``nvidia-smi``."""
    exe_path = nvidia_smi_path or settings.nvidia_smi_path
    empty = {
        "gpu_detected": False,
        "gpu_name": None,
        "gpu_utilization_percent": None,
        "gpu_memory_used_mb": None,
        "gpu_memory_total_mb": None,
    }
    try:
        result = subprocess.run(
            [
                exe_path,
                "--query-gpu=name,utilization.gpu,memory.used,memory.total",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if result.returncode == 0:
            return parse_nvidia_smi_output(result.stdout)
        logger.debug("nvidia-smi exited with code %s", result.returncode)
    except FileNotFoundError:
        logger.debug("nvidia-smi not found at: %s", exe_path)
    except subprocess.TimeoutExpired:
        logger.warning("nvidia-smi command timed out after %.1fs", timeout)
    except Exception as exc:
        logger.debug("Error collecting GPU telemetry: %s", exc)
    return empty


class TelemetryService:
    """Thread-safe cached collector for CPU, memory, GPU (nvidia-smi), and honest NPU telemetry."""

    def __init__(
        self,
        xrt_smi_path: Optional[str] = None,
        nvidia_smi_path: Optional[str] = None,
        cache_ttl: float = 0.5,
    ):
        self.xrt_smi_path = xrt_smi_path or settings.xrt_smi_path
        self.nvidia_smi_path = nvidia_smi_path or settings.nvidia_smi_path
        self._cache_ttl = cache_ttl
        self._metrics_cache: Optional[Dict[str, Any]] = None
        self._cache_timestamp: Optional[float] = None
        self._lock = threading.Lock()

        logger.info(
            "TelemetryService initialized (xrt-smi: %s, nvidia-smi: %s, ttl: %.0fms)",
            self.xrt_smi_path,
            self.nvidia_smi_path,
            cache_ttl * 1000,
        )

    def collect_metrics(self) -> Dict[str, Any]:
        """Return cached metrics if fresh, otherwise collect new system metrics."""
        with self._lock:
            if self._is_cache_fresh():
                return dict(self._metrics_cache)

            try:
                cpu_metrics = self._collect_cpu_metrics()
                npu_result = collect_npu_telemetry(
                    xrt_smi_path=self.xrt_smi_path,
                    timeout=min(5.0, settings.telemetry_timeout_s),
                )
                npu_data = npu_result.get("metrics", {})
                npu_detected = bool(npu_data.get("npu_detected", False))

                gpu_data = collect_gpu_telemetry(
                    nvidia_smi_path=self.nvidia_smi_path,
                    timeout=min(5.0, settings.telemetry_timeout_s),
                )

                metrics: Dict[str, Any] = {
                    "cpu_load": cpu_metrics["cpu_load"],
                    "npu_load": npu_data.get("npu_load"),  # Always None until real counter exists
                    "npu_load_status": "unsupported" if npu_detected else "unavailable",
                    "npu_detected": npu_detected,
                    "npu_active": is_npu_active(),
                    "npu_name": npu_data.get("npu_name"),
                    "gpu_detected": bool(gpu_data.get("gpu_detected", False)),
                    "gpu_name": gpu_data.get("gpu_name"),
                    "gpu_utilization_percent": gpu_data.get("gpu_utilization_percent"),
                    "gpu_memory_used_mb": gpu_data.get("gpu_memory_used_mb"),
                    "gpu_memory_total_mb": gpu_data.get("gpu_memory_total_mb"),
                    "memory_usage": cpu_metrics["memory_usage"],
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                }

                self._metrics_cache = metrics
                self._cache_timestamp = time.time()
                return dict(metrics)

            except Exception as exc:
                logger.error("Error collecting metrics: %s", exc, exc_info=True)
                return {
                    "cpu_load": 0.0,
                    "npu_load": None,
                    "npu_load_status": "unavailable",
                    "npu_detected": False,
                    "npu_active": is_npu_active(),
                    "npu_name": None,
                    "gpu_detected": False,
                    "gpu_name": None,
                    "gpu_utilization_percent": None,
                    "gpu_memory_used_mb": None,
                    "gpu_memory_total_mb": None,
                    "memory_usage": {"total_mb": 0.0, "used_mb": 0.0, "percent": 0.0},
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "error": str(exc),
                }

    def _is_cache_fresh(self) -> bool:
        if self._metrics_cache is None or self._cache_timestamp is None:
            return False
        return (time.time() - self._cache_timestamp) < self._cache_ttl

    def _collect_cpu_metrics(self) -> Dict[str, Any]:
        try:
            cpu_load = psutil.cpu_percent(interval=0.1)
            memory = psutil.virtual_memory()
            return {
                "cpu_load": cpu_load,
                "memory_usage": {
                    "total_mb": memory.total / (1024 * 1024),
                    "used_mb": memory.used / (1024 * 1024),
                    "percent": memory.percent,
                },
            }
        except Exception as exc:
            logger.error("Error collecting CPU metrics: %s", exc)
            return {
                "cpu_load": 0.0,
                "memory_usage": {"total_mb": 0.0, "used_mb": 0.0, "percent": 0.0},
            }
