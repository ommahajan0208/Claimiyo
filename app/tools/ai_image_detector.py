"""AI image detector tool for detecting AI-generated images."""
import logging
from typing import Dict, Any, Optional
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


def detect_ai_image(image_path: str) -> Dict[str, Any]:
    """
    Detect if an image is AI-generated using HuggingFace model.
    
    Args:
        image_path: Path to the image file
        
    Returns:
        Dictionary with AI detection results:
        - is_ai_generated: True if image is AI-generated, False if human-made
        - confidence: Confidence score (0.0 to 1.0) for the prediction
        - artificial_score: Score for 'artificial' label (0.0 to 1.0)
        - human_score: Score for 'human' label (0.0 to 1.0)
        - prediction: "artificial" or "human"
        - error: Error message if detection failed
    """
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

