"""Unified inference facade backed by pluggable local providers.

Provider priority in ``auto`` mode (when ``MOCK_MODE=false``):
1. ``OllamaProvider`` (default working hardware path for RTX 3050 6 GB)
2. ``RyzenGenAIProvider`` (XDNA NPU via ``onnxruntime_genai`` with ``genai_config.json``)

``MockProvider`` is selected ONLY when ``MOCK_MODE=true`` or
``INFERENCE_PROVIDER=mock``. This engine never silently pretends mock output
came from hardware.
"""

import logging
import threading
from typing import Any, Dict, Optional, Tuple

from backend.config import settings
from backend.npu.providers import (
    BaseInferenceProvider,
    InferenceResult,
    MockProvider,
    OllamaProvider,
    RyzenGenAIProvider,
)
from backend.services.telemetry import track_inference_activity

logger = logging.getLogger(__name__)

_engine_lock = threading.Lock()
_shared_engines: Dict[Tuple[Any, ...], "RyzenInferenceEngine"] = {}


def get_shared_engine(
    model_path: Optional[str] = None,
    use_mock: Optional[bool] = None,
    provider_name: Optional[str] = None,
) -> "RyzenInferenceEngine":
    """Return a cached thread-safe ``RyzenInferenceEngine`` for the given config."""
    resolved_path = settings.model_path if model_path is None else model_path
    resolved_mock = settings.mock_mode if use_mock is None else use_mock
    resolved_provider = (provider_name or settings.inference_provider or "auto").lower()
    key = (
        resolved_path,
        resolved_mock,
        resolved_provider,
        settings.ollama_base_url,
        settings.ollama_model,
    )
    with _engine_lock:
        engine = _shared_engines.get(key)
        if engine is None:
            engine = RyzenInferenceEngine(
                model_path=resolved_path,
                use_mock=resolved_mock,
                provider_name=resolved_provider,
            )
            _shared_engines[key] = engine
        return engine


class RyzenInferenceEngine:
    """Facade selecting and delegating to a real or explicit-mock provider."""

    def __init__(
        self,
        model_path: str = "",
        use_mock: bool = False,
        provider_name: str = "auto",
        provider: Optional[BaseInferenceProvider] = None,
    ):
        self.model_path = model_path or settings.model_path
        self.use_mock = bool(use_mock)
        self.requested_provider = (provider_name or "auto").lower()
        self._explicit_provider = provider
        self._provider: Optional[BaseInferenceProvider] = provider
        self._mock_mode = bool(use_mock or self.requested_provider == "mock")

        if self._provider is not None:
            self._mock_mode = self._provider.is_simulated
            logger.info(
                "RyzenInferenceEngine using injected provider=%s model=%s",
                self._provider.provider_name,
                self._provider.model_name,
            )
        elif self._mock_mode:
            self._provider = MockProvider()
            logger.info("RyzenInferenceEngine initialized in EXPLICIT MOCK mode")
        else:
            self._provider = self._resolve_provider()

    def _build_ollama_provider(self) -> OllamaProvider:
        return OllamaProvider(
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
            num_ctx=settings.ollama_num_ctx,
            keep_alive=settings.ollama_keep_alive,
            timeout_s=settings.inference_timeout_s,
        )

    def _build_ryzen_genai_provider(self) -> RyzenGenAIProvider:
        return RyzenGenAIProvider(model_dir=self.model_path)

    def _resolve_provider(self) -> Optional[BaseInferenceProvider]:
        """Select a configured hardware provider without silently mocking."""
        if self.requested_provider == "ollama":
            return self._build_ollama_provider()
        if self.requested_provider == "ryzen_genai":
            return self._build_ryzen_genai_provider()
        if self.requested_provider == "auto":
            ollama = self._build_ollama_provider()
            if ollama.is_available():
                logger.info("Selected OllamaProvider (%s at %s)", ollama.model_name, ollama.base_url)
                return ollama
            genai = self._build_ryzen_genai_provider()
            if genai.is_available():
                logger.info("Selected RyzenGenAIProvider (%s)", genai.model_dir)
                return genai
            logger.warning(
                "No hardware inference provider currently available "
                "(Ollama unreachable at %s, RyzenGenAI missing genai_config.json or package in '%s'). "
                "Set MOCK_MODE=true for explicit mock responses.",
                settings.ollama_base_url,
                self.model_path,
            )
            return None
        raise ValueError(
            f"Unknown INFERENCE_PROVIDER '{self.requested_provider}'. "
            "Expected one of: auto, ollama, ryzen_genai, mock."
        )

    def _ensure_active_provider(self) -> BaseInferenceProvider:
        if self._mock_mode:
            if self._provider is None:
                self._provider = MockProvider()
            return self._provider

        if self._provider is None and self._explicit_provider is None:
            self._provider = self._resolve_provider()

        if self._provider is None:
            raise RuntimeError(
                "No real inference provider is available. Start Ollama on "
                f"{settings.ollama_base_url} (e.g. `ollama pull {settings.ollama_model}`), "
                f"or configure a Ryzen AI genai_config.json model dir at '{self.model_path}', "
                "or explicitly set MOCK_MODE=true."
            )
        return self._provider

    @property
    def active_provider(self) -> Optional[BaseInferenceProvider]:
        return self._provider

    @property
    def provider_name(self) -> str:
        return self._provider.provider_name if self._provider else "unavailable"

    @property
    def model_name(self) -> str:
        if self._provider:
            return self._provider.model_name
        return settings.ollama_model if self.requested_provider in ("auto", "ollama") else self.model_path

    def is_npu_available(self) -> bool:
        """True if the Ryzen AI GenAI NPU provider can load a valid model dir."""
        if isinstance(self._provider, RyzenGenAIProvider):
            return self._provider.is_available()
        return self._build_ryzen_genai_provider().is_available()

    def get_status(self) -> Dict[str, Any]:
        """Return live honest provider/model metadata for ``/health``."""
        if not self._mock_mode and self._provider is None and self._explicit_provider is None:
            self._provider = self._resolve_provider()

        ready = bool(self._provider and self._provider.is_available())
        simulated = bool(self._provider.is_simulated) if self._provider else False
        return {
            "mock_mode": self._mock_mode,
            "simulated": simulated,
            "provider": self.provider_name,
            "model_name": self.model_name,
            "model_path": self.model_path,
            "model_loaded": ready,
            "npu_available": self.is_npu_available(),
            "mode": "mock" if simulated else ("hardware" if ready else "unavailable"),
        }

    def run_inference(self, prompt: str, max_length: int = 512) -> Tuple[str, Dict[str, Any]]:
        """Run inference through the active provider and return ``(text, stats)``."""
        provider = self._ensure_active_provider()
        with track_inference_activity():
            result: InferenceResult = provider.generate(prompt, max_length=max_length)

        stats = result.to_stats_dict()
        tps_str = f"{result.tokens_per_sec:.1f} tok/s" if result.tokens_per_sec is not None else "N/A"
        logger.info(
            "Inference completed via %s (%s) in %.1fms (%s, simulated=%s)",
            result.provider,
            result.model_name,
            result.latency_ms,
            tps_str,
            result.simulated,
        )
        return result.text, stats
