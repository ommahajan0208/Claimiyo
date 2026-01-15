"""OCR tool for extracting text from images and documents."""
import logging
from pathlib import Path
from typing import List, Union

logger = logging.getLogger(__name__)


def extract_text(image_path: Union[str, List[str]]) -> str:
    """
    Extract text from an image or multiple images using OCR.
    
    Args:
        image_path: Path to the image file, or list of paths to multiple images
        
    Returns:
        Extracted text string (concatenated if multiple images)
        
    Note:
        This is a stub implementation. In production, integrate with:
        - pytesseract (Tesseract OCR)
        - Cloud OCR APIs (AWS Textract, Google Document AI, Azure OCR)
        - EasyOCR or PaddleOCR for better accuracy
    """
    # Handle list of images
    if isinstance(image_path, list):
        return extract_texts(image_path)
    
    logger.info(f"Extracting text from image: {image_path}")
    
    # Check if file exists
    path = Path(image_path)
    if not path.exists():
        logger.warning(f"Image file not found: {image_path}")
        return ""
    
    # Mock OCR result (replace with actual OCR)
    # In production:
    # import pytesseract
    # from PIL import Image
    # image = Image.open(image_path)
    # text = pytesseract.image_to_string(image)
    
    mock_text = """
    Vehicle Registration: ABC-1234
    Make: Toyota
    Model: Camry
    Year: 2020
    Date of Incident: 2024-01-15
    """
    
    logger.info(f"Extracted {len(mock_text)} characters from image")
    
    return mock_text.strip()


def extract_texts(image_paths: List[str]) -> str:
    """
    Extract text from multiple images using OCR and concatenate results.
    
    Args:
        image_paths: List of paths to image files
        
    Returns:
        Concatenated extracted text string from all images
    """
    if not image_paths:
        logger.warning("No image paths provided")
        return ""
    
    logger.info(f"Extracting text from {len(image_paths)} images")
    
    all_text = []
    for idx, image_path in enumerate(image_paths, 1):
        logger.info(f"Processing image {idx}/{len(image_paths)}: {image_path}")
        text = extract_text(image_path)
        if text:
            all_text.append(f"--- From Image {idx} ---\n{text}")
    
    combined_text = "\n\n".join(all_text)
    logger.info(f"Extracted text from {len(image_paths)} images ({len(combined_text)} total characters)")
    
    return combined_text