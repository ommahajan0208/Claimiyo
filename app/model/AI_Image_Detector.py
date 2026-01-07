from pathlib import Path
from huggingface_hub import InferenceClient

client = InferenceClient(
    provider="hf-inference",
    api_key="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",
)

script_dir = Path(__file__).parent
path = script_dir / "ai-generated.jpeg"
output = client.image_classification(path, model="umm-maybe/AI-image-detector")

print(output)