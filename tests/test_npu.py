import onnxruntime as ort

# Check for the VitisAI Execution Provider
providers = ort.get_available_providers()

print("-" * 30)
if 'VitisAIExecutionProvider' in providers:
    print("🚀 TARGET ACQUIRED: VitisAIExecutionProvider is LOADED.")
    print("Aegis-8645 can now use the XDNA NPU.")
else:
    print("⚠️ WARNING: NPU Provider not found.")
    print(f"Available providers: {providers}")
print("-" * 30)