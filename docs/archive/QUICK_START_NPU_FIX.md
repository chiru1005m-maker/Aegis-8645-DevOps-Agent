# Quick Start: NPU Hardware Integration Fix

## TL;DR - Run This Now

```powershell
# 1. Activate the correct environment
conda activate ryzen-ai-1.7.0

# 2. Set environment variables
$env:RYZEN_AI_INSTALLATION_PATH = "C:\Program Files\RyzenAI\1.7.0"
$env:VITIS_AI_PROFILER = "1"
$env:VOE_CONFIG = "C:\Program Files\RyzenAI\1.7.0\voe-4.0-win_amd64\vaip_config.json"

# 3. Verify setup
python verify_npu_setup.py

# 4. Run tests
python -m pytest backend/npu/test_engine_bugfix.py -v -s --tb=short
```

## What Was Fixed?

Your Aegis-8645 system was stuck in Mock Mode because:
1. ❌ Wrong NPU provider detection (looking for `DmlExecutionProvider` instead of `VitisAIExecutionProvider`)
2. ❌ Missing environment variables (`RYZEN_AI_INSTALLATION_PATH`, `VITIS_AI_PROFILER`, `VOE_CONFIG`)
3. ❌ No path validation or error diagnostics

All of these are now fixed! ✅

## Step-by-Step Instructions

### Step 1: Verify Your Environment

Run the verification script to check your setup:

```powershell
python verify_npu_setup.py
```

This will tell you exactly what's missing or misconfigured.

### Step 2: Activate Correct Environment

The NPU is only visible in the `ryzen-ai-1.7.0` Conda environment:

```powershell
conda activate ryzen-ai-1.7.0
```

### Step 3: Set Environment Variables

```powershell
$env:RYZEN_AI_INSTALLATION_PATH = "C:\Program Files\RyzenAI\1.7.0"
$env:VITIS_AI_PROFILER = "1"
$env:VOE_CONFIG = "C:\Program Files\RyzenAI\1.7.0\voe-4.0-win_amd64\vaip_config.json"
```

### Step 4: Run Tests

```powershell
python -m pytest backend/npu/test_engine_bugfix.py -v -s --tb=short
```

**Expected Result**: Tests should now PASS ✅ (they were failing before to confirm the bug)

### Step 5: Start the System

Once tests pass, start your backend and frontend:

```powershell
# Terminal 1: Start backend
python -m uvicorn backend.api.main:app --reload

# Terminal 2: Start frontend
streamlit run frontend/dashboard.py
```

The dashboard should now show **"Hardware Mode"** instead of "Mock Mode"!

## Alternative: Use Provided Scripts

We've created scripts that do all of this for you:

### PowerShell (Recommended)
```powershell
.\run_tests_in_ryzen_env.ps1
```

### Batch File
```cmd
run_tests_in_ryzen_env.bat
```

## What Changed in the Code?

### backend/npu/engine.py
- ✅ Now checks for `VitisAIExecutionProvider` (correct provider for Ryzen AI NPU)
- ✅ Automatically sets `RYZEN_AI_INSTALLATION_PATH` environment variable
- ✅ Automatically sets `VITIS_AI_PROFILER=1` for telemetry
- ✅ Automatically sets `VOE_CONFIG` path
- ✅ Validates paths and logs warnings if missing
- ✅ Better error diagnostics

### scripts/npu_continuous_inference.py
- ✅ Same environment variable injection as engine.py
- ✅ Can now connect to NPU hardware for continuous inference

## Troubleshooting

### "VitisAIExecutionProvider not available"
- **Cause**: Not in the `ryzen-ai-1.7.0` environment
- **Fix**: Run `conda activate ryzen-ai-1.7.0`

### "RYZEN_AI_INSTALLATION_PATH not set"
- **Cause**: Environment variable not set
- **Fix**: Run `$env:RYZEN_AI_INSTALLATION_PATH = "C:\Program Files\RyzenAI\1.7.0"`

### "Engine still in MOCK mode"
- **Cause**: One of the above issues, or NPU not actually available
- **Fix**: Run `python verify_npu_setup.py` to diagnose

### "Tests still failing"
- **Cause**: Tests are SUPPOSED to fail on unfixed code
- **Fix**: Make sure you're running the FIXED code (all changes applied)

## Verification Checklist

Before running tests, verify:
- [ ] Conda environment is `ryzen-ai-1.7.0` (check with `conda info --envs`)
- [ ] `RYZEN_AI_INSTALLATION_PATH` is set (check with `echo $env:RYZEN_AI_INSTALLATION_PATH`)
- [ ] `VITIS_AI_PROFILER` is set to `1` (check with `echo $env:VITIS_AI_PROFILER`)
- [ ] `VOE_CONFIG` is set (check with `echo $env:VOE_CONFIG`)
- [ ] AMD Ryzen AI NPU is visible in Task Manager
- [ ] All code changes have been applied to `backend/npu/engine.py`

## Expected Test Output

### ✅ Success (After Fix)
```
=== Bug Condition Exploration Results ===
RYZEN_AI_INSTALLATION_PATH: C:\Program Files\RyzenAI\1.7.0
VITIS_AI_PROFILER: 1
VOE_CONFIG: C:\Program Files\RyzenAI\1.7.0\voe-4.0-win_amd64\vaip_config.json
Engine mock mode: False
Available ONNX providers: ['VitisAIExecutionProvider', 'CPUExecutionProvider']
VitisAIExecutionProvider available: True
NPU detected by is_npu_available(): True

=== Test Result ===
✓ All assertions passed - NPU hardware connection successful!
This means the bug is FIXED.
```

### ❌ Failure (Before Fix - Expected)
```
=== Bug Condition Exploration Results ===
RYZEN_AI_INSTALLATION_PATH: None
VITIS_AI_PROFILER: None
VOE_CONFIG: None
Engine mock mode: True
Available ONNX providers: ['CPUExecutionProvider']
VitisAIExecutionProvider available: False
NPU detected by is_npu_available(): False

COUNTEREXAMPLE: RYZEN_AI_INSTALLATION_PATH not set...
```

## Next Steps After Tests Pass

1. **Update Dashboard**: The dashboard should automatically show "Hardware Mode"
2. **Test Workflow**: Run a complete log monitoring workflow
3. **Verify Telemetry**: Check that real NPU metrics appear (not simulated 100-500ms latency)
4. **Monitor Performance**: Watch Task Manager to see NPU utilization during inference

## Files to Review

- `backend/npu/engine.py` - Main NPU integration (all fixes applied here)
- `scripts/npu_continuous_inference.py` - Continuous inference script (also fixed)
- `backend/npu/test_engine_bugfix.py` - Bug exploration tests
- `NPU_FIX_SUMMARY.md` - Detailed technical summary of all changes

## Need Help?

Run the verification script for detailed diagnostics:
```powershell
python verify_npu_setup.py
```

This will tell you exactly what's wrong and how to fix it.

---

**Ready to test?** Run: `.\run_tests_in_ryzen_env.ps1`
