"""Damage classifier tool for analyzing vehicle damage from images."""
import logging
from typing import Dict, Any, Optional, List, Union
from pathlib import Path
from huggingface_hub import hf_hub_download
from ultralytics import YOLO

logger = logging.getLogger(__name__)

# Class mapping (based on model output: 0=Minor, 1=Moderate, 2=Severe)
CLASS_NAMES = {
    0: "minor",
    1: "moderate",
    2: "severe"
}

# Global model cache
_model: Optional[YOLO] = None
_model_path: Optional[str] = None


def _load_model() -> YOLO:
    """
    Load YOLO model with lazy loading and caching.
    Downloads from HuggingFace if not found locally.
    
    Returns:
        Loaded YOLO model instance
    """
    global _model, _model_path
    
    if _model is not None:
        return _model
    
    logger.info("Loading YOLO damage classification model...")
    
    # Get the model directory (app/model/)
    script_dir = Path(__file__).parent  # app/tools/
    model_dir = script_dir.parent / "model"  # app/model/
    model_file = model_dir / "car-damage.pt"
    
    # Load model (use local if available, otherwise download)
    if not model_file.exists():
        logger.info("Model file not found locally. Downloading from HuggingFace...")
        try:
            model_path = hf_hub_download(
                repo_id="nezahatkorkmaz/car-damage-level-detection-yolov8",
                filename="best.pt"
            )
            logger.info(f"Model downloaded: {model_path}")
        except Exception as e:
            logger.error(f"Failed to download model from HuggingFace: {e}")
            raise
    else:
        model_path = str(model_file)
        logger.info(f"Using local model: {model_path}")
    
    _model_path = model_path
    
    try:
        _model = YOLO(model_path)
        logger.info("Model loaded successfully")
    except Exception as e:
        logger.error(f"Failed to load YOLO model: {e}")
        raise
    
    return _model


def classify_damage(image_path: Union[str, List[str]]) -> Dict[str, Any]:
    """
    Classify damage severity and types from a vehicle image using YOLO model.
    
    Args:
        image_path: Path to the vehicle damage image, or list of paths to multiple images
        
    Returns:
        Dictionary with damage classification results:
        - severity: "minor", "moderate", "severe", or "unknown"
        - confidence: Confidence score (0.0 to 1.0)
        - damage_types: List of damage types (derived from severity)
        - location: Damage location (if detected)
        - error: Error message if classification failed
    """
    # If image_path is a list, call classify_damages instead
    if isinstance(image_path, list):
        return classify_damages(image_path)
    
    # Otherwise, call _classify_single_damage for single image
    return _classify_single_damage(image_path)



def classify_damages(image_paths: List[str]) -> Dict[str, Any]:
    """
    Classify vehicle damage from multiple images and aggregate results.
    
    Args:
        image_paths: List of paths to vehicle damage images
        
    Returns:
        Dictionary with aggregated damage classification results:
        - severity: Highest severity found among all images
        - confidence: Average confidence across all images
        - damage_types: Union of all damage types found
        - per_image_results: List of results for each image
        - error: Error message if classification failed
    """
    if not image_paths:
        return {
            "severity": "unknown",
            "confidence": 0.0,
            "damage_types": [],
            "per_image_results": [],
            "error": "No images provided"
        }
    
    logger.info(f"Classifying damage from {len(image_paths)} images")
    
    per_image_results = []
    all_damage_types = set()
    confidences = []
    severities = []
    
    # Severity ranking for aggregation
    severity_rank = {"unknown": 0, "minor": 1, "moderate": 2, "severe": 3}
    
    for image_path in image_paths:
        result = _classify_single_damage(image_path)
        per_image_results.append({
            "image_path": image_path,
            "result": result
        })
        
        if "error" not in result or result.get("severity") != "unknown":
            if result.get("severity"):
                severities.append(result.get("severity"))
            if result.get("confidence"):
                confidences.append(result.get("confidence"))
            if result.get("damage_types"):
                all_damage_types.update(result.get("damage_types"))
    
    # Aggregate results
    highest_severity = "unknown"
    if severities:
        highest_severity = max(severities, key=lambda x: severity_rank.get(x, 0))
    
    avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
    
    result_dict = {
        "severity": highest_severity,
        "confidence": round(avg_confidence, 2),
        "damage_types": list(all_damage_types),
        "per_image_results": per_image_results,
        "images_analyzed": len(image_paths)
    }
    
    logger.info(f"Aggregated damage classification: {highest_severity} (avg confidence: {avg_confidence:.2f})")
    
    return result_dict


