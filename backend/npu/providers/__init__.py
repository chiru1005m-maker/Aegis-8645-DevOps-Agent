"""Pluggable local inference providers for Aegis-8645."""

from backend.npu.providers.base import BaseInferenceProvider, InferenceResult
from backend.npu.providers.mock import MockProvider
from backend.npu.providers.ollama import OllamaProvider
from backend.npu.providers.ryzen_genai import RyzenGenAIProvider

__all__ = [
    "BaseInferenceProvider",
    "InferenceResult",
    "MockProvider",
    "OllamaProvider",
    "RyzenGenAIProvider",
]
