"""FastAPI application for Aegis-8645 DevOps Agent."""

import asyncio
import logging
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.agents.workflow import execute_workflow
from backend.api.models import (
    AskRequest,
    AskResponse,
    LlamaInferenceRequest,
    MemoryUsage,
    MonitoringRequest,
    MonitoringResponse,
    NPUStats,
    StatsResponse,
)
from backend.config import settings
from backend.langgraph.llama_graph import run_llama_inference
from backend.services.inference import InferenceService
from backend.services.telemetry import TelemetryService

logging.basicConfig(
    level=settings.get_log_level(),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Aegis-8645 DevOps Agent",
    description="Self-Healing DevOps Agent with AMD Ryzen AI NPU",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logger.info("Initializing backend services...")
inference_service = InferenceService(
    model_path=settings.model_path,
    mock_mode=settings.mock_mode,
)
telemetry_service = TelemetryService(
    xrt_smi_path=settings.xrt_smi_path,
    nvidia_smi_path=settings.nvidia_smi_path,
    cache_ttl=settings.metrics_cache_ttl,
)
logger.info("Backend services initialized")


def _resolve_allowed_log_path(raw_path: str) -> Path:
    """Validate and resolve ``raw_path`` against ``settings.allowed_log_dirs``."""
    candidate = Path(raw_path)
    if not candidate.is_absolute():
        candidate = settings.project_root / candidate

    try:
        resolved = candidate.resolve(strict=False)
    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid log path: {exc}",
        ) from exc

    allowed_dirs = settings.get_allowed_log_dirs()
    if not any(resolved.is_relative_to(allowed_dir) for allowed_dir in allowed_dirs):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: log_path must reside inside an allowlisted directory.",
        )

    if not resolved.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Log file not found: {raw_path}",
        )

    if not resolved.is_file():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"log_path must point to a file: {raw_path}",
        )

    return resolved


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unhandled exceptions with a consistent JSON payload."""
    logger.error("Unhandled exception on %s: %s", request.url.path, exc, exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "status": "error",
            "message": f"Internal server error: {exc}",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    )


@app.get("/")
async def root():
    """Root endpoint with API metadata."""
    return {
        "name": "Aegis-8645 DevOps Agent",
        "version": "1.0.0",
        "status": "running",
    }


@app.get("/health")
async def health_check():
    """Health check endpoint reporting the active shared provider and model."""
    engine_status = inference_service.get_engine_status()
    return {
        "status": "healthy",
        "npu_available": engine_status["npu_available"],
        "mock_mode": engine_status["mock_mode"],
        "simulated": engine_status["simulated"],
        "provider": engine_status["provider"],
        "model_name": engine_status["model_name"],
        "model_loaded": engine_status["model_loaded"],
        "mode": engine_status["mode"],
    }


@app.post("/ask", response_model=AskResponse, status_code=status.HTTP_200_OK)
async def ask_endpoint(request: AskRequest) -> AskResponse:
    """Execute inference via LangGraph off the event loop with an explicit timeout."""
    logger.info("Received /ask request (%d chars, max_length=%d)", len(request.query), request.max_length)

    try:
        result = await inference_service.process_query(
            query=request.query,
            max_length=request.max_length,
        )
        return AskResponse(
            status="completed",
            response=result.get("response", ""),
            provider=result.get("provider"),
            model_name=result.get("model_name"),
            tokens_per_sec=result.get("tokens_per_sec"),
            ttft_ms=result.get("ttft_ms"),
            simulated=bool(result.get("simulated", False)),
            npu_metrics=result.get("npu_metrics", {}),
            metadata=result.get("metadata", {}),
        )
    except asyncio.TimeoutError:
        logger.error("/ask timed out after %.1fs", settings.inference_timeout_s)
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=f"Inference timed out (>{settings.inference_timeout_s:.0f}s). Please try again.",
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("/ask request failed: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Inference execution failed: {exc}",
        ) from exc


@app.get("/stats", response_model=StatsResponse, status_code=status.HTTP_200_OK)
async def stats_endpoint() -> StatsResponse:
    """Get cached CPU, memory, and honest NPU telemetry without blocking the event loop."""
    try:
        metrics = await asyncio.wait_for(
            asyncio.to_thread(telemetry_service.collect_metrics),
            timeout=settings.telemetry_timeout_s,
        )
        return StatsResponse(
            cpu_load=metrics["cpu_load"],
            npu_load=metrics.get("npu_load"),
            npu_load_status=metrics.get("npu_load_status", "unavailable"),
            npu_detected=bool(metrics.get("npu_detected", False)),
            npu_active=bool(metrics.get("npu_active", False)),
            npu_name=metrics.get("npu_name"),
            gpu_detected=bool(metrics.get("gpu_detected", False)),
            gpu_name=metrics.get("gpu_name"),
            gpu_utilization_percent=metrics.get("gpu_utilization_percent"),
            gpu_memory_used_mb=metrics.get("gpu_memory_used_mb"),
            gpu_memory_total_mb=metrics.get("gpu_memory_total_mb"),
            memory_usage=MemoryUsage(**metrics["memory_usage"]),
            timestamp=metrics["timestamp"],
        )
    except asyncio.TimeoutError:
        logger.error("/stats timed out after %.1fs", settings.telemetry_timeout_s)
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Telemetry collection timed out.",
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("/stats request failed: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Telemetry collection failed: {exc}",
        ) from exc


@app.post("/start-monitoring", response_model=MonitoringResponse, status_code=status.HTTP_200_OK)
async def start_monitoring(request: MonitoringRequest) -> MonitoringResponse:
    """Trigger LangGraph log-monitoring workflow for an allowlisted log file."""
    resolved_path = _resolve_allowed_log_path(request.log_path)
    logger.info("Starting monitoring workflow for: %s", resolved_path)

    try:
        final_state = await asyncio.wait_for(
            asyncio.to_thread(execute_workflow, str(resolved_path)),
            timeout=settings.workflow_timeout_s,
        )

        detected_error = final_state.get("detected_error", "")
        root_cause = final_state.get("root_cause", "")
        suggested_fix = final_state.get("suggested_fix", "")
        npu_stats_dict = final_state.get("npu_stats", {})

        npu_stats = None
        if npu_stats_dict and "latency_ms" in npu_stats_dict:
            npu_stats = NPUStats(
                latency_ms=npu_stats_dict["latency_ms"],
                utilization_percent=npu_stats_dict.get("utilization_percent"),
                provider=npu_stats_dict.get("provider"),
                model_name=npu_stats_dict.get("model_name"),
                tokens_per_sec=npu_stats_dict.get("tokens_per_sec"),
                ttft_ms=npu_stats_dict.get("ttft_ms"),
                simulated=bool(npu_stats_dict.get("simulated", False)),
            )

        return MonitoringResponse(
            status="completed",
            detected_error=detected_error or None,
            root_cause=root_cause or None,
            suggested_fix=suggested_fix or None,
            npu_stats=npu_stats,
            message=None,
        )
    except asyncio.TimeoutError:
        logger.error("Workflow timeout after %.1fs for %s", settings.workflow_timeout_s, resolved_path)
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=f"Workflow execution timed out (>{settings.workflow_timeout_s:.0f}s).",
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Workflow execution error: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Workflow execution failed: {exc}",
        ) from exc


@app.post("/llama-inference", status_code=status.HTTP_200_OK)
async def llama_inference(request: LlamaInferenceRequest):
    """Execute LangGraph inference using a JSON request body (not query params)."""
    logger.info(
        "Received /llama-inference request (%d chars, max_length=%d)",
        len(request.message),
        request.max_length,
    )

    try:
        result = await asyncio.wait_for(
            asyncio.to_thread(run_llama_inference, request.message, request.max_length),
            timeout=settings.inference_timeout_s,
        )

        if result.get("error"):
            logger.error("Llama inference failed: %s", result["error"])
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result["error"],
            )

        npu_metrics = result.get("npu_metrics", {})
        return {
            "status": "completed",
            "response": result.get("inference_result", ""),
            "provider": npu_metrics.get("provider"),
            "model_name": npu_metrics.get("model_name"),
            "tokens_per_sec": npu_metrics.get("tokens_per_sec"),
            "ttft_ms": npu_metrics.get("ttft_ms"),
            "simulated": bool(npu_metrics.get("simulated", False)),
            "npu_metrics": npu_metrics,
            "metadata": result.get("metadata", {}),
            "messages": result.get("messages", []),
        }
    except asyncio.TimeoutError:
        logger.error("Llama inference timeout after %.1fs", settings.inference_timeout_s)
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=f"Inference execution timed out (>{settings.inference_timeout_s:.0f}s).",
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Llama inference error: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Inference execution failed: {exc}",
        ) from exc


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=settings.backend_host, port=settings.backend_port)
