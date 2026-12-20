"""NPU Integration Module

Provides interface to AMD Ryzen AI NPU for LLM inference.
"""

from backend.npu.engine import RyzenInferenceEngine

__all__ = [
    "RyzenInferenceEngine"
]
