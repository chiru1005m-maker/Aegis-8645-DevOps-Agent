import onnxruntime.genai as og

# Path to the downloaded model folder
model_path = "C:/Users/Chiranjeevi Chiranth/AMD-Aegis/backend/models"

print("🧠 Aegis is initializing its NPU-backed brain...")

try:
    # This specifically targets the NPU via the GenAI library
    model = og.Model(model_path)
    tokenizer = og.Tokenizer(model)
    print("✅ SUCCESS: Llama-3.1 is loaded into the XDNA NPU!")
except Exception as e:
    print(f"❌ Error loading model: {e}")

def ask_aegis(prompt):
    # Standard Chat Template for Llama-3.1
    full_prompt = f"<|begin_of_text|><|start_header_id|>user<|end_header_id|>\n\n{prompt}<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n"
    
    params = og.GeneratorParams(model)
    params.set_search_options(max_length=256)
    params.input_ids = tokenizer.encode(full_prompt)
    
    generator = og.Generator(model, params)
    
    print("\nAegis:", end=" ", flush=True)
    while not generator.is_done():
        generator.compute_logits()
        generator.generate_next_token()
        new_token = generator.get_next_tokens()[0]
        print(tokenizer.decode([new_token]), end="", flush=True)
    print("\n")
# Quick Test
# ask_aegis("Check system status. Who are you?")