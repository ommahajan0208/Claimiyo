from pathlib import Path
from huggingface_hub import hf_hub_download
from ultralytics import YOLO

# Class mapping (based on model output: 01-minor, 02-moderate, 03-severe)
CLASS_NAMES = {
    0: "Minor",
    1: "Moderate",
    2: "Severe"
}

# Get the directory where this script is located
script_dir = Path(__file__).parent
model_file = script_dir / "car-damage.pt"

# Load model (use local if available, otherwise download)
if not model_file.exists():
    print("Model file not found locally. Downloading from HuggingFace...")
    model_path = hf_hub_download(
        repo_id="nezahatkorkmaz/car-damage-level-detection-yolov8",
        filename="best.pt"
    )
    print(f"Model downloaded: {model_path}")
else:
    model_path = str(model_file)
    print(f"Using local model: {model_path}")

# Load YOLO model
model = YOLO(model_path)

# Run inference on sample image
img_path = script_dir / "car.jpeg"
image_path = str(img_path)

print(f"\nRunning inference on: {image_path}")

results = model(image_path)

# Visualize results
# results[0].show() // For Image results

# Print predictions
result = results[0]

# Check if this is a classification model (has probs) or detection model (has boxes)
if hasattr(result, 'probs') and result.probs is not None:
    # Classification model - get top predictions
    probs = result.probs
    top5 = probs.top5
    top5conf = probs.top5conf
    
    print("\nTop Predictions:")
    for idx, (cls_id, conf) in enumerate(zip(top5, top5conf)):
        damage_level = CLASS_NAMES.get(int(cls_id), f"Class {cls_id}")
        print(f"  {idx+1}. Damage: {damage_level}, Confidence: {conf:.2f}")
        
elif hasattr(result, 'boxes') and result.boxes is not None:
    # Detection model
    boxes = result.boxes
    print("\nClass indices:", boxes.cls)
    print("Confidence scores:", boxes.conf)
    
    if len(boxes) > 0:
        print("\nDetections:")
        for cls_id, conf in zip(boxes.cls.tolist(), boxes.conf.tolist()):
            damage_level = CLASS_NAMES.get(int(cls_id), "Unknown")
            print(f"  - Damage: {damage_level}, Confidence: {conf:.2f}")
else:
    print("\nNo predictions available")
