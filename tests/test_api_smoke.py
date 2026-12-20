"""Deterministic pytest smoke tests for the Aegis-8645 FastAPI surface.

Mocks xrt-smi, nvidia-smi, and Ollama HTTP responses so CI runs without GPU,
NPU drivers, or a running Ollama daemon.
"""

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from backend.api import main as api_main
from backend.npu.engine import RyzenInferenceEngine
from backend.npu.providers.ollama import OllamaProvider
from backend.services.telemetry import (
    TelemetryService,
    parse_nvidia_smi_output,
    parse_xrt_smi_output,
)


FAKE_XRT_SMI_OUTPUT = """
  [0000:c4:00.1]  |NPU Phoenix           |
  NPU Driver Version   : 32.0.203.242
  NPU Firmware Version : 1.5.5.391
  Version              : 2.18.0
"""

FAKE_NVIDIA_SMI_OUTPUT = "NVIDIA GeForce RTX 3050 6GB Laptop GPU, 42, 3120, 6144\n"


@pytest.fixture()
def client():
    return TestClient(api_main.app)


def test_parse_xrt_smi_honest_no_fake_load():
    parsed = parse_xrt_smi_output(FAKE_XRT_SMI_OUTPUT)
    assert parsed["npu_detected"] is True
    assert parsed["npu_name"] == "NPU Phoenix"  # Not spoofed to Hawk Point
    assert parsed["npu_load"] is None
    assert parsed["npu_load_status"] == "unsupported"
    assert parsed["driver_version"] == "32.0.203.242"


def test_parse_nvidia_smi_output():
    gpu = parse_nvidia_smi_output(FAKE_NVIDIA_SMI_OUTPUT)
    assert gpu["gpu_detected"] is True
    assert "RTX 3050" in gpu["gpu_name"]
    assert gpu["gpu_utilization_percent"] == 42.0
    assert gpu["gpu_memory_used_mb"] == 3120.0
    assert gpu["gpu_memory_total_mb"] == 6144.0


def test_ollama_provider_parses_real_metrics():
    provider = OllamaProvider(base_url="http://localhost:11434", model="qwen2.5-coder:3b")
    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    mock_resp.json.return_value = {
        "message": {"content": "Root cause: missing null check."},
        "eval_count": 100,
        "eval_duration": 2_000_000_000,  # 2s -> 50 tok/s
        "prompt_eval_duration": 150_000_000,  # 150ms
        "load_duration": 50_000_000,  # 50ms
    }

    with patch("backend.npu.providers.ollama.requests.post", return_value=mock_resp) as post:
        res = provider.generate("Analyze error", max_length=128)

    assert res.provider == "ollama"
    assert res.model_name == "qwen2.5-coder:3b"
    assert res.simulated is False
    assert res.tokens_per_sec == 50.0
    assert res.ttft_ms == 200.0
    sent_json = post.call_args.kwargs["json"]
    assert sent_json["options"]["num_predict"] == 128
    assert sent_json["options"]["num_ctx"] == 4096


def test_engine_never_silently_mocks_when_unavailable():
    engine = RyzenInferenceEngine(use_mock=False, provider_name="auto")
    with patch.object(engine, "_resolve_provider", return_value=None):
        engine._provider = None
        with pytest.raises(RuntimeError, match="No real inference provider"):
            engine.run_inference("hello")


def test_health_endpoint_reports_provider(client):
    fake_status = {
        "mock_mode": False,
        "simulated": False,
        "provider": "ollama",
        "model_name": "qwen2.5-coder:3b",
        "model_path": "backend/models",
        "model_loaded": True,
        "npu_available": False,
        "mode": "hardware",
    }
    with patch.object(api_main.inference_service, "get_engine_status", return_value=fake_status):
        r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["provider"] == "ollama"
    assert body["model_name"] == "qwen2.5-coder:3b"
    assert body["simulated"] is False


def test_stats_endpoint_returns_gpu_and_honest_npu(client):
    svc = TelemetryService(cache_ttl=0.0)
    with patch("backend.services.telemetry.collect_npu_telemetry") as npu_mock, \
         patch("backend.services.telemetry.collect_gpu_telemetry") as gpu_mock, \
         patch.object(api_main, "telemetry_service", svc):
        npu_mock.return_value = {
            "xrt_smi_available": True,
            "metrics": parse_xrt_smi_output(FAKE_XRT_SMI_OUTPUT),
        }
        gpu_mock.return_value = parse_nvidia_smi_output(FAKE_NVIDIA_SMI_OUTPUT)
        r = client.get("/stats")

    assert r.status_code == 200
    body = r.json()
    assert body["npu_detected"] is True
    assert body["npu_load"] is None
    assert body["npu_load_status"] == "unsupported"
    assert body["gpu_detected"] is True
    assert body["gpu_utilization_percent"] == 42.0
    assert body["gpu_memory_total_mb"] == 6144.0


def test_start_monitoring_path_traversal_and_missing(client):
    assert client.post("/start-monitoring", json={"log_path": ".env"}).status_code == 403
    assert client.post("/start-monitoring", json={"log_path": "../README.md"}).status_code == 403
    assert client.post("/start-monitoring", json={"log_path": "examples/does_not_exist.log"}).status_code == 404


def test_ask_and_llama_inference_expose_provider_metadata(client):
    fake_result = {
        "inference_result": "Root cause: timeout.",
        "npu_metrics": {
            "inference_latency_ms": 220.5,
            "inference_utilization_percent": None,
            "provider": "ollama",
            "model_name": "qwen2.5-coder:3b",
            "tokens_per_sec": 48.2,
            "ttft_ms": 95.0,
            "simulated": False,
        },
        "metadata": {"provider": "ollama", "model_name": "qwen2.5-coder:3b", "simulated": False},
        "messages": [{"role": "user", "content": "hi"}],
        "error": None,
    }
    with patch("backend.services.inference.run_llama_inference", return_value=fake_result), \
         patch("backend.api.main.run_llama_inference", return_value=fake_result):
        r_ask = client.post("/ask", json={"query": "Analyze timeout", "max_length": 128})
        r_llama = client.post("/llama-inference", json={"message": "Analyze timeout", "max_length": 128})

    for r in (r_ask, r_llama):
        assert r.status_code == 200
        body = r.json()
        assert body["provider"] == "ollama"
        assert body["model_name"] == "qwen2.5-coder:3b"
        assert body["tokens_per_sec"] == 48.2
        assert body["ttft_ms"] == 95.0
        assert body["simulated"] is False
