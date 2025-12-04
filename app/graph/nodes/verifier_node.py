"""Verifier node: fraud detection and coverage validation."""
import logging
from datetime import datetime
from app.graph.state_schemas import ClaimState
from app.tools import fraud_detector, policy_lookup

logger = logging.getLogger(__name__)


def verify(state: ClaimState) -> ClaimState:
    """
    Perform verification checks:
    - Fraud detection
    - Coverage validation
    - Policy limit checks
    """
    logger.info(f"Verifying claim {state['claim_id']}")
    
    fraud_indicators = []
    coverage_valid = True
    
    try:
        # Run fraud detection
        fraud_result = fraud_detector.check_fraud(state)
        fraud_indicators = fraud_result.get("indicators", [])
        
        # Check policy coverage
        policy_info = policy_lookup.get_policy_info(state.get("policy_number", ""))
        
        # Validate coverage
        estimated_amount = state.get("estimated_amount", 0.0)
        policy_limit = policy_info.get("coverage_limit", float('inf'))
        
        if estimated_amount > policy_limit:
            coverage_valid = False
            fraud_indicators.append(f"Claim amount ${estimated_amount} exceeds policy limit ${policy_limit}")
        
        state["verification_result"] = {
            "fraud_score": fraud_result.get("fraud_score", 0.0),
            "fraud_indicators": fraud_indicators,
            "coverage_valid": coverage_valid,
            "policy_limit": policy_limit
        }
        state["fraud_indicators"] = fraud_indicators
        state["coverage_valid"] = coverage_valid
        
        # Add trace
        state["traces"].append({
            "node": "verifier_node",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "action": "Verification completed",
            "fraud_indicators_count": len(fraud_indicators),
            "coverage_valid": coverage_valid
        })
        
        logger.info(f"Verification completed for claim {state['claim_id']}: {len(fraud_indicators)} indicators")
        
    except Exception as e:
        logger.error(f"Error in verification: {e}", exc_info=True)
        state["verification_result"] = {"error": str(e)}
        state["fraud_indicators"] = [f"Verification error: {str(e)}"]
        state["coverage_valid"] = False
    
    return state
