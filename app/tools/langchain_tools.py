"""LangChain tool wrappers for insurance claim processing tools."""
import logging
import json
import re
from pathlib import Path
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
from app.config import UPLOAD_DIR

logger = logging.getLogger(__name__)


def _is_placeholder_value(value: str) -> bool:
    """Return True when a tool input value is effectively an empty placeholder."""
    if not isinstance(value, str):
        return False

    normalized = value.strip().lower()
    placeholders = {
        "",
        "none",
        "null",
        "nil",
        "n/a",
        "na",
        "none (no document images provided)",
        "no document images provided",
        "no images provided",
    }
    return normalized in placeholders or normalized.startswith("none (")


def _parse_image_paths(value: str) -> List[str]:
    """Parse one or more image paths from a flexible string input."""
    if not isinstance(value, str):
        return []

    raw = value.strip()
    if not raw:
        return []

    # Support JSON-array style input.
    if raw.startswith("[") and raw.endswith("]"):
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                return [str(item).strip() for item in parsed if str(item).strip()]
        except Exception:
            pass

    # Support bullet lists, newline-separated paths, and comma-separated paths.
    segments = re.split(r"[\n,]+", raw)
    paths: List[str] = []
    for segment in segments:
        cleaned = segment.strip().lstrip("-*").strip().strip("\"'")
        if cleaned and not _is_placeholder_value(cleaned):
            paths.append(cleaned)

    return paths


def _extract_balanced_value(text: str, key: str, open_char: str, close_char: str) -> Optional[str]:
    """Extract a balanced {...} or [...] value after key= from a free-form action input string."""
    key_match = re.search(rf"{re.escape(key)}\s*=", text)
    if not key_match:
        return None

    start = text.find(open_char, key_match.end())
    if start == -1:
        return None

    depth = 0
    for idx in range(start, len(text)):
        ch = text[idx]
        if ch == open_char:
            depth += 1
        elif ch == close_char:
            depth -= 1
            if depth == 0:
                return text[start: idx + 1]

    return None


def _parse_estimate_action_blob(raw_input: str) -> Dict[str, Any]:
    """Parse key=value style ReAct action input into estimate_repair_cost arguments."""
    if not isinstance(raw_input, str):
        return {}

    parsed: Dict[str, Any] = {}

    claim_type_match = re.search(r'claim_type\s*=\s*["\']?(car|health)["\']?', raw_input, re.IGNORECASE)
    if claim_type_match:
        parsed["claim_type"] = claim_type_match.group(1).lower()

    severity_match = re.search(r'damage_severity\s*=\s*["\']?(minor|moderate|severe|unknown)["\']?', raw_input, re.IGNORECASE)
    if severity_match:
        parsed["damage_severity"] = severity_match.group(1).lower()

    claim_amount_match = re.search(r'claim_amount\s*=\s*([0-9]+(?:\.[0-9]+)?)', raw_input, re.IGNORECASE)
    if claim_amount_match:
        try:
            parsed["claim_amount"] = float(claim_amount_match.group(1))
        except Exception:
            pass

    policy_info_blob = _extract_balanced_value(raw_input, "policy_info", "{", "}")
    if policy_info_blob:
        try:
            parsed["policy_info"] = json.loads(policy_info_blob)
        except Exception:
            pass

    vehicle_info_blob = _extract_balanced_value(raw_input, "vehicle_info", "{", "}")
    if vehicle_info_blob:
        try:
            parsed["vehicle_info"] = json.loads(vehicle_info_blob)
        except Exception:
            pass

    diagnosis_codes_blob = _extract_balanced_value(raw_input, "diagnosis_codes", "[", "]")
    if diagnosis_codes_blob:
        try:
            parsed["diagnosis_codes"] = json.loads(diagnosis_codes_blob)
        except Exception:
            pass

    return parsed


def _resolve_image_path(path_str: str) -> str:
    """Resolve a model-provided image path into a local filesystem path when possible."""
    candidate = path_str.strip()
    if not candidate:
        return candidate

    path_obj = Path(candidate)
    if path_obj.exists():
        return str(path_obj)

    normalized = candidate.replace("\\", "/")

    # Repair a common LLM typo: 7-digit date segment in CLM IDs (e.g., 2026043 -> 20260403).
    claim_match = re.search(r"(CLM-)(\d{7})(-[A-Za-z0-9]{8})", normalized)
    normalized_variants = [normalized]
    if claim_match:
        date_7 = claim_match.group(2)
        fixed_date = f"{date_7[:6]}{date_7[6:].zfill(2)}"
        normalized_variants.append(
            normalized.replace(
                f"{claim_match.group(1)}{date_7}{claim_match.group(3)}",
                f"{claim_match.group(1)}{fixed_date}{claim_match.group(3)}",
                1,
            )
        )

    data_root = UPLOAD_DIR.parent
    project_root = data_root.parent

    probe_paths = []
    for variant in normalized_variants:
        probe_paths.extend([
            data_root / variant,   # uploads/... -> data/uploads/...
            project_root / variant,  # data/uploads/... -> <project>/data/uploads/...
        ])

    for probe in probe_paths:
        if probe.exists():
            return str(probe)

    # Fallback: if filename is unique in uploads, recover the full path.
    file_name = Path(normalized).name
    if file_name:
        matches = list((UPLOAD_DIR).glob(f"**/{file_name}"))
        if len(matches) == 1:
            return str(matches[0])

    return candidate


