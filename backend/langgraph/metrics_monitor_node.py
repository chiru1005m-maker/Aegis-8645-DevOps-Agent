"""Metrics Monitor Node for LangGraph orchestration.

Reuses the shared xrt-smi collector from ``backend.services.telemetry``.
"""

import logging
import time

from backend.config import settings
from backend.langgraph.llama_graph_state import LlamaGraphState
from backend.services.telemetry import collect_npu_telemetry, parse_xrt_smi_output  # noqa: F401

logger = logging.getLogger(__name__)


def metrics_monitor(state: LlamaGraphState) -> LlamaGraphState:
    """Collect NPU device status from xrt-smi and merge into LangGraph state."""
    state["current_node"] = "metrics_monitor"

    try:
        telemetry = collect_npu_telemetry(
            xrt_smi_path=settings.xrt_smi_path,
            timeout=min(5.0, settings.telemetry_timeout_s),
        )
        npu_metrics = dict(state.get("npu_metrics", {}))

        if telemetry["xrt_smi_available"]:
            metrics = telemetry["metrics"]
            npu_metrics.update(
                {
                    "npu_detected": metrics.get("npu_detected", False),
                    "npu_name": metrics.get("npu_name"),
                    "npu_bdf": metrics.get("npu_bdf"),
                    "driver_version": metrics.get("driver_version"),
                    "firmware_version": metrics.get("firmware_version"),
                    "xrt_version": metrics.get("xrt_version"),
                    "npu_load": metrics.get("npu_load"),
                    "npu_load_status": metrics.get("npu_load_status"),
                    "telemetry_timestamp": telemetry["collection_time"],
                    "xrt_smi_available": True,
                }
            )
        else:
            logger.warning("xrt-smi not available, keeping inference metrics only")
            npu_metrics["xrt_smi_available"] = False
            npu_metrics["npu_load_status"] = "unavailable"
            if "error" in telemetry:
                npu_metrics["telemetry_error"] = telemetry["error"]

        state["npu_metrics"] = npu_metrics

        metadata = dict(state.get("metadata", {}))
        metadata["last_telemetry_update"] = time.time()
        state["metadata"] = metadata
        return state

    except Exception as exc:
        logger.error("Error in metrics monitor node: %s", exc, exc_info=True)
        npu_metrics = dict(state.get("npu_metrics", {}))
        npu_metrics["monitor_error"] = str(exc)
        state["npu_metrics"] = npu_metrics
        return state
