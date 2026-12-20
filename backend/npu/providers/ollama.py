"""Ollama local HTTP provider (default hardware path for RTX 3050 6 GB)."""

import logging
import time
from typing import Optional

import requests

from backend.npu.providers.base import BaseInferenceProvider, InferenceResult

logger = logging.getLogger(__name__)


class OllamaProvider(BaseInferenceProvider):
    """Calls local Ollama ``/api/chat`` (Q4 models tuned for 6 GB VRAM)."""

    provider_name = "ollama"

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "qwen2.5-coder:3b",
        num_ctx: int = 4096,
        keep_alive: str = "10m",
        timeout_s: float = 60.0,
    ):
        self.base_url = base_url.rstrip("/")
        self._model_name = model
        self.num_ctx = num_ctx
        self.keep_alive = keep_alive
        self.timeout_s = timeout_s

    @property
    def model_name(self) -> str:
        return self._model_name

    def is_available(self) -> bool:
        """Check whether the local Ollama daemon responds on ``/api/tags``."""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=2.0)
            return resp.status_code == 200
        except Exception:
            return False

    def generate(self, prompt: str, max_length: int = 512) -> InferenceResult:
        """Run non-streaming chat completion and report real Ollama timing metrics."""
        payload = {
            "model": self._model_name,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are Aegis-8645, a concise local DevOps root-cause analysis "
                        "and remediation assistant. Prefer unified diffs when proposing fixes."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "keep_alive": self.keep_alive,
            "options": {
                "num_ctx": self.num_ctx,
                "num_predict": max_length,
            },
        }

        start = time.perf_counter()
        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=self.timeout_s,
            )
            response.raise_for_status()
            data = response.json()
        except requests.RequestException as exc:
            logger.error("Ollama request failed (%s): %s", self.base_url, exc)
            raise RuntimeError(
                f"Ollama inference failed at {self.base_url} for model '{self._model_name}': {exc}"
            ) from exc

        wall_ms = (time.perf_counter() - start) * 1000.0
        text = (data.get("message") or {}).get("content", "").strip()

        # Ollama reports durations in nanoseconds.
        eval_count = data.get("eval_count") or 0
        eval_duration_ns = data.get("eval_duration") or 0
        prompt_eval_ns = data.get("prompt_eval_duration") or 0
        load_duration_ns = data.get("load_duration") or 0

        tokens_per_sec: Optional[float] = None
        if eval_count > 0 and eval_duration_ns > 0:
            tokens_per_sec = round(eval_count / (eval_duration_ns / 1e9), 2)

        ttft_ms: Optional[float] = None
        if prompt_eval_ns > 0 or load_duration_ns > 0:
            ttft_ms = round((load_duration_ns + prompt_eval_ns) / 1e6, 2)

        return InferenceResult(
            text=text,
            provider=self.provider_name,
            model_name=self._model_name,
            latency_ms=round(wall_ms, 2),
            ttft_ms=ttft_ms,
            tokens_per_sec=tokens_per_sec,
            utilization_percent=None,  # Populated via nvidia-smi in /stats
            simulated=False,
            extra={
                "eval_count": eval_count,
                "num_ctx": self.num_ctx,
            },
        )
