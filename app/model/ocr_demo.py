"""OCR tool for extracting text from images and documents."""
import logging
from pathlib import Path
from typing import List, Union
import cv2
import pytesseract

logger = logging.getLogger(__name__)


# -----------------------------
# Preprocessing Functions
# -----------------------------
def load_image(image_path: str):
    """Load an image from disk safely."""
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image file not found: {image_path}")

    img = cv2.imread(str(image_path))
    if img is None:
        raise ValueError(f"Failed to read image (corrupt or unsupported): {image_path}")

    return img


def to_grayscale(img):
    """Convert BGR image to grayscale."""
    if len(img.shape) == 2:
        return img  # already grayscale
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def resize_image(gray, scale: float = 1.8):
    """
    Upscale image to improve OCR accuracy.
    Use INTER_CUBIC for better character edges.
    """
    if scale <= 0:
        raise ValueError("scale must be > 0")

    h, w = gray.shape[:2]
    new_w, new_h = int(w * scale), int(h * scale)

    return cv2.resize(gray, (new_w, new_h), interpolation=cv2.INTER_CUBIC)


def denoise_image(gray):
    """
    Denoise to remove JPEG artifacts / sensor noise while preserving text edges.
    """
    # Fast + good for OCR
    return cv2.fastNlMeansDenoising(gray, None, h=10, templateWindowSize=7, searchWindowSize=21)


def adaptive_threshold(gray):
    """
    Adaptive thresholding for uneven lighting / shadows.
    Produces a binary (black-white) image.
    """
    # Make sure text becomes black, background becomes white
    return cv2.adaptiveThreshold(
        gray,
        maxValue=255,
        adaptiveMethod=cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        thresholdType=cv2.THRESH_BINARY,
        blockSize=31,  # must be odd, try 21/31/41 based on image
        C=7            # tweak between 2-12 depending on lighting
    )


def _extract_text_with_conf_filter(img, lang: str = "eng+hin+mar+tam+tel+ben+guj+kan+mal+pan+san+snd+urd", min_conf: int = 70) -> str:
    """
    Extract text from preprocessed image using confidence filtering.
    
    Filters out low-confidence OCR detections to reduce noise and garbage text.
    
    Args:
        img: Preprocessed image (binary/grayscale)
        lang: OCR language code(s). Can be single ("eng") or multiple ("eng+hin+mar").
              Available: eng, hin, mar, tam, tel, ben, guj, kan, mal, pan, san, snd, urd, etc.
        min_conf: Minimum confidence threshold (0-100, default: 70)
        
    Returns:
        Filtered text string with only high-confidence words
    """
    config = "--oem 3 --psm 6"
    data = pytesseract.image_to_data(img, lang=lang, config=config, output_type=pytesseract.Output.DICT)
    
    words = []
    n = len(data["text"])
    for i in range(n):
        txt = data["text"][i].strip()
        # Handle confidence value (can be string, int, or float)
        conf_val = data["conf"][i]
        try:
            conf = int(float(conf_val)) if conf_val else -1
        except (ValueError, TypeError):
            conf = -1
        
        if txt and conf >= min_conf:
            words.append(txt)
    
    return " ".join(words).strip()


def preprocess_for_ocr(image_path: str, scale: float = 1.8):
    """
    Full preprocessing pipeline:
    Load -> Grayscale -> Resize -> Denoise -> Adaptive Threshold
    
    Args:
        image_path: Path to the image file
        scale: Upscaling factor (default=2.0)
        
    Returns:
        Preprocessed binary image ready for OCR
    """
    img = load_image(image_path)
    gray = to_grayscale(img)
    gray = resize_image(gray, scale=scale)
    gray = denoise_image(gray)
    binary = adaptive_threshold(gray)
    return binary


