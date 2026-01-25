"""AI image detector tool for detecting AI-generated images."""
import logging
from typing import Dict, Any, Optional, List, Union
from pathlib import Path
from huggingface_hub import InferenceClient
from app.config import HUGGINGFACE_API_KEY

logger = logging.getLogger(__name__)

# Model configuration
AI_DETECTION_MODEL = "umm-maybe/AI-image-detector"

# Global client cache
_client: Optional[InferenceClient] = None


def _get_client() -> InferenceClient:
    """
    Get or create HuggingFace InferenceClient with lazy loading and caching.
    
    Returns:
        InferenceClient instance
    """
    global _client
    
    if _client is not None:
        return _client
    
    logger.info("Initializing HuggingFace InferenceClient for AI image detection...")
    
    try:
        _client = InferenceClient(
            provider="hf-inference",
            api_key=HUGGINGFACE_API_KEY,
        )
        logger.info("HuggingFace InferenceClient initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize HuggingFace InferenceClient: {e}")
        raise
    
    return _client


def detect_ai_image(image_path: Union[str, List[str]]) -> Dict[str, Any]:
    """
    Detect if an image is AI-generated using HuggingFace model.
    
    Args:
        image_path: Path to the image file, or list of paths to multiple images
        
    Returns:
        Dictionary with AI detection results:
        - is_ai_generated: True if image is AI-generated, False if human-made
        - confidence: Confidence score (0.0 to 1.0) for the prediction
        - artificial_score: Score for 'artificial' label (0.0 to 1.0)
        - human_score: Score for 'human' label (0.0 to 1.0)
        - prediction: "artificial" or "human"
        - error: Error message if detection failed
    """
    # Handle list of images
    if isinstance(image_path, list):
        return detect_ai_images(image_path)
    logger.info(f"Detecting AI image from: {image_path}")
    
    # Check if file exists
    path = Path(image_path)
    if not path.exists():
        logger.warning(f"Image file not found: {image_path}")
        return {
            "is_ai_generated": False,
            "confidence": 0.0,
            "artificial_score": 0.0,
            "human_score": 0.0,
            "prediction": "unknown",
            "error": "Image file not found"
        }
    
    try:
        # Get client
        client = _get_client()
        
        # Run inference
        logger.debug(f"Running AI detection inference on: {image_path}")
        output = client.image_classification(path, model=AI_DETECTION_MODEL)
        
        if not output or len(output) == 0:
            logger.warning("No results returned from AI detection model")
            return {
                "is_ai_generated": False,
                "confidence": 0.0,
                "artificial_score": 0.0,
                "human_score": 0.0,
                "prediction": "unknown",
                "error": "No predictions available"
            }
        
       
        artificial_score = 0.0
        human_score = 0.0
        prediction = "unknown"
        confidence = 0.0
        
        for element in output:
            # Handle ImageClassificationOutputElement objects
            try:
                # Try to access label and score attributes directly
                label = getattr(element, 'label', None)
                score = getattr(element, 'score', None)
                
                # If attributes don't exist, try string representation
                if label is None or score is None:
                    element_str = str(element).lower()
                    if 'artificial' in element_str:
                        label = 'artificial'
                    elif 'human' in element_str:
                        label = 'human'
                
                if label and score is not None:
                    label_lower = str(label).lower()
                    score_float = float(score)
                    
                    if 'artificial' in label_lower:
                        artificial_score = score_float
                    elif 'human' in label_lower:
                        human_score = score_float
            except Exception as e:
                logger.warning(f"Error parsing output element: {e}, element: {element}")
                continue
        
        # Determine prediction based on scores
        if artificial_score > human_score:
            prediction = "artificial"
            is_ai_generated = True
            confidence = artificial_score
        elif human_score > artificial_score:
            prediction = "human"
            is_ai_generated = False
            confidence = human_score
        else:
            # Equal scores or no clear winner - default to human
            prediction = "human"
            is_ai_generated = False
            confidence = human_score
        
        # Round confidence for readability
        confidence = round(confidence, 4)
        artificial_score = round(artificial_score, 4)
        human_score = round(human_score, 4)
        
        result_dict = {
            "is_ai_generated": is_ai_generated,
            "confidence": confidence,
            "artificial_score": artificial_score,
            "human_score": human_score,
            "prediction": prediction
        }
        
        logger.info(
            f"AI detection result: {prediction} (confidence: {confidence}), "
            f"artificial_score: {artificial_score}, human_score: {human_score}"
        )
        
        return result_dict
        
    except Exception as e:
        error_msg = f"Error during AI image detection: {str(e)}"
        logger.error(error_msg, exc_info=True)
        return {
            "is_ai_generated": False,
            "confidence": 0.0,
            "artificial_score": 0.0,
            "human_score": 0.0,
            "prediction": "unknown",
            "error": error_msg
        }