def _parse_and_resolve_image_paths(value: str) -> List[str]:
    """Parse one or more input image paths and resolve each to a valid local path when possible."""
    return [_resolve_image_path(path) for path in _parse_image_paths(value)]


def _safe_parse_json_object(value: Any) -> Optional[Dict[str, Any]]:
    """Parse a JSON object from a possibly-serialized value."""
    if isinstance(value, dict):
        return value
    if not isinstance(value, str):
        return None

    candidate = value.strip()
    if not candidate.startswith("{"):
        return None

    try:
        parsed = json.loads(candidate)
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None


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
        image_paths = _parse_and_resolve_image_paths(image_path)
        if not image_paths:
            return json.dumps({
                "error": "No image paths provided",
                "severity": "unknown",
                "damage_types": [],
                "confidence": 0.0,
            }, indent=2)

        result = damage_classifier.classify_damage(
            image_paths[0] if len(image_paths) == 1 else image_paths
        )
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
        image_paths = _parse_and_resolve_image_paths(image_path)
        if not image_paths:
            return "No image paths provided."

        extracted_chunks = []
        for path in image_paths:
            text = ocr.extract_text(path)
            if text:
                extracted_chunks.append(text)

        if not extracted_chunks:
            return "No text could be extracted from the image."

        return "\n\n---\n\n".join(extracted_chunks)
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
        parsed = _safe_parse_json_object(policy_number)
        if parsed and isinstance(parsed.get("policy_number"), str):
            policy_number = parsed["policy_number"]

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
        if isinstance(claim_type, str) and "=" in claim_type:
            parsed_blob = _parse_estimate_action_blob(claim_type)
            if parsed_blob:
                claim_type = str(parsed_blob.get("claim_type", claim_type))
                if damage_severity is None:
                    damage_severity = parsed_blob.get("damage_severity")
                if claim_amount is None and parsed_blob.get("claim_amount") is not None:
                    claim_amount = parsed_blob.get("claim_amount")
                if vehicle_info is None and parsed_blob.get("vehicle_info") is not None:
                    vehicle_info = json.dumps(parsed_blob.get("vehicle_info"))
                if diagnosis_codes is None and parsed_blob.get("diagnosis_codes") is not None:
                    diagnosis_codes = json.dumps(parsed_blob.get("diagnosis_codes"))
                if policy_info is None and parsed_blob.get("policy_info") is not None:
                    policy_info = json.dumps(parsed_blob.get("policy_info"))

        parsed_claim_type = _safe_parse_json_object(claim_type)
        if parsed_claim_type:
            claim_type = str(parsed_claim_type.get("claim_type", claim_type))
            if damage_severity is None:
                damage_severity = parsed_claim_type.get("damage_severity")
            if claim_amount is None and parsed_claim_type.get("claim_amount") is not None:
                claim_amount = parsed_claim_type.get("claim_amount")
            if vehicle_info is None and parsed_claim_type.get("vehicle_info") is not None:
                vehicle_info = json.dumps(parsed_claim_type.get("vehicle_info"))
            if diagnosis_codes is None and parsed_claim_type.get("diagnosis_codes") is not None:
                diagnosis_codes = json.dumps(parsed_claim_type.get("diagnosis_codes"))
            if policy_info is None and parsed_claim_type.get("policy_info") is not None:
                policy_info = json.dumps(parsed_claim_type.get("policy_info"))

        if isinstance(claim_type, str):
            claim_type = claim_type.strip().strip('"\'').lower()

        logger.info(f"Tool called: estimate_repair_cost with claim_type={claim_type}")
        
        input_data: Dict[str, Any] = {"claim_type": claim_type}

        if policy_info:
            try:
                input_data["policy_info"] = json.loads(policy_info)
            except Exception:
                input_data["policy_info"] = {}
        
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
        image_paths = _parse_and_resolve_image_paths(image_path)
        if not image_paths:
            return json.dumps({
                "error": "No image paths provided",
                "is_ai_generated": False,
                "confidence": 0.0,
                "artificial_score": 0.0,
                "human_score": 0.0,
                "prediction": "unknown"
            }, indent=2)

        if len(image_paths) == 1:
            result = ai_image_detector.detect_ai_image(image_paths[0])
            return json.dumps(result, indent=2)

        per_image_results = []
        confidences = []
        artificial_scores = []
        human_scores = []
        any_ai_generated = False

        for path in image_paths:
            item = ai_image_detector.detect_ai_image(path)
            per_image_results.append({"image_path": path, "result": item})

            confidence = float(item.get("confidence", 0.0) or 0.0)
            artificial_score = float(item.get("artificial_score", 0.0) or 0.0)
            human_score = float(item.get("human_score", 0.0) or 0.0)

            confidences.append(confidence)
            artificial_scores.append(artificial_score)
            human_scores.append(human_score)

            if bool(item.get("is_ai_generated", False)):
                any_ai_generated = True

        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
        avg_artificial = sum(artificial_scores) / len(artificial_scores) if artificial_scores else 0.0
        avg_human = sum(human_scores) / len(human_scores) if human_scores else 0.0

        result = {
            "is_ai_generated": any_ai_generated,
            "confidence": round(avg_confidence, 3),
            "artificial_score": round(avg_artificial, 3),
            "human_score": round(avg_human, 3),
            "prediction": "artificial" if any_ai_generated else "human",
            "images_analyzed": len(image_paths),
            "per_image_results": per_image_results,
        }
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
        detect_ai_generated_image,
        get_policy_information,
        estimate_repair_cost,
        check_fraud_indicators
    ]

