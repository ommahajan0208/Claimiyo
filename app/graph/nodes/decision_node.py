"""Decision node: makes final approve/reject decision."""
import logging
from datetime import datetime
from app.graph.state_schemas import ClaimState

logger = logging.getLogger(__name__)


def decide(state: ClaimState) -> ClaimState:
    """
    Make final decision on claim.
    
    Decision logic:
    - Reject if fraud indicators present
    - Reject if coverage invalid
    - Needs review if estimated amount very high
    - Otherwise approve
    """
    logger.info(f"Making decision for claim {state['claim_id']}")
    
    fraud_indicators = state.get("fraud_indicators", [])
    coverage_valid = state.get("coverage_valid", False)
    estimated_amount = state.get("estimated_amount", 0.0)
    agent_reasoning = state.get("agent_reasoning", "")
    
    # Decision logic
    if len(fraud_indicators) > 0:
        decision = "rejected"
        approved_amount = 0.0
        reasoning = f"Claim rejected due to fraud indicators: {', '.join(fraud_indicators)}"
    
    elif not coverage_valid:
        decision = "rejected"
        approved_amount = 0.0
        reasoning = "Claim rejected: coverage validation failed"
    
    elif estimated_amount > 50000:  # High value threshold
        decision = "needs_review"
        approved_amount = 0.0
        reasoning = f"Claim requires manual review: high estimated amount (${estimated_amount:,.2f})"
    
    elif estimated_amount == 0.0:
        decision = "rejected"
        approved_amount = 0.0
        reasoning = "Claim rejected: unable to estimate valid claim amount"
    
    else:
        decision = "approved"
        approved_amount = estimated_amount
        reasoning = f"Claim approved. {agent_reasoning}"
    
    state["final_decision"] = decision
    state["approved_amount"] = approved_amount
    state["reasoning"] = reasoning
    state["status"] = "completed"
    
    # Add trace
    state["traces"].append({
        "node": "decision_node",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "action": "Decision made",
        "final_decision": decision,
        "approved_amount": approved_amount
    })
    
    logger.info(f"Decision for claim {state['claim_id']}: {decision} - ${approved_amount:,.2f}")
    
    return state
