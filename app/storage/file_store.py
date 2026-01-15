"""File storage for uploaded images and documents."""
import logging
import shutil
from pathlib import Path
from typing import Optional, List
from fastapi import UploadFile
from PyPDF2 import PdfReader
from pdf2image import convert_from_path
from app.config import UPLOAD_DIR, MAX_UPLOAD_SIZE_BYTES

logger = logging.getLogger(__name__)


async def save_uploaded_file(claim_id: str, file: UploadFile) -> str:
    """
    Save an uploaded file to the uploads directory.
    
    Args:
        claim_id: Claim identifier to organize files
        file: Uploaded file
        
    Returns:
        Relative path to saved file
    """
    # Create claim-specific directory
    claim_dir = UPLOAD_DIR / claim_id
    claim_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate safe filename
    safe_filename = file.filename.replace("/", "_").replace("\\", "_")
    file_path = claim_dir / safe_filename
    
    # Save file
    try:
        with file_path.open("wb") as buffer:
            content = await file.read()
            
            # Check file size
            if len(content) > MAX_UPLOAD_SIZE_BYTES:
                raise ValueError(f"File size exceeds maximum allowed size of {MAX_UPLOAD_SIZE_BYTES} bytes")
            
            buffer.write(content)
        
        logger.info(f"Saved file: {file_path}")
        
        # Return relative path
        return str(file_path.relative_to(UPLOAD_DIR.parent))
        
    except Exception as e:
        logger.error(f"Error saving file: {e}")
        raise


def get_file_path(relative_path: str) -> Optional[Path]:
    """
    Get absolute path for a relative file path.
    
    Args:
        relative_path: Relative path to file
        
    Returns:
        Absolute Path object or None if file doesn't exist
    """
    abs_path = UPLOAD_DIR.parent / relative_path
    
    if abs_path.exists() and abs_path.is_file():
        return abs_path
    
    logger.warning(f"File not found: {relative_path}")
    return None


def delete_claim_files(claim_id: str):
    """
    Delete all files associated with a claim.
    
    Args:
        claim_id: Claim identifier
    """
    claim_dir = UPLOAD_DIR / claim_id
    
    if claim_dir.exists():
        shutil.rmtree(claim_dir)
        logger.info(f"Deleted files for claim: {claim_id}")


def convert_pdf_to_jpegs(pdf_path: str, claim_id: str) -> List[str]:
    """
    Convert PDF file to JPEG images (one per page).
    
    Args:
        pdf_path: Absolute path to the PDF file
        claim_id: Claim identifier for organizing converted images
        
    Returns:
        List of relative paths to converted JPEG files
        
    Raises:
        ValueError: If conversion fails
    """
    try:
        # Create directory for converted images
        converted_dir = UPLOAD_DIR.parent / "data" / "db" / "converted_images" / claim_id
        converted_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Converting PDF to JPEGs: {pdf_path}")
        
        # Convert PDF to images (one per page)
        # Using poppler for conversion
        images = convert_from_path(pdf_path, dpi=150)
        
        saved_paths = []
        for idx, image in enumerate(images, 1):
            # Save each page as JPEG
            jpeg_filename = f"page_{idx}.jpg"
            jpeg_path = converted_dir / jpeg_filename
            
            # Convert to RGB if necessary (for JPEG compatibility)
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            image.save(jpeg_path, 'JPEG', quality=85)
            
            # Return relative path
            relative_path = str(jpeg_path.relative_to(UPLOAD_DIR.parent))
            saved_paths.append(relative_path)
            
            logger.info(f"Saved converted image: {jpeg_path}")
        
        logger.info(f"Successfully converted PDF to {len(saved_paths)} JPEG(s) for claim {claim_id}")
        return saved_paths
        
    except Exception as e:
        logger.error(f"Error converting PDF to JPEGs: {e}")
        raise ValueError(f"Failed to convert PDF to JPEGs: {str(e)}")

