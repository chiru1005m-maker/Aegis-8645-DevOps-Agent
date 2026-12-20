# Aegis-8645 DevOps Agent

A local-first DevOps log analyzer and remediation assistant built for hybrid laptop hardware (**AMD Ryzen 5 8645HS + XDNA NPU + NVIDIA RTX 3050 6 GB Laptop GPU**).

Aegis-8645 monitors plain-text/JSON logs, detects errors, runs root-cause analysis and unified-diff fix generation through **LangGraph**, and reports honest hardware telemetry on a **React + Vite** dashboard.

## Architecture

- **API:** FastAPI (`backend/api/main.py`) with Pydantic v2 settings/schemas, allowlisted log ingestion (`examples/`), async thread-pool offloading, and explicit timeouts.
- **Orchestration:** Two LangGraph workflows:
  - `backend/agents/workflow.py`: `monitor_logs → analyze_error → generate_fix`
  - `backend/langgraph/llama_graph.py`: `npu_inference → metrics_monitor`
- **Pluggable Inference Engine:** `RyzenInferenceEngine` (`backend/npu/engine.py`) backed by `backend/npu/providers/`:
  1. **`OllamaProvider`** *(default hardware path for RTX 3050 6 GB)* — calls local Ollama `http://localhost:11434/api/chat` with `qwen2.5-coder:3b` (Q4, `num_ctx=4096`), returning real `tokens_per_sec`, `ttft_ms`, and latency.
  2. **`RyzenGenAIProvider`** *(optional XDNA NPU path)* — uses `onnxruntime_genai` only when importable **and** `MODEL_PATH` contains a valid `genai_config.json`.
  3. **`MockProvider`** *(explicit only)* — used **only** when `MOCK_MODE=true` or `INFERENCE_PROVIDER=mock`. Mock responses are always labeled `simulated: true`.
- **Honest Telemetry (`backend/services/telemetry.py`):**
  - **CPU & RAM:** `psutil`
  - **GPU (RTX 3050):** `nvidia-smi` utilization % and VRAM used/total (graceful `null` if unavailable)
  - **NPU (AMD XDNA):** `xrt-smi examine` device/driver status (`npu_detected`, `npu_name`, in-process `npu_active`). Live utilization % is reported as `null` (`"unsupported"`) because `xrt-smi examine` does not expose a utilization counter.
- **Frontend:** React 19 + Vite 8 + Recharts (`react-frontend/`) displaying active `provider`, `model_name`, `tokens/sec`, TTFT, GPU VRAM/utilization, honest NPU status, and live `/health` mode badge.

## Quick Start

### 1. Prerequisites
- Python 3.10+
- Node.js 18+
- **For real local LLM inference (recommended):** [Ollama](https://ollama.com/) with a Q4 model sized for 6 GB VRAM:
  ```bash
  ollama pull qwen2.5-coder:3b
  ```
- **Optional (AMD XDNA NPU):** Ryzen AI Software 1.7.0 + `onnxruntime_genai` + a `genai_config.json` model directory.

### 2. Install Dependencies
```bash
# Backend (do NOT overwrite onnxruntime-vitisai inside a Ryzen AI Conda env)
pip install -r requirements.txt

# Frontend
cd react-frontend && npm install && cd ..
```

### 3. Configure `.env`
Copy `.env.example` to `.env` and adjust as needed:
```env
INFERENCE_PROVIDER=auto      # auto | ollama | ryzen_genai | mock
MOCK_MODE=false
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5-coder:3b
OLLAMA_NUM_CTX=4096
ALLOWED_LOG_DIRS=["examples"]
```

### 4. Run Backend & Frontend
On Windows:
```cmd
start_backend.bat   # http://localhost:8000 (docs: /docs)
start_frontend.bat  # http://localhost:5173
```
*(Or `start_all.bat` / `./start_all.sh`.)*

## Key Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Active `provider`, `model_name`, `mode`, `simulated`, `npu_available` |
| `GET` | `/stats` | Cached CPU, RAM, RTX GPU (`nvidia-smi`), and honest NPU (`xrt-smi`) telemetry |
| `POST` | `/ask` | Chat/log analysis via LangGraph; returns `provider`, `model_name`, `tokens_per_sec`, `ttft_ms`, `simulated` |
| `POST` | `/llama-inference` | JSON-body LangGraph inference (`{"message": "...", "max_length": 512}`) |
| `POST` | `/start-monitoring` | Runs log-remediation workflow on a file inside `ALLOWED_LOG_DIRS` (`403` traversal, `404` missing) |

## Testing

```bash
# Deterministic CI smoke suite (mocks xrt-smi, nvidia-smi, and Ollama)
pytest tests/test_api_smoke.py -v

# Frontend lint & production build
cd react-frontend && npx oxlint src && npm run build
```

> **Windows OneDrive note:** Keeping `venv/` and `react-frontend/node_modules/` inside a OneDrive-synced folder can stall `pytest`/`vite build` due to Files On-Demand hydration. Prefer keeping your working clone outside OneDrive (e.g., `C:\dev\AMD-Aegis`) or mark it *"Always keep on this device"*.

## License
MIT