def _classify_single_damage(image_path: str) -> Dict[str, Any]:
    """
    Classify damage severity and types from a single vehicle image using YOLO model.
    
    Args:
        image_path: Path to the vehicle damage image
    
    Returns:
        Dictionary with damage classification results:
        - severity: "minor", "moderate", "severe", or "unknown"
        - confidence: Confidence score (0.0 to 1.0)
        - damage_types: List of damage types (derived from severity)
        - location: Damage location (if detected)
        - error: Error message if classification failed
    """
    logger.info(f"Classifying damage from image: {image_path}")
    
    # Check if file exists
    path = Path(image_path)
    if not path.exists():
        logger.warning(f"Image file not found: {image_path}")
        return {
            "severity": "unknown",
            "confidence": 0.0,
            "damage_types": [],
            "error": "Image file not found"
        }
    
    try:
        # Load model (lazy loading with caching)
        model = _load_model()
        
        # Run inference
        logger.debug(f"Running inference on: {image_path}")
        results = model(image_path)
        
        if not results or len(results) == 0:
            logger.warning("No results returned from model")
            return {
                "severity": "unknown",
                "confidence": 0.0,
                "damage_types": [],
                "error": "No predictions available"
            }
        
        result = results[0]
        
        # Initialize default values
        severity = "unknown"
        confidence = 0.0
        damage_types = []
        location = None
        
        # Check if this is a classification model (has probs) or detection model (has boxes)
        if hasattr(result, 'probs') and result.probs is not None:
            # Classification model - get top prediction
            probs = result.probs
            top5 = probs.top5
            top5conf = probs.top5conf
            
            if len(top5) > 0 and len(top5conf) > 0:
                cls_id = int(top5[0])
                conf = float(top5conf[0])
                severity = CLASS_NAMES.get(cls_id, "unknown").lower()
                confidence = round(conf, 2)
                
                logger.info(f"Classification result: {severity} (confidence: {confidence})")
        
        elif hasattr(result, 'boxes') and result.boxes is not None:
            # Detection model - get highest confidence detection
            boxes = result.boxes
            
            if len(boxes) > 0:
                # Get the detection with highest confidence
                confidences = boxes.conf.tolist()
                classes = boxes.cls.tolist()
                
                if confidences:
                    max_conf_idx = confidences.index(max(confidences))
                    cls_id = int(classes[max_conf_idx])
                    conf = float(confidences[max_conf_idx])
                    
                    severity = CLASS_NAMES.get(cls_id, "unknown").lower()
                    confidence = round(conf, 2)
                    
                    # Try to extract location from bounding boxes if available
                    if hasattr(boxes, 'xyxy') and len(boxes.xyxy) > 0:
                        # Simple location estimation based on box position
                        box = boxes.xyxy[max_conf_idx].tolist()
                        img_width = result.orig_shape[1] if hasattr(result, 'orig_shape') else None
                        if img_width:
                            box_center_x = (box[0] + box[2]) / 2
                            if box_center_x < img_width / 3:
                                location = "left"
                            elif box_center_x > 2 * img_width / 3:
                                location = "right"
                            else:
                                location = "center"
                    
                    logger.info(f"Detection result: {severity} (confidence: {confidence})")
            else:
                logger.warning("No detections found in image")
        
        else:
            logger.warning("Model returned results but no predictions available")
            return {
                "severity": "unknown",
                "confidence": 0.0,
                "damage_types": [],
                "error": "No predictions available from model"
            }
        
        # Map severity to damage types (heuristic mapping)
        damage_type_mapping = {
            "minor": ["scratch", "paint_damage"],
            "moderate": ["dent", "bumper_damage", "paint_damage"],
            "severe": ["structural_damage", "broken_glass", "dent", "bumper_damage"]
        }
        damage_types = damage_type_mapping.get(severity, [])
        
        # Build result dictionary
        result_dict = {
            "severity": severity,
            "confidence": confidence,
            "damage_types": damage_types
        }
        
        if location:
            result_dict["location"] = location
        
        logger.info(f"Damage classification result: {result_dict}")
        
        return result_dict
        
    except Exception as e:
        error_msg = f"Error during damage classification: {str(e)}"
        logger.error(error_msg, exc_info=True)
        return {
            "severity": "unknown",
            "confidence": 0.0,
            "damage_types": [],
            "error": error_msg
        }


def main():
    """Main function to run damage classifier with predefined image."""
    import json
    
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Predefined image path (relative to this file)
    script_dir = Path(__file__).parent
    image_path = script_dir.parent / "model" / "car.jpeg"
    
    print(f"\n{'='*60}")
    print(f"Vehicle Damage Classification")
    print(f"{'='*60}")
    print(f"Image: {image_path}")
    print(f"{'='*60}\n")
    
    # Run classification
    result = classify_damage(str(image_path))
    
    # Print results
    print("Classification Results:")
    print("-" * 60)
    print(json.dumps(result, indent=2))
    print("-" * 60)


if __name__ == "__main__":
    main()
