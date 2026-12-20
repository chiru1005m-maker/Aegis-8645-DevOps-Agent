import os
import argparse
from pathlib import Path

try:
    from huggingface_hub import hf_hub_download
except ImportError:
    print("Error: huggingface_hub is not installed.")
    print("Please run: pip install huggingface_hub")
    exit(1)

def download_model(repo_id: str, filename: str, token: str = None):
    """Downloads a model from HuggingFace to backend/models/"""
    
    # Ensure models directory exists
    models_dir = Path(__file__).parent.parent / 'backend' / 'models'
    models_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"Downloading {filename} from {repo_id}...")
    print("This may take a while depending on your internet connection.")
    
    try:
        model_path = hf_hub_download(
            repo_id=repo_id,
            filename=filename,
            local_dir=str(models_dir),
            token=token,
            local_dir_use_symlinks=False
        )
        print(f"\n✅ Success! Model downloaded to: {model_path}")
        print("Hardware mode is now ready to use.")
    except Exception as e:
        print(f"\n❌ Error downloading model: {e}")
        if "401" in str(e) or "Unauthorized" in str(e):
            print("\nThis model requires a HuggingFace token.")
            print("Please run this script again with: python download_npu_model.py --token YOUR_TOKEN")
        
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download NPU ONNX models")
    parser.add_argument('--repo', type=str, default="amd/Llama-3.1-8B-Instruct-ONNX", help="HuggingFace repo ID")
    parser.add_argument('--file', type=str, default="llama-3.1-8b-instruct.onnx", help="Filename to download")
    parser.add_argument('--token', type=str, default=None, help="HuggingFace access token")
    parser.add_argument('--tiny', action='store_true', help="Download a tiny model instead for quick testing")
    
    args = parser.parse_args()
    
    if args.tiny:
        # Override with a small, open model for fast testing without tokens
        print("Using tiny model for testing purposes...")
        args.repo = "onnx-community/TinyLlama-1.1B-Chat-v1.0-ONNX"
        args.file = "model.onnx"
        
    download_model(args.repo, args.file, args.token)
