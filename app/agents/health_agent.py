"""Health insurance agent using ReAct pattern."""
import logging
from typing import Dict, Any
from app.graph.state_schemas import ClaimState
from app.tools import medical_code_extractor, policy_lookup, estimate

logger = logging.getLogger(__name__)


def run_health_agent(state: ClaimState) -> Dict[str, Any]:
    """
    Run health insurance agent to assess medical claim.
    
    Steps:
    1. Extract medical codes from claim
    2. Validate codes and procedures
    3. Check policy coverage
    4. Estimate approved amount
    5. Provide reasoning and recommendation
    """
    logger.info(f"Running health agent for claim {state['claim_id']}")
    
    claim_data = state.get("claim_data", {})
    
    # Gather information
    medical_codes = {}
    policy_info = {}
    estimated_cost = 0.0
    
    # Step 1: Extract and validate medical codes
    try:
        medical_codes = medical_code_extractor.extract_codes(claim_data)
        logger.info(f"Extracted codes: {medical_codes.get('diagnosis_codes', [])}")
    except Exception as e:
        logger.error(f"Error extracting medical codes: {e}")
        medical_codes = {"error": str(e)}
    
    # Step 2: Get policy information
    try:
        policy_info = policy_lookup.get_policy_info(state.get("policy_number", ""))
    except Exception as e:
        logger.error(f"Error getting policy info: {e}")
        policy_info = {"error": str(e)}
    
    # Step 3: Estimate approved amount
    try:
        estimate_input = {
            "claim_type": "health",
            "claim_amount": claim_data.get("claim_amount", 0.0),
            "diagnosis_codes": medical_codes.get("diagnosis_codes", []),
            "procedure_codes": medical_codes.get("procedure_codes", []),
            "policy_info": policy_info
        }
        estimated_cost = estimate.estimate_cost(estimate_input)
        logger.info(f"Estimated approved amount: ${estimated_cost:,.2f}")
    except Exception as e:
        logger.error(f"Error estimating cost: {e}")
        estimated_cost = claim_data.get("claim_amount", 0.0) * 0.8  # Default to 80% of claimed
    
    # Step 4: Generate reasoning
    reasoning_parts = []
    
    if claim_data.get("diagnosis"):
        reasoning_parts.append(f"Diagnosis: {claim_data['diagnosis']}")
    
    if claim_data.get("treatment_description"):
        reasoning_parts.append(f"Treatment: {claim_data['treatment_description']}")
    
    if medical_codes.get("diagnosis_codes"):
        reasoning_parts.append(f"ICD codes: {', '.join(medical_codes['diagnosis_codes'])}")
    
    if estimated_cost > 0:
        claimed = claim_data.get("claim_amount", 0.0)
        reasoning_parts.append(f"Claimed: ${claimed:,.2f}, Approved: ${estimated_cost:,.2f}")
    
    if policy_info.get("copay"):
        reasoning_parts.append(f"Patient copay: ${policy_info['copay']}")
    
    reasoning = ". ".join(reasoning_parts) + "."
    
    return {
        "reasoning": reasoning,
        "estimated_amount": estimated_cost,
        "medical_codes": medical_codes,
        "policy_info": policy_info
    }
