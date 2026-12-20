"""Abstract base types for Aegis-8645 inference providers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class InferenceResult:
    """Normalized result returned by every inference provider."""

    text: str
    provider: str
    model_name: str
    latency_ms: float
    ttft_ms: Optional[float] = None
    tokens_per_sec: Optional[float] = None
    utilization_percent: Optional[float] = None
    simulated: bool = False
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_stats_dict(self) -> Dict[str, Any]:
        """Convert to the ``npu_stats`` dict shape used across LangGraph/API."""
        stats: Dict[str, Any] = {
            "latency_ms": self.latency_ms,
            "utilization_percent": self.utilization_percent,
            "provider": self.provider,
            "model_name": self.model_name,
            "tokens_per_sec": self.tokens_per_sec,
            "ttft_ms": self.ttft_ms,
            "simulated": self.simulated,
        }
        stats.update(self.extra)
        return stats


class BaseInferenceProvider(ABC):
    """Interface implemented by Ollama, Ryzen GenAI, and Mock providers."""

    provider_name: str = "unknown"

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Identifier of the configured model."""

    @property
    def is_simulated(self) -> bool:
        """True only for MockProvider."""
        return False

    @abstractmethod
    def is_available(self) -> bool:
        """Return True if this provider is ready to serve real inference."""

    @abstractmethod
    def generate(self, prompt: str, max_length: int = 512) -> InferenceResult:
        """Execute synchronous text generation for ``prompt``."""