def detect_ai_images(image_paths: List[str]) -> Dict[str, Any]:
    """
    Detect if multiple images are AI-generated and aggregate results.
    
    Args:
        image_paths: List of paths to image files
        
    Returns:
        Dictionary with aggregated AI detection results:
        - is_ai_generated: True if any image is AI-generated
        - confidence: Average confidence across all images
        - artificial_score: Average artificial score
        - human_score: Average human score
        - prediction: "artificial" or "human"
        - per_image_results: List of results for each image
        - error: Error message if detection failed
    """
    if not image_paths:
        return {
            "is_ai_generated": False,
            "confidence": 0.0,
            "artificial_score": 0.0,
            "human_score": 0.0,
            "prediction": "unknown",
            "per_image_results": [],
            "error": "No images provided"
        }
    
    logger.info(f"Detecting AI images from {len(image_paths)} images")
    
    per_image_results = []
    artificial_scores = []
    human_scores = []
    ai_generated_count = 0
    
    for image_path in image_paths:
        result = detect_ai_image(image_path)
        per_image_results.append({
            "image_path": image_path,
            "result": result
        })
        
        if "error" not in result:
            artificial_scores.append(result.get("artificial_score", 0.0))
            human_scores.append(result.get("human_score", 0.0))
            if result.get("is_ai_generated"):
                ai_generated_count += 1
    
    # Aggregate results
    avg_artificial = sum(artificial_scores) / len(artificial_scores) if artificial_scores else 0.0
    avg_human = sum(human_scores) / len(human_scores) if human_scores else 0.0
    
    # Consider AI-generated if any image is AI-generated
    is_ai_generated = ai_generated_count > 0
    
    # Confidence is the average of the maximum scores
    if artificial_scores or human_scores:
        max_scores = [max(a, h) for a, h in zip(artificial_scores, human_scores)]
        confidence = sum(max_scores) / len(max_scores) if max_scores else 0.0
    else:
        confidence = 0.0
    
    # Determine prediction
    if avg_artificial > avg_human:
        prediction = "artificial"
    else:
        prediction = "human"
    
    result_dict = {
        "is_ai_generated": is_ai_generated,
        "confidence": round(confidence, 4),
        "artificial_score": round(avg_artificial, 4),
        "human_score": round(avg_human, 4),
        "prediction": prediction,
        "per_image_results": per_image_results,
        "images_analyzed": len(image_paths),
        "ai_generated_count": ai_generated_count
    }
    
    logger.info(f"Aggregated AI detection: {prediction} (avg confidence: {confidence:.4f})")
    
    return result_dict


def main():
    """Main function to run AI image detector with predefined image."""
    import json
    
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Predefined image path (relative to this file)
    script_dir = Path(__file__).parent
    image_path = script_dir.parent / "model" / "ai-generated.jpeg"
    
    print(f"\n{'='*60}")
    print(f"AI Image Detection")
    print(f"{'='*60}")
    print(f"Image: {image_path}")
    print(f"{'='*60}\n")
    
    # Run detection
    result = detect_ai_image(str(image_path))
    
    # Print results
    print("Detection Results:")
    print("-" * 60)
    print(json.dumps(result, indent=2))
    print("-" * 60)


if __name__ == "__main__":
    main()

