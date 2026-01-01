"""LangGraph workflow execution runner."""
import logging
import uuid
from datetime import datetime
from typing import Dict, Any, Optional
from fastapi import UploadFile

from app.graph.graph_def import create_workflow
from app.storage.json_store import save_claim, save_trace, save_run
from app.storage.file_store import save_uploaded_file

logger = logging.getLogger(__name__)


async def run_claim_workflow(claim_data: Dict[str, Any], image: Optional[UploadFile] = None) -> Dict[str, Any]:
    """
    Execute the claim processing workflow.
    
    Args:
        claim_data: Claim information
        image: Optional uploaded image file
        
    Returns:
        Result dictionary with claim_id and initial status
    """
    # Generate IDs
    claim_id = f"CLM-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
    run_id = f"run_{uuid.uuid4().hex}"
    
    logger.info(f"Starting workflow for claim {claim_id}")
    
    # Save uploaded file if present
    image_path = None
    if image:
        image_path = await save_uploaded_file(claim_id, image)
        logger.info(f"Saved image: {image_path}")
    
    # Initialize claim state
    initial_state = {
        "claim_id": claim_id,
        "run_id": run_id,
        "claim_type": claim_data.get("claim_type"),
        "policy_number": claim_data.get("policy_number"),
        "description": claim_data.get("description"),
        "claim_data": claim_data,
        "image_path": image_path,
        "submitted_at": datetime.utcnow().isoformat() + "Z",
        "status": "processing",
        "traces": [],
        "intermediate_steps": []  # Initialize for storing agent execution steps
    }
    
    # Save initial run metadata
    save_run(run_id, {
        "run_id": run_id,
        "claim_id": claim_id,
        "status": "running",
        "started_at": initial_state["submitted_at"]
    })
    
    try:
        # Create and compile workflow
        workflow = create_workflow()
        
        # Execute workflow
        final_state = workflow.invoke(initial_state)
        
        # Save results
        # Ensure decision is always "Approved" or "Rejected" (never null)
        decision = final_state.get("decision", "Rejected")
        if decision not in ["Approved", "Rejected"]:
            # Fallback: convert any other value to Rejected
            decision = "Rejected"
        
        save_claim(claim_id, {
            "claim_id": claim_id,
            "claim_type": final_state.get("claim_type"),
            "status": final_state.get("status", "completed"),
            "decision": decision,
            "approved_amount": final_state.get("approved_amount", 0.0),
            "reasoning": final_state.get("reasoning", "No reasoning provided"),
            "submitted_at": initial_state["submitted_at"],
            "processed_at": datetime.utcnow().isoformat() + "Z"
        })
        
        save_trace(claim_id, {
            "claim_id": claim_id,
            "run_id": run_id,
            "traces": final_state.get("traces", [])
        })
        
        save_run(run_id, {
            "run_id": run_id,
            "claim_id": claim_id,
            "status": "completed",
            "started_at": initial_state["submitted_at"],
            "completed_at": datetime.utcnow().isoformat() + "Z"
        })
        
        logger.info(f"Completed workflow for claim {claim_id}: {final_state.get('decision')}")
        
        return {
            "claim_id": claim_id,
            "run_id": run_id,
            "status": final_state.get("status", "completed")
        }
        
    except Exception as e:
        logger.error(f"Error in workflow execution for {claim_id}: {e}", exc_info=True)
        
        # Save error state
        save_run(run_id, {
            "run_id": run_id,
            "claim_id": claim_id,
            "status": "failed",
            "error": str(e),
            "started_at": initial_state["submitted_at"],
            "failed_at": datetime.utcnow().isoformat() + "Z"
        })
        
        raise
