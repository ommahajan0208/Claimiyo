"""LangChain tool wrappers for insurance claim processing tools."""
import logging
import json
from typing import Dict, Any, List, Optional
from langchain.tools import tool
from app.tools import (
    damage_classifier,
    ocr,
    policy_lookup,
    estimate,
    medical_code_extractor,
    fraud_detector,
    ai_image_detector
)
from app.graph.state_schemas import ClaimState

logger = logging.getLogger(__name__)


@tool
def classify_vehicle_damage(image_path: str) -> str:
    """
    Classifies vehicle damage severity and types from an image.
    
    Use this tool when you need to analyze vehicle damage from an uploaded image.
    The tool will return damage severity (minor/moderate/severe), damage types,
    and confidence score.
    
    Args:
        image_path: Path to the vehicle damage image file
        
    Returns:
        JSON string with damage classification results including:
        - severity: minor, moderate, or severe
        - damage_types: list of damage types (e.g., dent, scratch, broken_glass)
        - confidence: confidence score (0.0 to 1.0)
        - location: damage location on vehicle
    """
    try:
        logger.info(f"Tool called: classify_vehicle_damage with image_path={image_path}")
        result = damage_classifier.classify_damage(image_path)
        return json.dumps(result, indent=2)
    except Exception as e:
        logger.error(f"Error in classify_vehicle_damage: {e}", exc_info=True)
        return json.dumps({
            "error": str(e),
            "severity": "unknown",
            "damage_types": [],
            "confidence": 0.0
        })


@tool
def extract_text_from_image(image_path: str) -> str:
    """
    Extracts text from an image or document using OCR.
    
    Use this tool when you need to read text from uploaded images or documents,
    such as vehicle registration, insurance cards, or medical documents.
    
    Args:
        image_path: Path to the image file
        
    Returns:
        Extracted text string from the image
    """
    try:
        logger.info(f"Tool called: extract_text_from_image with image_path={image_path}")
        text = ocr.extract_text(image_path)
        return text if text else "No text could be extracted from the image."
    except Exception as e:
        logger.error(f"Error in extract_text_from_image: {e}", exc_info=True)
        return f"Error extracting text: {str(e)}"


@tool
def get_policy_information(policy_number: str) -> str:
    """
    Retrieves insurance policy information including coverage limits, deductibles, and coverage types.
    
    Use this tool to check policy details, verify coverage, and understand policy limits
    before making claim decisions.
    
    Args:
        policy_number: The insurance policy number (e.g., CAR-2024-001234 or HEALTH-2024-567890)
        
    Returns:
        JSON string with policy information including:
        - policy_number: Policy identifier
        - policy_type: Type of policy (car or health)
        - coverage_limit: Maximum coverage amount
        - deductible: Policy deductible amount
        - copay: Copay amount (for health policies)
        - coverage_types: List of covered types
        - status: Policy status (active/inactive)
    """
    try:
        logger.info(f"Tool called: get_policy_information with policy_number={policy_number}")
        result = policy_lookup.get_policy_info(policy_number)
        return json.dumps(result, indent=2)
    except Exception as e:
        logger.error(f"Error in get_policy_information: {e}", exc_info=True)
        return json.dumps({
            "error": str(e),
            "policy_number": policy_number,
            "status": "unknown"
        })


@tool
def estimate_repair_cost(claim_type: str, damage_severity: Optional[str] = None, 
                         claim_amount: Optional[float] = None,
                         vehicle_info: Optional[str] = None,
                         diagnosis_codes: Optional[str] = None,
                         policy_info: Optional[str] = None) -> str:
    """
    Estimates repair or medical costs based on claim information.
    
    Use this tool to get cost estimates for either car repairs or medical claims.
    For car claims, provide damage_severity and vehicle_info.
    For health claims, provide claim_amount, diagnosis_codes, and policy_info.
    
    Args:
        claim_type: Type of claim - either "car" or "health"
        damage_severity: For car claims - severity level (minor/moderate/severe/unknown)
        claim_amount: For health claims - the claimed amount
        vehicle_info: For car claims - JSON string with vehicle information (year, make, model)
        diagnosis_codes: For health claims - JSON string array of diagnosis codes
        policy_info: For health claims - JSON string with policy information
        
    Returns:
        JSON string with estimated cost in dollars
    """
    try:
        logger.info(f"Tool called: estimate_repair_cost with claim_type={claim_type}")
        
        input_data = {"claim_type": claim_type}
        
        if claim_type == "car":
            if damage_severity:
                input_data["damage_severity"] = damage_severity
            if vehicle_info:
                try:
                    input_data["vehicle_info"] = json.loads(vehicle_info)
                except:
                    input_data["vehicle_info"] = {}
        elif claim_type == "health":
            if claim_amount:
                input_data["claim_amount"] = float(claim_amount)
            if diagnosis_codes:
                try:
                    input_data["diagnosis_codes"] = json.loads(diagnosis_codes)
                except:
                    input_data["diagnosis_codes"] = []
            if policy_info:
                try:
                    input_data["policy_info"] = json.loads(policy_info)
                except:
                    input_data["policy_info"] = {}
        
        estimated_cost = estimate.estimate_cost(input_data)
        
        return json.dumps({
            "estimated_cost": estimated_cost,
            "claim_type": claim_type,
            "currency": "USD"
        })
    except Exception as e:
        logger.error(f"Error in estimate_repair_cost: {e}", exc_info=True)
        return json.dumps({
            "error": str(e),
            "estimated_cost": 0.0
        })


