"""Pydantic v2 models for FastAPI endpoints."""

from typing import Optional, Dict, Any
from pydantic import BaseModel, ConfigDict, Field


class MonitoringRequest(BaseModel):
    """Request model for /start-monitoring endpoint."""

    model_config = ConfigDict(
        json_schema_extra={"example": {"log_path": "examples/sample_error.log"}}
    )

    log_path: str = Field(
        ...,
        min_length=1,
        description="Path to a log file inside an allowlisted directory",
    )


class NPUStats(BaseModel):
    """Inference performance metrics."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "latency_ms": 245.3,
                "utilization_percent": None,
                "provider": "ollama",
                "model_name": "qwen2.5-coder:3b",
                "tokens_per_sec": 42.1,
                "ttft_ms": 115.0,
                "simulated": False,
            }
        }
    )

    latency_ms: float = Field(..., description="Inference latency in milliseconds", ge=0)
    utilization_percent: Optional[float] = Field(
        None,
        description="NPU utilization percentage, or null if unsupported by driver",
        ge=0,
        le=100,
    )
    provider: Optional[str] = Field(None, description="Active inference provider name")
    model_name: Optional[str] = Field(None, description="Active model identifier")
    tokens_per_sec: Optional[float] = Field(None, ge=0, description="Measured decode speed")
    ttft_ms: Optional[float] = Field(None, ge=0, description="Measured time-to-first-token (ms)")
    simulated: bool = Field(
        False,
        description="True when metrics come from mock mode rather than hardware",
    )


class MonitoringResponse(BaseModel):
    """Response model for /start-monitoring endpoint."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "completed",
                "detected_error": "HTTP 500 Internal Server Error at /api/users",
                "root_cause": "Missing input validation for user_id.",
                "suggested_fix": "--- a/api/users.py\n+++ b/api/users.py\n@@ -10,6 +10,8 @@\n def get_user(user_id):\n+    if user_id is None:\n+        raise ValueError('user_id required')\n     return db.query(user_id)",
                "npu_stats": {"latency_ms": 245.3, "utilization_percent": None, "simulated": True},
            }
        }
    )

    status: str = Field(..., description="Workflow execution status", pattern="^(completed|error)$")
    detected_error: Optional[str] = Field(None, description="The detected error message")
    root_cause: Optional[str] = Field(None, description="Root cause analysis from LLM")
    suggested_fix: Optional[str] = Field(None, description="Generated code fix in unified diff format")
    npu_stats: Optional[NPUStats] = Field(None, description="NPU performance metrics")
    message: Optional[str] = Field(None, description="Error message if status is 'error'")


class AskRequest(BaseModel):
    """Request model for /ask endpoint."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "query": "Analyze this HTTP 500 timeout error.",
                "max_length": 512,
            }
        }
    )

    query: str = Field(..., min_length=1, max_length=4096, description="User's input query")
    max_length: int = Field(512, ge=1, le=2048, description="Maximum response length")


class LlamaInferenceRequest(BaseModel):
    """Request model for /llama-inference endpoint (JSON body)."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "message": "Explain why a database connection pool might exhaust.",
                "max_length": 512,
            }
        }
    )

    message: str = Field(..., min_length=1, max_length=4096, description="User prompt")
    max_length: int = Field(512, ge=1, le=2048, description="Maximum response length")


class AskResponse(BaseModel):
    """Response model for /ask endpoint."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "completed",
                "response": "Root cause: ...",
                "npu_metrics": {"inference_latency_ms": 245.3, "xrt_smi_available": True},
                "metadata": {"model_mode": "mock", "user_message_length": 38},
            }
        }
    )

    status: str = Field(..., pattern="^(completed|error)$", description="Request status")
    response: Optional[str] = Field(None, description="Model's response text")
    provider: Optional[str] = Field(None, description="Active inference provider")
    model_name: Optional[str] = Field(None, description="Model identifier used")
    tokens_per_sec: Optional[float] = Field(None, ge=0, description="Measured tokens/sec")
    ttft_ms: Optional[float] = Field(None, ge=0, description="Measured TTFT in ms")
    simulated: bool = Field(False, description="True only when generated by MockProvider")
    npu_metrics: Optional[Dict[str, Any]] = Field(None, description="Inference & device metrics")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Execution metadata")
    message: Optional[str] = Field(None, description="Error message")


class MemoryUsage(BaseModel):
    """System memory usage metrics."""

    total_mb: float = Field(..., description="Total memory in MB")
    used_mb: float = Field(..., description="Used memory in MB")
    percent: float = Field(..., ge=0, le=100, description="Memory usage percentage")


class StatsResponse(BaseModel):
    """Response model for /stats endpoint."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "cpu_load": 45.2,
                "npu_load": None,
                "npu_load_status": "unsupported",
                "npu_detected": True,
                "npu_active": False,
                "npu_name": "NPU Phoenix",
                "memory_usage": {"total_mb": 16384, "used_mb": 8192, "percent": 50.0},
                "timestamp": "2026-01-15T10:30:00Z",
            }
        }
    )

    cpu_load: float = Field(..., ge=0, le=100, description="CPU load percentage")
    npu_load: Optional[float] = Field(
        None,
        ge=0,
        le=100,
        description="Real NPU utilization percentage, or null when unsupported by driver",
    )
    npu_load_status: str = Field(
        default="unavailable",
        description="NPU telemetry status: 'active', 'idle', 'unsupported', or 'unavailable'",
    )
    npu_detected: bool = Field(default=False, description="True if xrt-smi detected an NPU device")
    npu_active: bool = Field(default=False, description="True while an inference call is in flight")
    npu_name: Optional[str] = Field(default=None, description="Device name reported by xrt-smi")
    gpu_detected: bool = Field(default=False, description="True if nvidia-smi detected a GPU")
    gpu_name: Optional[str] = Field(default=None, description="GPU name reported by nvidia-smi")
    gpu_utilization_percent: Optional[float] = Field(
        default=None,
        ge=0,
        le=100,
        description="GPU utilization percentage from nvidia-smi",
    )
    gpu_memory_used_mb: Optional[float] = Field(default=None, ge=0, description="Used VRAM in MB")
    gpu_memory_total_mb: Optional[float] = Field(default=None, ge=0, description="Total VRAM in MB")
    memory_usage: MemoryUsage = Field(..., description="Memory usage metrics")
    timestamp: str = Field(..., description="ISO-8601 UTC timestamp")
