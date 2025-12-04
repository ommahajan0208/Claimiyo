"""Planner node: selects appropriate agent based on claim type."""
import logging
from datetime import datetime
from app.graph.state_schemas import ClaimState

logger = logging.getLogger(__name__)


def plan(state: ClaimState) -> ClaimState:
    """
    Select appropriate agent based on claim type.
    
    Routes to:
    - car_agent for car claims
    - health_agent for health claims
    """
    logger.info(f"Planning for claim {state['claim_id']}")
    
    claim_type = state.get("claim_type")
    
    # Select agent based on claim type
    if claim_type == "car":
        selected_agent = "car_agent"
    elif claim_type == "health":
        selected_agent = "health_agent"
    else:
        raise ValueError(f"Unknown claim type: {claim_type}")
    
    state["selected_agent"] = selected_agent
    
    # Add trace
    state["traces"].append({
        "node": "planner_node",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "action": f"Selected agent: {selected_agent}",
        "selected_agent": selected_agent
    })
    
    logger.info(f"Selected agent {selected_agent} for claim {state['claim_id']}")
    
    return state
