# AMD Ryzen AI NPU Quick Reference

## Critical Configuration

### VitisAI Provider Options (Already Configured)

```python
vitisai_options = {
    'ai_analyzer_profiling': '1',  # ✅ CRITICAL: Enables NPU metrics
    'target': 'X1',                # ✅ CRITICAL: Ryzen AI target
    'config_file': 'path/to/vaip_config.json',
    'cacheDir': '.vaip_cache',
    'cacheKey': 'modelcachekey'
}
```

## Environment Variables

```bash
RYZEN_AI_INSTALLATION_PATH=C:\Program Files\RyzenAI\1.7.0
XLNX_VART_FIRMWARE=C:\Program Files\RyzenAI\1.7.0\voe-4.0-win_amd64
USE_MOCK_NPU=false
NPU_MODEL_PATH=models/your-model.onnx
```

## Quick Commands

### Start Backend with NPU
```bash
python -m uvicorn backend.api.main:app --host 0.0.0.0 --port 8000
```

### Run Continuous Inference
```bash
python scripts/npu_continuous_inference.py --model path/to/model.onnx --duration 300
```

### Check NPU Status
```python
import onnxruntime as ort
print(ort.get_available_providers())
# Should include: 'VitisAIExecutionProvider'
```

### View Profiling Data
```bash
# Profiling files are generated after inference
ls onnxruntime_profile_*.json
```

## Troubleshooting Checklist

- [ ] Ryzen AI 1.7.0 installed
- [ ] Voe 4.0 driver installed
- [ ] Environment variables set
- [ ] `ai_analyzer_profiling: '1'` configured
- [ ] `target: 'X1'` configured
- [ ] VitisAIExecutionProvider in active providers
- [ ] Model is quantized (INT8)
- [ ] Profiling enabled in session options

## Common Issues

| Issue | Solution |
|-------|----------|
| No NPU metrics | Verify `ai_analyzer_profiling: '1'` |
| VitisAI not loading | Check RYZEN_AI_INSTALLATION_PATH |
| Low utilization | Quantize model, increase batch size |
| Slow first inference | Normal - model compilation |
| Cache errors | Clear `.vaip_cache` directory |

## Performance Tips

1. **Quantize models** to INT8 for NPU
2. **Use batch processing** when possible
3. **Keep cache** for faster subsequent runs
4. **Monitor profiling data** for optimization
5. **Update drivers** regularly

## File Locations

- **NPU Engine**: `backend/npu/engine.py`
- **Config Template**: `config/vaip_config_template.json`
- **Monitoring Script**: `scripts/npu_continuous_inference.py`
- **Steering Guide**: `.kiro/steering/ryzen-ai-npu-monitoring.md`
- **Full Setup**: `docs/NPU_SETUP.md`

## Support Resources

- AMD Ryzen AI: https://www.amd.com/ryzen-ai
- ONNX Runtime: https://onnxruntime.ai
- Vitis AI: https://github.com/Xilinx/Vitis-AI
