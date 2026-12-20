## AMD Ryzen AI NPU Setup Guide

This guide explains how to configure and use AMD Ryzen AI NPU with the Aegis-8645 DevOps Agent.

## Prerequisites

### Hardware
- AMD Ryzen AI processor with NPU
- Minimum 16GB RAM
- Windows 11 (recommended)

### Software
- Ryzen AI Software 1.7.0
- Voe 4.0 Driver
- Python 3.10+
- Conda environment: `ryzen-ai-1.7.0`

## Installation

### 1. Install Ryzen AI Software

Download and install from AMD:
```
https://www.amd.com/ryzen-ai
```

Default installation path:
```
C:\Program Files\RyzenAI\1.7.0
```

### 2. Set Environment Variables

Add to your system environment variables:

```bash
RYZEN_AI_INSTALLATION_PATH=C:\Program Files\RyzenAI\1.7.0
XLNX_VART_FIRMWARE=C:\Program Files\RyzenAI\1.7.0\voe-4.0-win_amd64
```

### 3. Activate Conda Environment

```bash
conda activate ryzen-ai-1.7.0
```

### 4. Install ONNX Runtime with VitisAI

```bash
pip install onnxruntime-vitisai
```

## Configuration

### Update NPU Engine

The `backend/npu/engine.py` has been updated with proper VitisAI configuration:

```python
vitisai_options = {
    'config_file': 'path/to/vaip_config.json',
    'cacheDir': '.vaip_cache',
    'cacheKey': 'modelcachekey',
    'ai_analyzer_profiling': '1',  # Enable NPU profiling
    'target': 'X1'  # Ryzen AI target
}
```

### VitisAI Config File

Copy the template configuration:

```bash
cp config/vaip_config_template.json config/vaip_config.json
```

Edit `config/vaip_config.json` to match your setup.

## Resolving "No NPU Metrics Available" Error

This error occurs when NPU profiling is not properly enabled. Follow these steps:

### 1. Verify Profiling is Enabled

Check that `ai_analyzer_profiling: '1'` is set in your VitisAI options.

### 2. Verify Target is Set

Ensure `target: 'X1'` is specified for Ryzen AI NPU.

### 3. Check Session Options

```python
sess_options.enable_profiling = True
```

### 4. Verify VitisAI Provider is Active

```python
active_providers = session.get_providers()
print(active_providers)  # Should include 'VitisAIExecutionProvider'
```

### 5. Check Profiling Output

After inference, check for profiling files:

```bash
ls onnxruntime_profile_*.json
```

## Running Continuous Inference

To populate NPU telemetry data:

```bash
python scripts/npu_continuous_inference.py --model path/to/model.onnx --duration 300
```

Options:
- `--model`: Path to ONNX model (required)
- `--duration`: Duration in seconds (default: 300)
- `--interval`: Interval between inferences (default: 1.0)
- `--cpu-only`: Use CPU instead of NPU for testing

## Verifying NPU is Working

### 1. Check Provider Status

```python
import onnxruntime as ort
print(ort.get_available_providers())
# Should include 'VitisAIExecutionProvider'
```

### 2. Run Test Inference

```bash
python scripts/npu_continuous_inference.py --model test_model.onnx --duration 10
```

Check the output for:
- "Active providers: ['VitisAIExecutionProvider', ...]"
- NPU metrics in the summary

### 3. Monitor NPU Utilization

Use Windows Task Manager:
1. Open Task Manager
2. Go to Performance tab
3. Look for NPU utilization graph

## Model Preparation

### Quantization for NPU

Models must be quantized for optimal NPU performance:

```python
# Use Vitis AI Quantizer
from vai_q_onnx import quantize_static

quantize_static(
    model_input='model.onnx',
    model_output='model_quantized.onnx',
    calibration_data_reader=calibration_reader,
    quant_format='QDQ',
    activation_type='QInt8',
    weight_type='QInt8'
)
```

### Supported Operations

Check if your model operations are NPU-compatible:

```bash
python -m onnxruntime.tools.check_model model.onnx --provider VitisAIExecutionProvider
```

## Troubleshooting

### VitisAI Provider Not Loading

**Symptoms:**
- Provider list doesn't include VitisAIExecutionProvider
- Falls back to CPU

**Solutions:**
1. Verify Ryzen AI installation path
2. Check environment variables
3. Reinstall onnxruntime-vitisai
4. Verify driver version (Voe 4.0)

### Low NPU Utilization

**Symptoms:**
- NPU utilization < 20%
- Slow inference times

**Solutions:**
1. Verify model is quantized
2. Check for unsupported operations
3. Increase batch size
4. Review VAIP compilation logs

### Cache Issues

**Symptoms:**
- Slow first inference
- Compilation errors

**Solutions:**
1. Clear cache: `rm -rf .vaip_cache`
2. Verify cache directory permissions
3. Check disk space

### Profiling Data Not Generated

**Symptoms:**
- No onnxruntime_profile_*.json files
- Empty NPU metrics

**Solutions:**
1. Verify `sess_options.enable_profiling = True`
2. Check `ai_analyzer_profiling: '1'` in provider options
3. Ensure write permissions in current directory
4. Check ONNX Runtime version compatibility

## Performance Optimization

### Batch Processing

```python
# Optimal batch sizes
batch_sizes = {
    'llama-3-8b': 1,
    'bert-base': 8,
    'resnet-50': 16
}
```

### Model Caching

First inference compiles the model (slow). Subsequent inferences use cache (fast).

```python
# Cache is stored in:
.vaip_cache/
└── modelcachekey/
    ├── compiled_model.xclbin
    └── metadata.json
```

### Memory Management

```python
# Clear cache periodically
import shutil
shutil.rmtree('.vaip_cache', ignore_errors=True)
```

## Integration with Aegis-8645

### Enable Real NPU Mode

Edit `.env`:

```bash
USE_MOCK_NPU=false
NPU_MODEL_PATH=models/llama-3-8b-quantized.onnx
```

### Monitor NPU in Dashboard

The Streamlit dashboard automatically displays NPU metrics when real mode is enabled:
- Latency (ms)
- Utilization (%)
- Historical trends

## Additional Resources

- [AMD Ryzen AI Documentation](https://www.amd.com/ryzen-ai)
- [ONNX Runtime VitisAI Provider](https://onnxruntime.ai/docs/execution-providers/Vitis-AI-ExecutionProvider.html)
- [Vitis AI GitHub](https://github.com/Xilinx/Vitis-AI)
- [ONNX Model Zoo](https://github.com/onnx/models)

## Support

For issues specific to:
- **Aegis-8645**: Open an issue in this repository
- **Ryzen AI**: Contact AMD support
- **ONNX Runtime**: Check ONNX Runtime GitHub issues
