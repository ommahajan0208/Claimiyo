from huggingface_hub import hf_hub_download
from ultralytics import YOLO

# Class mapping
CLASS_NAMES = {
    0: "Light",
    1: "Moderate",
    2: "Severe"
}

# Download model from Hugging Face
print("Downloading model...")
model_path = hf_hub_download(
    repo_id="nezahatkorkmaz/car-damage-level-detection-yolov8",
    filename="best.pt"
)
print(f"Model downloaded: {model_path}")

# Load model
print("Loading model...")
model = YOLO(model_path)

# Run inference on sample image
image_path = "car.jpg"  # Replace with your image path
print(f"\nRunning inference on: {image_path}")

results = model(image_path)

# Show results
results[0].show()

# Print detections
boxes = results[0].boxes
print("\nDetections:")
for cls_id, conf in zip(boxes.cls.tolist(), boxes.conf.tolist()):
    damage_level = CLASS_NAMES[int(cls_id)]
    print(f"  - Damage: {damage_level}, Confidence: {conf:.2f}")
