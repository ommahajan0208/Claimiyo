"""Medical code extractor tool for ICD and CPT codes."""
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)


def extract_codes(claim_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract and validate medical codes from claim data.
    
    Args:
        claim_data: Claim information dictionary
        
    Returns:
        Dictionary with extracted diagnosis and procedure codes
        
    Note:
        This is a stub implementation. In production, integrate with:
        - Medical coding APIs
        - ICD-10 and CPT code databases
        - NLP for extracting codes from medical text
        - Code validation services
    """
    logger.info("Extracting medical codes from claim")
    
    # Extract codes directly if provided
    diagnosis_codes = claim_data.get("diagnosis_codes", [])
    procedure_codes = claim_data.get("procedure_codes", [])
    
    # Validate codes (stub - in production, check against official code lists)
    valid_diagnosis = _validate_icd_codes(diagnosis_codes)
    valid_procedure = _validate_cpt_codes(procedure_codes)
    
    # If codes not provided, attempt to extract from text (stub)
    if not diagnosis_codes:
        diagnosis_text = claim_data.get("diagnosis", "")
        diagnosis_codes = _extract_codes_from_text(diagnosis_text, "ICD")
    
    if not procedure_codes:
        treatment_text = claim_data.get("treatment_description", "")
        procedure_codes = _extract_codes_from_text(treatment_text, "CPT")
    
    result = {
        "diagnosis_codes": diagnosis_codes,
        "procedure_codes": procedure_codes,
        "diagnosis_valid": valid_diagnosis,
        "procedure_valid": valid_procedure,
        "codes_extracted": bool(diagnosis_codes or procedure_codes)
    }
    
    logger.info(f"Extracted {len(diagnosis_codes)} ICD codes and {len(procedure_codes)} CPT codes")
    
    return result


def _validate_icd_codes(codes: List[str]) -> bool:
    """
    Validate ICD codes.
    
    In production, check against ICD-10 database.
    """
    if not codes:
        return False
    
    # Mock validation - just check format
    for code in codes:
        if not isinstance(code, str) or len(code) < 3:
            return False
    
    return True


def _validate_cpt_codes(codes: List[str]) -> bool:
    """
    Validate CPT codes.
    
    In production, check against CPT code database.
    """
    if not codes:
        return False
    
    # Mock validation - CPT codes are typically 5 digits
    for code in codes:
        if not isinstance(code, str) or len(code) != 5:
            return False
        if not code.isdigit():
            return False
    
    return True


def _extract_codes_from_text(text: str, code_type: str) -> List[str]:
    """
    Extract medical codes from free text using NLP.
    
    This is a stub. In production, use:
    - Medical NLP models (scispaCy, BioBERT)
    - Code extraction APIs
    - Rule-based extraction with regex
    """
    # Mock extraction - return empty list
    # In production, implement actual code extraction
    return []
