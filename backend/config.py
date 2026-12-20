"""Backend configuration management for Aegis-8645.

Provides centralized, type-safe configuration via pydantic-settings v2.
All settings can be overridden via environment variables or a root .env file.
"""

import os
from pathlib import Path
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        case_sensitive=False,
        extra="ignore",
    )

    # Server Configuration
    backend_host: str = Field(default="0.0.0.0", description="Backend server host")
    backend_port: int = Field(default=8000, description="Backend server port")
    log_level: str = Field(default="INFO", description="Application log level")

    # NPU Configuration
    ryzen_ai_installation_path: str = Field(
        default=r"C:\Program Files\RyzenAI\1.7.0",
        description="Path to Ryzen AI installation",
    )
    voe_config: str = Field(
        default="",
        description="Path to VOE config file (auto-configured if empty)",
    )
    xlnx_vart_firmware: str = Field(
        default="",
        description="Path to xclbin firmware file (auto-configured if empty)",
    )
    vitis_ai_profiler: str = Field(
        default="1",
        description="Enable Vitis AI profiler",
    )

    # Model & Provider Configuration
    inference_provider: str = Field(
        default="auto",
        description="Inference provider: 'auto', 'ollama', 'ryzen_genai', or 'mock'",
    )
    ollama_base_url: str = Field(
        default="http://localhost:11434",
        description="Base URL for local Ollama daemon",
    )
    ollama_model: str = Field(
        default="qwen2.5-coder:3b",
        description="Default Q4 Ollama model (sized for RTX 3050 6 GB VRAM)",
    )
    ollama_num_ctx: int = Field(
        default=4096,
        ge=512,
        description="Ollama context window size (KV cache budget)",
    )
    ollama_keep_alive: str = Field(
        default="10m",
        description="Ollama model keep_alive duration",
    )
    model_path: str = Field(
        default="backend/models",
        description="Path to Ryzen AI onnxruntime_genai model directory (must contain genai_config.json)",
    )
    mock_mode: bool = Field(
        default=False,
        description="Explicitly enable MockProvider (never silently enabled on failure)",
    )

    # Telemetry Configuration
    xrt_smi_path: str = Field(
        default=r"C:\Windows\System32\AMD\xrt-smi.exe",
        description="Path to xrt-smi executable",
    )
    nvidia_smi_path: str = Field(
        default="nvidia-smi",
        description="Path or command name for nvidia-smi executable",
    )
    metrics_cache_ttl: float = Field(
        default=0.5,
        ge=0.0,
        description="Metrics cache TTL in seconds",
    )
    telemetry_timeout_s: float = Field(
        default=6.0,
        gt=0.0,
        description="Timeout in seconds for /stats telemetry collection",
    )

    # API Safety & Timeouts
    allowed_log_dirs: List[str] = Field(
        default_factory=lambda: ["examples"],
        description="Allowlisted directories for POST /start-monitoring log_path",
    )
    max_log_file_bytes: int = Field(
        default=5 * 1024 * 1024,
        gt=0,
        description="Maximum allowed log file size in bytes (default: 5 MiB)",
    )
    workflow_timeout_s: float = Field(
        default=30.0,
        gt=0.0,
        description="Timeout in seconds for /start-monitoring workflow",
    )
    inference_timeout_s: float = Field(
        default=60.0,
        gt=0.0,
        description="Timeout in seconds for /ask and /llama-inference",
    )

    # CORS Configuration
    cors_origins: List[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://localhost:3000"],
        description="Allowed CORS origins for frontend",
    )

    # Legacy aliases (applied only when explicitly provided)
    use_mock_npu: Optional[bool] = Field(
        default=None,
        description="Legacy alias for mock_mode",
    )
    npu_model_path: Optional[str] = Field(
        default=None,
        description="Legacy alias for model_path",
    )

    # Paths
    project_root: Path = Field(default=PROJECT_ROOT)
    examples_dir: Path = Field(default=PROJECT_ROOT / "examples")
    models_dir: Path = Field(default=PROJECT_ROOT / "backend" / "models")

    def model_post_init(self, __context) -> None:
        """Auto-configure derived Ryzen AI paths and honor explicit legacy aliases."""
        if not self.voe_config:
            self.voe_config = os.path.join(
                self.ryzen_ai_installation_path,
                "voe-4.0-win_amd64",
                "vaip_config.json",
            )

        if not self.xlnx_vart_firmware:
            self.xlnx_vart_firmware = os.path.join(
                self.ryzen_ai_installation_path,
                "voe-4.0-win_amd64",
                "1x4.xclbin",
            )

        # If legacy env var is explicitly set, sync only when unambiguous
        if self.use_mock_npu is True:
            self.mock_mode = True
        if self.npu_model_path and not self.model_path:
            self.model_path = self.npu_model_path

    def get_allowed_log_dirs(self) -> List[Path]:
        """Return resolved Path objects for all allowlisted log directories."""
        resolved: List[Path] = []
        for entry in self.allowed_log_dirs:
            p = Path(entry)
            if not p.is_absolute():
                p = self.project_root / p
            resolved.append(p.resolve())
        return resolved

    def get_log_level(self) -> int:
        """Get logging level as integer."""
        import logging

        return getattr(logging, self.log_level.upper(), logging.INFO)


# Global settings instance
settings = Settings()
