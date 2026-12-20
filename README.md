# Aegis-8645

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109-009688?logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-0.2%2B-1C3C3C)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite-8-646CFF?logo=vite&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-RTX_3050_6GB-76B900?logo=nvidia&logoColor=white)
![AMD XDNA1](https://img.shields.io/badge/AMD_XDNA1-Telemetry-ED1C24?logo=amd&logoColor=white)

Local-first DevOps root-cause analyzer and hardware-aware inference dashboard built with **FastAPI**, **LangGraph**, **React/Vite**, **Ollama** (RTX 3050), and **AMD XDNA** telemetry.

Aegis-8645 inspects plain-text and JSON application logs, isolates failures, runs root-cause analysis and unified-diff remediation through LangGraph workflows, and reports verified CPU/RAM/GPU metrics alongside honest XDNA1 NPU status—never silently falling back to fake data.

---

## Architecture Diagram & Execution Flowchart

### System Architecture Diagram

```mermaid
flowchart LR
    UI["React 19 / Vite 8 Dashboard<br/>(TelemetryDashboard + ChatInterface)"]

    subgraph API["FastAPI Backend (backend/api/main.py)"]
        E1["GET /health"]
        E2["GET /stats"]
        E3["POST /ask"]
        E4["POST /llama-inference"]
        E5["POST /start-monitoring"]
    end

    subgraph LG["LangGraph Workflows"]
        W1["Remediation Graph<br/>monitor_logs → analyze_error → generate_fix"]
        W2["Inference Graph<br/>npu_inference → metrics_monitor"]
    end

    subgraph PROV["Pluggable Provider Chain (RyzenInferenceEngine)"]
        P1["1. OllamaProvider<br/>(RTX 3050 · /api/chat)"]
        P2["2. RyzenGenAIProvider<br/>(XDNA NPU · onnxruntime_genai)"]
        P3["3. MockProvider<br/>(Explicit MOCK_MODE=true only)"]
    end

    subgraph TEL["Telemetry Layer (TelemetryService)"]
        T1["psutil<br/>(CPU & System RAM)"]
        T2["nvidia-smi<br/>(Real RTX 3050 VRAM & GPU%)"]
        T3["xrt-smi examine<br/>(Honest XDNA1 Device Detection)"]
    end

    UI -->|Axios HTTP / JSON| API
    E3 & E4 --> W2
    E5 --> W1
    W1 & W2 --> PROV
    P1 -.fallback if unreachable.-> P2
    P3 -.never auto-selected.-> W2
    E2 --> TEL
    W2 -->|post-inference refresh| TEL
    E1 --> PROV
```

### Execution & Fallback Flowchart

```mermaid
flowchart TD
    subgraph MON["a. POST /start-monitoring — Log Remediation Flow"]
        M0["POST /start-monitoring<br/>(log_path)"] --> M1{"Path inside<br/>ALLOWED_LOG_DIRS?"}
        M1 -- "No (traversal)" --> M403["HTTP 403 Forbidden"]
        M1 -- "Yes" --> M2{"File exists<br/>and is a file?"}
        M2 -- "Missing" --> M404["HTTP 404 Not Found"]
        M2 -- "Invalid / dir" --> M400["HTTP 400 Bad Request"]
        M2 -- "Yes" --> M3["monitor_logs<br/>(parse plain-text / JSON log)"]
        M3 --> M4{"Error<br/>detected?"}
        M4 -- "No" --> MEND["HTTP 200 completed<br/>(detected_error: null)"]
        M4 -- "Yes" --> M5["analyze_error<br/>(root-cause analysis)"]
        M5 --> M6["generate_fix<br/>(unified diff patch)"]
        M6 --> MOK["HTTP 200 completed<br/>(root_cause + suggested_fix diff + stats)"]
    end

    subgraph SEL["b. Provider Selection & Fallback Logic (RyzenInferenceEngine)"]
        S0["INFERENCE_PROVIDER + MOCK_MODE"] --> S2{"INFERENCE_PROVIDER?"}
        S2 -- "mock" --> SMOCK["Explicit MockProvider<br/>(simulated: true)"]
        S2 -- "ollama" --> SOLL["OllamaProvider<br/>(RTX 3050 · /api/chat)"]
        S2 -- "ryzen_genai" --> SGEN["RyzenGenAIProvider<br/>(XDNA NPU · onnxruntime_genai)"]
        S2 -- "other" --> SVAL["ValueError"]
        S2 -- "auto" --> S3{"Ollama daemon<br/>reachable (/api/tags)?"}
        S3 -- "Yes" --> SOLL
        S3 -- "No" --> S4{"RyzenGenAI ready?<br/>(pkg + genai_config.json)"}
        S4 -- "Yes" --> SGEN
        S4 -- "No" --> S5{"MOCK_MODE=true?"}
        S5 -- "Yes" --> SMOCK
        S5 -- "No" --> SERR["RuntimeError<br/>(no real provider available)"]
    end
```

- **Orchestration:** Two compiled `StateGraph` pipelines keep log remediation (`backend/agents/workflow.py`) and interactive inference with telemetry refresh (`backend/langgraph/llama_graph.py`) decoupled and testable.
- **Provider Resolution (`auto` mode):** `RyzenInferenceEngine` ([engine.py](backend/npu/engine.py)) selects `OllamaProvider` when the local Ollama daemon responds, then `RyzenGenAIProvider` only if `onnxruntime_genai` is importable **and** `MODEL_PATH` contains a valid `genai_config.json`. `MockProvider` is used only when explicitly opted into (`INFERENCE_PROVIDER=mock` or `MOCK_MODE=true`, which in `engine.py` short-circuits immediately to `MockProvider` even if a hardware daemon is reachable); otherwise inference fails loudly with a `RuntimeError`.
- **Telemetry Layer:** `TelemetryService` ([telemetry.py](backend/services/telemetry.py)) caches metrics in a thread-safe TTL cache (default `0.5s`) and combines `psutil` (CPU/RAM), `nvidia-smi` (real GPU utilization and VRAM), and `xrt-smi examine` (honest NPU device/driver detection).

---

## Verified Local Hardware Benchmarks (Windows 11)

Measured directly on the target development laptop:

- **System:** Victus by HP Gaming Laptop 15-fb3xxx
- **CPU / iGPU:** AMD Ryzen 5 8645HS w/ Radeon 760M Graphics
- **RAM:** 16 GB
- **dGPU:** NVIDIA GeForce RTX 3050 6GB Laptop GPU
- **Context Budget:** `OLLAMA_NUM_CTX=4096`

| Provider | Model / Target | Accelerator | Memory / VRAM | Throughput | TTFT | Total Latency / Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `ollama` | `llama3.2:3b` | RTX 3050 6 GB | 2.2 GB / 6.0 GB (36%) | **53.7 tok/s** | 8,159 ms (cold load) | 15,182 ms |
| `ryzen_genai` | XDNA1 NPU (`NPU Phoenix`) | Shared RAM | — | Unsupported (driver counter `N/A`) | — | Pluggable backend wired; inactive on XDNA1 LLM |

---

## Honest AMD XDNA1 NPU Status

Live output verified from `C:\Windows\System32\AMD\xrt-smi.exe examine`:

| Field | Verified Value |
| :--- | :--- |
| **Device** | `[0007:00:01.1] \| NPU Phoenix` |
| **XRT Version** | `2.21.0` |
| **NPU Driver Version** | `32.0.20102.4480` |
| **NPU Firmware Version** | `1.5.5.391` |

### Why NPU Utilization Shows `N/A (Driver unsupported)`
`xrt-smi examine` on this XDNA1 driver reports device BDF, name, XRT version, driver version, and firmware version—it does **not** expose a live utilization percentage counter. Rather than fabricating or estimating load numbers, `parse_xrt_smi_output()` intentionally returns:
- `npu_detected: true`
- `npu_name: "NPU Phoenix"` (exact driver string, unspoofed)
- `npu_load: null`
- `npu_load_status: "unsupported"`

The dashboard renders `N/A` alongside `Driver unsupported · Idle / Inference active` (tracked via an in-process thread-safe counter in `TelemetryService`).

### Why `RyzenGenAIProvider` Remains Wired but Inactive
Official AMD `onnxruntime-genai` LLM execution does not target Hawk Point / Phoenix (XDNA1) NPUs. Instead of feeding dummy tensors or claiming fake NPU acceleration, Aegis-8645 routes local LLM workloads to the RTX 3050 via `OllamaProvider` while keeping `RyzenGenAIProvider` ([ryzen_genai.py](backend/npu/providers/ryzen_genai.py)) wired behind `BaseInferenceProvider` so it activates cleanly on supported hardware when `onnxruntime_genai` and a `genai_config.json` model directory are present.

---

## Quick Start & Configuration

### Prerequisites
- **Python** 3.11+
- **Node.js** 18+ (with `npm`)
- **Ollama** installed and running locally with a quantized model sized for 6 GB VRAM:
  ```powershell
  ollama pull llama3.2:3b
  # or for a larger reasoning model:
  ollama pull qwen3:8b
  ```
  *(Note: `.env.example` and `backend/config.py` currently default `OLLAMA_MODEL` to `qwen2.5-coder:3b`; set `OLLAMA_MODEL` in `.env` to match whichever model you pull.)*

### Setup

```powershell
# 1. Copy environment template
copy .env.example .env

# 2. Create and activate Python virtual environment
python -m venv venv
venv\Scripts\activate

# 3. Install backend dependencies
# WARNING: Do NOT overwrite onnxruntime-vitisai inside an AMD Ryzen AI Conda env.
pip install -r requirements.txt

# 4. Install frontend dependencies
cd react-frontend && npm install
```

### Launch

**Backend** (http://localhost:8000 · OpenAPI docs at http://localhost:8000/docs):
```powershell
start_backend.bat
# or directly:
python -m uvicorn backend.api.main:app --reload --host 0.0.0.0 --port 8000
```

**Frontend** (http://localhost:5173):
```powershell
start_frontend.bat
```

*(Convenience scripts `start_all.bat`, `start_backend.sh`, `start_frontend.sh`, and `start_all.sh` are also included in the repo root.)*

### Key `.env` Variables

| Variable | Default (`backend/config.py`) | Description |
| :--- | :--- | :--- |
| `INFERENCE_PROVIDER` | `auto` | Provider selection: `auto`, `ollama`, `ryzen_genai`, or `mock` |
| `MOCK_MODE` | `false` | Explicitly enable `MockProvider` (never auto-enabled on errors) |
| `OLLAMA_MODEL` | `qwen2.5-coder:3b` | Ollama model tag (e.g. `llama3.2:3b` or `qwen3:8b`) |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Local Ollama daemon base URL |
| `OLLAMA_NUM_CTX` | `4096` | Context window / KV-cache budget (minimum `512`) |
| `ALLOWED_LOG_DIRS` | `["examples"]` | JSON list of allowlisted directories for `POST /start-monitoring` |
| `NVIDIA_SMI_PATH` | `nvidia-smi` | Executable name or path for RTX GPU telemetry |
| `XRT_SMI_PATH` | `C:\Windows\System32\AMD\xrt-smi.exe` | Executable path for AMD XDNA `xrt-smi examine` telemetry |

---

## API Endpoints

All blocking inference, workflow, and telemetry calls are offloaded with `asyncio.to_thread()` and guarded by `asyncio.wait_for()` timeouts (`504 Gateway Timeout` on expiry).

| Method | Endpoint | Purpose | Security / Validation Notes |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Reports active `provider`, `model_name`, `mode`, `simulated`, `model_loaded`, and `npu_available` | Live status from the shared `RyzenInferenceEngine`; never reports mock as hardware |
| `GET` | `/stats` | Returns CPU, RAM (`psutil`), RTX GPU (`nvidia-smi`), and honest NPU (`xrt-smi`) telemetry | TTL-cached (`METRICS_CACHE_TTL`), `6s` timeout; `npu_load` is `null` when unsupported |
| `POST` | `/ask` | Interactive DevOps Q&A via LangGraph `llama_graph`; returns `tokens_per_sec`, `ttft_ms`, `provider`, `simulated` | Pydantic v2 JSON body (`query`: 1–4096 chars, `max_length`: 1–2048); `60s` timeout |
| `POST` | `/llama-inference` | Direct LangGraph inference endpoint with full `npu_metrics` and message history | Accepts JSON body (`message`, `max_length`) instead of query params; `60s` timeout |
| `POST` | `/start-monitoring` | Runs `monitor_logs → analyze_error → generate_fix` workflow on a target log file | Resolves `log_path` against `ALLOWED_LOG_DIRS` via `Path.resolve().is_relative_to()` (`403` traversal, `404` missing, `400` invalid/dir); `30s` timeout |

*(A lightweight `GET /` endpoint also returns API name, version, and running status.)*

---

## Testing & Verification

Run the deterministic backend smoke tests and frontend lint/build checks:

```powershell
# Backend API & parser smoke suite (mocks xrt-smi, nvidia-smi, and Ollama HTTP)
python -m pytest tests/test_api_smoke.py -v

# Frontend lint & production build
cd react-frontend && npx oxlint src && npm run build
```

`tests/test_api_smoke.py` runs without requiring an NVIDIA GPU, AMD NPU drivers, or a live Ollama daemon.

---

## Project Structure

```text
AMD-Aegis/
├── backend/
│   ├── config.py                    # Centralized pydantic-settings v2 config
│   ├── api/
│   │   ├── main.py                  # FastAPI app, routes, allowlist & async timeouts
│   │   └── models.py                # Pydantic v2 request/response schemas
│   ├── agents/
│   │   ├── workflow.py              # LangGraph remediation graph
│   │   ├── monitor.py               # Log parsing & error detection node
│   │   ├── analyzer.py              # Root-cause analysis node
│   │   └── generator.py             # Unified-diff fix generation node
│   ├── langgraph/
│   │   ├── llama_graph.py           # LangGraph inference + telemetry graph
│   │   ├── llama_graph_state.py     # Typed graph state
│   │   ├── npu_inference_node.py    # Provider execution node
│   │   └── metrics_monitor_node.py  # Post-inference telemetry refresh node
│   ├── npu/
│   │   ├── engine.py                # RyzenInferenceEngine facade & provider selection
│   │   └── providers/
│   │       ├── base.py              # BaseInferenceProvider & InferenceResult
│   │       ├── ollama.py            # Ollama /api/chat provider (RTX 3050 path)
│   │       ├── ryzen_genai.py       # AMD onnxruntime_genai XDNA provider
│   │       └── mock.py              # Explicit-only MockProvider (simulated=True)
│   ├── services/
│   │   ├── inference.py             # Async wrapper around LangGraph + shared engine
│   │   └── telemetry.py             # psutil, nvidia-smi, and xrt-smi collectors
│   └── state/
│       └── graph_state.py           # State schema for remediation workflow
├── react-frontend/
│   ├── .oxlintrc.json               # Oxlint configuration
│   ├── package.json                 # React 19, Vite 8, Recharts, Axios
│   ├── vite.config.js               # Vite configuration
│   └── src/
│       ├── App.jsx
│       ├── services/api.js          # Typed Axios client (/health, /stats, /ask)
│       └── components/
│           ├── ChatInterface.jsx    # Agent chat & response metadata UI
│           └── TelemetryDashboard.jsx # Live CPU, GPU/VRAM & honest NPU dashboard
├── config/
│   └── vaip_config_template.json    # Vitis AI EP config template
├── examples/                        # Sample allowlisted logs for /start-monitoring
│   ├── sample_clean.log
│   ├── sample_error.log
│   ├── sample_exception.log
│   ├── sample_json.log
│   └── massive_error.log
├── scripts/                         # Hardware verification & diagnostic utilities
├── tests/
│   └── test_api_smoke.py            # Deterministic FastAPI, provider & parser tests
├── docs/                            # NPU setup notes & archived phase reports
├── .env.example                     # Environment configuration template
├── requirements.txt                 # Python dependencies
├── start_backend.bat / .sh          # Backend launch scripts
├── start_frontend.bat / .sh         # Frontend launch scripts
└── start_all.bat / .sh              # Combined launch scripts
```

---

## Engineering Highlights & Roadmap

### Engineering Highlights
- **No silent mocks:** `MockProvider` never hides a missing daemon or broken driver; mock responses require explicit `MOCK_MODE=true` or `INFERENCE_PROVIDER=mock` and propagate `simulated: true` end-to-end to the UI.
- **Honest hardware telemetry:** Real RTX 3050 GPU% and VRAM via `nvidia-smi` paired with exact `xrt-smi examine` identity and `N/A (Driver unsupported)` when no live NPU utilization counter exists.
- **Path-traversal protection:** `POST /start-monitoring` resolves candidate paths with `Path.resolve()` and enforces containment within `ALLOWED_LOG_DIRS` via `is_relative_to()` before touching disk.
- **Non-blocking async API:** Blocking inference, LangGraph workflows, and subprocess telemetry execute in worker threads (`asyncio.to_thread`) with explicit timeouts and TTL caching so `/stats` and `/health` stay responsive under load.
- **Pluggable provider chain:** `BaseInferenceProvider` isolates `OllamaProvider`, `RyzenGenAIProvider`, and `MockProvider` behind a shared contract returning consistent `tokens_per_sec`, `ttft_ms`, and `latency_ms` metrics.

### Roadmap
- [ ] Markdown rendering in the React chat UI (including formatted code blocks and unified diffs).
- [ ] GitHub Actions CI workflow running `pytest tests/test_api_smoke.py -v`, `oxlint`, and `npm run build` on pull requests.
- [ ] `qwen3:8b` vs `llama3.2:3b` warm/cold benchmark comparison on RTX 3050 6 GB (VRAM footprint, TTFT, and decode throughput).
