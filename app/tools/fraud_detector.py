"""Fraud detection tool for identifying suspicious claims."""
import logging
from typing import Dict, Any, List, Union
from app.graph.state_schemas import ClaimState

logger = logging.getLogger(__name__)


def check_fraud(state: ClaimState) -> Dict[str, Any]:
    """
    Perform fraud detection checks on a claim.
    
    Args:
        state: Current claim state
        
    Returns:
        Dictionary with fraud score and indicators
        
    Note:
        This is a rule-based stub. In production, integrate with:
        - ML fraud detection models
        - External fraud databases
        - Pattern analysis across claims
        - Network analysis for organized fraud
    """
    logger.info(f"Checking fraud indicators for claim {state['claim_id']}")
    
    indicators = []
    fraud_score = 0.0
    
    claim_data = state.get("claim_data", {})
    estimated_amount = state.get("estimated_amount", 0.0)
    
    # Rule 1: Extremely high claim amount
    if estimated_amount > 75000:
        indicators.append("Unusually high claim amount")
        fraud_score += 0.3
    
    # Rule 2: Recent policy inception (for car claims)
    if state.get("claim_type") == "car":
        incident_date = claim_data.get("incident_date", "")
        # In production, check if policy was created shortly before incident
        # For now, just a placeholder check
        if "2024-01" in incident_date:  # Mock check
            pass  # Would add indicator if suspicious
    
    # Rule 3: Duplicate claim check (mock)
    # In production, check database for similar claims from same policy
    
    # Rule 4: Inconsistent information
    description = state.get("description", "").lower()
    if "minor" in description and estimated_amount > 10000:
        indicators.append("Description inconsistent with estimated cost")
        fraud_score += 0.2
    
    # Rule 5: Missing critical information
    if state.get("claim_type") == "car" and not state.get("image_path"):
        # Not necessarily fraud, but suspicious
        pass
    
    # Rule 6: Multiple claims in short time (would need database check)
    # Skip in stub implementation
    
    # Rule 7: Health claim - excessive charges
    if state.get("claim_type") == "health":
        claim_amount = claim_data.get("claim_amount", 0.0)
        itemized = claim_data.get("itemized_charges", [])
        
        if claim_amount > 20000:
            indicators.append("High-value medical claim requires additional review")
            fraud_score += 0.15
        
        # Check for unusual charge patterns
        if itemized:
            total_itemized = sum(item.get("amount", 0) for item in itemized)
            if abs(total_itemized - claim_amount) > 100:
                indicators.append("Itemized charges don't match total claim amount")
                fraud_score += 0.25
    
    fraud_score = min(1.0, fraud_score)  # Cap at 1.0
    
    result = {
        "fraud_score": round(fraud_score, 2),
        "indicators": indicators,
        "risk_level": _get_risk_level(fraud_score)
    }
    
    logger.info(f"Fraud check result: score={fraud_score:.2f}, indicators={len(indicators)}")
    
    return result


def _get_risk_level(score: float) -> str:
    """Determine risk level from fraud score."""
    if score >= 0.7:
        return "high"
    elif score >= 0.4:
        return "medium"
    else:
        return "low"