@tool
def extract_medical_codes(claim_data_json: str) -> str:
    """
    Extracts and validates medical codes (ICD and CPT codes) from health claim data.
    
    Use this tool for health insurance claims to extract diagnosis codes (ICD-10)
    and procedure codes (CPT) from claim information.
    
    Args:
        claim_data_json: JSON string containing claim data with fields like:
        - diagnosis_codes: List of ICD diagnosis codes
        - procedure_codes: List of CPT procedure codes
        - diagnosis: Free text diagnosis description
        - treatment_description: Free text treatment description
        
    Returns:
        JSON string with extracted codes including:
        - diagnosis_codes: List of ICD codes
        - procedure_codes: List of CPT codes
        - diagnosis_valid: Whether diagnosis codes are valid
        - procedure_valid: Whether procedure codes are valid
        - codes_extracted: Whether any codes were extracted
    """
    try:
        logger.info("Tool called: extract_medical_codes")
        claim_data = json.loads(claim_data_json)
        result = medical_code_extractor.extract_codes(claim_data)
        return json.dumps(result, indent=2)
    except Exception as e:
        logger.error(f"Error in extract_medical_codes: {e}", exc_info=True)
        return json.dumps({
            "error": str(e),
            "diagnosis_codes": [],
            "procedure_codes": [],
            "codes_extracted": False
        })


@tool
def check_fraud_indicators(state_json: str) -> str:
    """
    Checks for fraud indicators in a claim.
    
    Use this tool to perform fraud detection checks. This tool analyzes various
    factors like claim amount, timing, consistency, and patterns to identify
    potential fraud.
    
    Args:
        state_json: JSON string containing the claim state with fields like:
        - claim_id: Claim identifier
        - claim_type: Type of claim (car or health)
        - claim_data: Claim information dictionary
        - estimated_amount: Estimated claim amount
        - description: Claim description
        
    Returns:
        JSON string with fraud detection results including:
        - fraud_score: Fraud risk score (0.0 to 1.0)
        - indicators: List of fraud indicators found
        - risk_level: Risk level (low/medium/high)
    """
    try:
        logger.info("Tool called: check_fraud_indicators")
        state_dict = json.loads(state_json)
        # Convert dict to ClaimState-like structure
        result = fraud_detector.check_fraud(state_dict)
        return json.dumps(result, indent=2)
    except Exception as e:
        logger.error(f"Error in check_fraud_indicators: {e}", exc_info=True)
        return json.dumps({
            "error": str(e),
            "fraud_score": 0.0,
            "indicators": [],
            "risk_level": "unknown"
        })


@tool
def detect_ai_generated_image(image_path: str) -> str:
    """
    Detect if an image is AI-generated or human-made.
    
    Use this tool when you need to verify if an uploaded image is AI-generated,
    which could indicate potential fraud or manipulation. The tool uses a
    specialized AI detection model to analyze the image.
    
    Args:
        image_path: Path to the image file to analyze
        
    Returns:
        JSON string with AI detection results including:
        - is_ai_generated: True if image is AI-generated, False if human-made
        - confidence: Confidence score (0.0 to 1.0) for the prediction
        - artificial_score: Score for 'artificial' label (0.0 to 1.0)
        - human_score: Score for 'human' label (0.0 to 1.0)
        - prediction: "artificial" or "human"
    """
    try:
        logger.info(f"Tool called: detect_ai_generated_image with image_path={image_path}")
        result = ai_image_detector.detect_ai_image(image_path)
        return json.dumps(result, indent=2)
    except Exception as e:
        logger.error(f"Error in detect_ai_generated_image: {e}", exc_info=True)
        return json.dumps({
            "error": str(e),
            "is_ai_generated": False,
            "confidence": 0.0,
            "artificial_score": 0.0,
            "human_score": 0.0,
            "prediction": "unknown"
        })


def get_car_agent_tools() -> List:
    """Get list of LangChain tools for car insurance agent."""
    return [
        classify_vehicle_damage,
        extract_text_from_image,
        detect_ai_generated_image,
        get_policy_information,
        estimate_repair_cost
    ]


def get_health_agent_tools() -> List:
    """Get list of LangChain tools for health insurance agent."""
    return [
        extract_medical_codes,
        extract_text_from_image,
        detect_ai_generated_image,
        get_policy_information,
        estimate_repair_cost,
        check_fraud_indicators
    ]