def extract_text(image_path: Union[str, List[str]], lang: str = "eng+hin+mar+tam+tel+ben+guj+kan+mal+pan+san+snd+urd") -> str:
    """
    Extract text from an image or multiple images using OCR with preprocessing.
    
    The preprocessing pipeline improves OCR accuracy by:
    - Converting to grayscale
    - Upscaling the image (1.8×)
    - Denoising to remove artifacts
    - Applying adaptive thresholding for better contrast
    
    Args:
        image_path: Path to the image file, or list of paths to multiple images
        lang: OCR language code(s). Examples:
              - Single language: "eng" (English)
              - Multiple languages: "eng+hin" (English + Hindi)
              - Indian languages: "eng+hin+mar" (English + Hindi + Marathi)
              Available: eng, hin, mar, tam, tel, ben, guj, kan, mal, pan, san, snd, urd
        
    Returns:
        Extracted text string (concatenated if multiple images)
    """
    # Handle list of images
    if isinstance(image_path, list):
        return extract_texts(image_path, lang=lang)
    
    logger.info(f"Extracting text from image: {image_path}")
    
    # Check if file exists
    path = Path(image_path)
    if not path.exists():
        logger.warning(f"Image file not found: {image_path}")
        return ""
    
    try:
        # Preprocess image for better OCR accuracy
        preprocessed = preprocess_for_ocr(str(image_path), scale=1.8)
        
        # Run OCR with confidence filtering to remove low-quality detections
        text = _extract_text_with_conf_filter(preprocessed, lang=lang, min_conf=70)
        
        logger.info(f"Extracted {len(text)} characters from image")
        
        return text
        
    except Exception as e:
        error_msg = f"Error during OCR extraction: {str(e)}"
        logger.error(error_msg, exc_info=True)
        
        # Provide helpful error message for Tesseract installation
        if "tesseract" in str(e).lower() or "TesseractNotFoundError" in str(type(e).__name__):
            raise RuntimeError(
                "Tesseract OCR is not installed or not in your PATH.\n"
                "To install on Windows:\n"
                "1. Download Tesseract from: https://github.com/UB-Mannheim/tesseract/wiki\n"
                "2. Install it (default location: C:\\Program Files\\Tesseract-OCR)\n"
                "3. Add Tesseract to your PATH, or set the path in code:\n"
                "   import pytesseract\n"
                "   pytesseract.pytesseract.tesseract_cmd = r'C:\\Program Files\\Tesseract-OCR\\tesseract.exe'"
            ) from e
        
        raise


def extract_texts(image_paths: List[str], lang: str = "eng+hin+mar+tam+tel+ben+guj+kan+mal+pan+san+snd+urd") -> str:
    """
    Extract text from multiple images using OCR and concatenate results.
    
    Args:
        image_paths: List of paths to image files
        lang: OCR language code(s) (single like "eng" or multiple like "eng+hin")
        
    Returns:
        Concatenated extracted text string from all images
    """
    if not image_paths:
        logger.warning("No image paths provided")
        return ""
    
    logger.info(f"Extracting text from {len(image_paths)} images with language(s): {lang}")
    
    all_text = []
    for idx, image_path in enumerate(image_paths, 1):
        logger.info(f"Processing image {idx}/{len(image_paths)}: {image_path}")
        text = extract_text(image_path, lang=lang)
        if text:
            all_text.append(f"--- From Image {idx} ---\n{text}")
    
    combined_text = "\n\n".join(all_text)
    logger.info(f"Extracted text from {len(image_paths)} images ({len(combined_text)} total characters)")
    
    return combined_text


def main():
    """Main function to run OCR extraction with command-line arguments."""
    import argparse
    
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    parser = argparse.ArgumentParser(description="OCR preprocessing pipeline + extraction")
    parser.add_argument("--image", required=True, help="Path to input image")
    parser.add_argument("--lang", default="eng+hin+mar+tam+tel+ben+guj+kan+mal+pan+san+snd+urd", 
                        help="OCR language(s). Use + to combine. Default: All Indian languages + English")
    parser.add_argument("--save-preprocessed", default=None, help="Path to save preprocessed image (optional)")
    args = parser.parse_args()
    
    print(f"\n{'='*60}")
    print(f"OCR Text Extraction")
    print(f"{'='*60}")
    print(f"Image: {args.image}")
    print(f"Language(s): {args.lang}")
    print(f"{'='*60}\n")
    
    try:
        # Preprocess image
        preprocessed = preprocess_for_ocr(args.image, scale=1.8)
        
        # Optional save preprocessed image
        if args.save_preprocessed:
            # Ensure the path has a file extension (default to .png for binary images)
            save_path = Path(args.save_preprocessed)
            if not save_path.suffix:
                save_path = save_path.with_suffix('.png')
            cv2.imwrite(str(save_path), preprocessed)
            print(f"[OK] Saved preprocessed image -> {save_path}\n")
        
        # Extract text using the main extract_text function
        text = extract_text(args.image, lang=args.lang)
        
        # Print results
        print("Extracted Text:")
        print("-" * 60)
        if text:
            print(text)
        else:
            print("No text could be extracted from the image.")
        print("-" * 60)
        
    except Exception as e:
        print(f"\nError: {str(e)}")
        raise


if __name__ == "__main__":
    main()
