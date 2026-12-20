"""AMD Ryzen AI XDNA NPU provider powered by ``onnxruntime_genai``.

Activates only when ``onnxruntime_genai`` is importable AND ``model_dir``
contains a valid ``genai_config.json``. Never feeds dummy tensors.
"""

import logging
from pathlib import Path
import time
from typing import Optional

from backend.npu.providers.base import BaseInferenceProvider, InferenceResult

logger = logging.getLogger(__name__)


class RyzenGenAIProvider(BaseInferenceProvider):
    """Real autoregressive text generation on XDNA NPU via ``onnxruntime_genai``."""

    provider_name = "ryzen_genai"

    def __init__(self, model_dir: str):
        self.model_dir = Path(model_dir)
        self._og = None
        self._model = None
        self._tokenizer = None
        self._model_name = self.model_dir.name or "ryzen-genai-onnx"

    @property
    def model_name(self) -> str:
        return self._model_name

    def is_available(self) -> bool:
        """True only if ``onnxruntime_genai`` imports and ``genai_config.json`` exists."""
        config_path = self.model_dir / "genai_config.json"
        if not config_path.is_file():
            return False
        try:
            import onnxruntime_genai  # noqa: F401
            return True
        except ImportError:
            return False

    def _ensure_loaded(self) -> None:
        if self._model is not None and self._tokenizer is not None:
            return
        if not (self.model_dir / "genai_config.json").is_file():
            raise FileNotFoundError(
                f"RyzenGenAIProvider requires genai_config.json in '{self.model_dir}'."
            )
        import onnxruntime_genai as og

        self._og = og
        self._model = og.Model(str(self.model_dir))
        self._tokenizer = og.Tokenizer(self._model)
        logger.info("Loaded onnxruntime_genai model from %s", self.model_dir)

    def generate(self, prompt: str, max_length: int = 512) -> InferenceResult:
        """Run autoregressive generation with real TTFT and tokens/sec timing."""
        self._ensure_loaded()
        og = self._og

        formatted_prompt = (
            "<|begin_of_text|><|start_header_id|>user<|end_header_id|>\n\n"
            f"{prompt}<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n"
        )

        params = og.GeneratorParams(self._model)
        params.set_search_options(max_length=max_length)
        input_ids = self._tokenizer.encode(formatted_prompt)
        params.input_ids = input_ids

        generator = og.Generator(self._model, params)
        tokens = []
        start = time.perf_counter()
        ttft_ms: Optional[float] = None

        while not generator.is_done():
            generator.compute_logits()
            generator.generate_next_token()
            new_token = generator.get_next_tokens()[0]
            if ttft_ms is None:
                ttft_ms = round((time.perf_counter() - start) * 1000.0, 2)
            tokens.append(new_token)

        wall_s = time.perf_counter() - start
        text = self._tokenizer.decode(tokens).strip()
        tokens_per_sec = round(len(tokens) / wall_s, 2) if tokens and wall_s > 0 else None

        return InferenceResult(
            text=text,
            provider=self.provider_name,
            model_name=self._model_name,
            latency_ms=round(wall_s * 1000.0, 2),
            ttft_ms=ttft_ms,
            tokens_per_sec=tokens_per_sec,
            utilization_percent=None,  # Driver does not expose live % counter
            simulated=False,
            extra={"eval_count": len(tokens)},
        )
