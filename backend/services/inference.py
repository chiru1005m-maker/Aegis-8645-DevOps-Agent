"""Inference Service wrapping the shared pluggable RyzenInferenceEngine."""

import asyncio
import logging
from typing import Dict, Any, Optional

from backend.config import settings
from backend.npu.engine import get_shared_engine
from backend.langgraph.llama_graph import run_llama_inference

logger = logging.getLogger(__name__)


class InferenceService:
    """Service orchestrating local inference via the shared RyzenInferenceEngine."""

    def __init__(
        self,
        model_path: Optional[str] = None,
        mock_mode: Optional[bool] = None,
        provider_name: Optional[str] = None,
    ):
        self.mock_mode = settings.mock_mode if mock_mode is None else mock_mode
        self.model_path = settings.model_path if model_path is None else model_path
        self.provider_name = provider_name or settings.inference_provider
        self.engine = get_shared_engine(
            model_path=self.model_path,
            use_mock=self.mock_mode,
            provider_name=self.provider_name,
        )
        status = self.engine.get_status()
        logger.info(
            "InferenceService initialized (provider=%s, model=%s, mode=%s)",
            status["provider"],
            status["model_name"],
            status["mode"],
        )

    async def process_query(self, query: str, max_length: int = 512) -> Dict[str, Any]:
        """Process a user query off the event loop with an explicit timeout."""
        logger.info("Processing query (%d chars, max_length=%d)", len(query), max_length)

        result = await asyncio.wait_for(
            asyncio.to_thread(run_llama_inference, query, max_length),
            timeout=settings.inference_timeout_s,
        )

        if result.get("error"):
            raise RuntimeError(result["error"])

        npu_metrics = result.get("npu_metrics", {})
        metadata = dict(result.get("metadata", {}))
        provider = npu_metrics.get("provider", self.engine.provider_name)
        model_name = npu_metrics.get("model_name", self.engine.model_name)
        simulated = bool(npu_metrics.get("simulated", self.engine._mock_mode))
        metadata.update(
            {
                "provider": provider,
                "model_name": model_name,
                "tokens_per_sec": npu_metrics.get("tokens_per_sec"),
                "ttft_ms": npu_metrics.get("ttft_ms"),
                "simulated": simulated,
                "model_mode": "mock" if simulated else "hardware",
                "model_path": self.model_path,
                "max_length": max_length,
            }
        )

        return {
            "response": result.get("inference_result", ""),
            "provider": provider,
            "model_name": model_name,
            "tokens_per_sec": npu_metrics.get("tokens_per_sec"),
            "ttft_ms": npu_metrics.get("ttft_ms"),
            "simulated": simulated,
            "npu_metrics": npu_metrics,
            "metadata": metadata,
            "messages": result.get("messages", []),
        }

    def get_engine_status(self) -> Dict[str, Any]:
        """Return live status from the shared engine instance."""
        return self.engine.get_status()
