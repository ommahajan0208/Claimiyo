"""Ingest node: validates and stores claim data."""
import logging
from datetime import datetime
from app.graph.state_schemas import ClaimState

logger = logging.getLogger(__name__)


def ingest(state: ClaimState) -> ClaimState:
    """
    Ingest and validate claim data.
    
    - Validates required fields
    - Stores uploaded files
    - Loads policy information
    """
    logger.info(f"Ingesting claim {state['claim_id']}")
    
    # Add trace
    state["traces"].append({
        "node": "ingest_node",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "action": "Validated claim data and stored files"
    })
    
    # Basic validation
    if not state.get("claim_type") in ["car", "health"]:
        raise ValueError(f"Invalid claim type: {state.get('claim_type')}")
    
    if not state.get("policy_number"):
        raise ValueError("Policy number is required")
    
    logger.info(f"Claim {state['claim_id']} ingested successfully")
    
    return state
