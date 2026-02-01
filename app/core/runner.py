"""LangGraph workflow execution runner."""
import logging
import uuid
from datetime import datetime
from typing import Dict, Any, Optional, List
from fastapi import UploadFile

from app.graph.graph_def import create_workflow
from app.storage.json_store import save_claim, save_trace, save_run, get_claim
from app.storage.file_store import save_uploaded_file, convert_pdf_to_jpegs
from app.config import UPLOAD_DIR

logger = logging.getLogger(__name__)


async def run_claim_workflow(
    claim_data: Dict[str, Any],
    image: Optional[UploadFile] = None,
    claim_id: Optional[str] = None,
    run_id: Optional[str] = None,
    image_path: Optional[str] = None,
    submitted_at: Optional[str] = None,
    is_background: bool = False
) -> Optional[Dict[str, Any]]:
    """
    Execute the claim processing workflow.
    
    Can be used both synchronously (awaited) and as a background task.
    
    Args:
        claim_data: Claim information
        image: Optional uploaded image file (ignored if image_path is provided)
        claim_id: Optional pre-generated claim ID (auto-generated if not provided)
        run_id: Optional pre-generated run ID (auto-generated if not provided)
        image_path: Optional path to already-saved image file
        submitted_at: Optional ISO timestamp (auto-generated if not provided)
        is_background: If True, doesn't return result (for background tasks)
        
    Returns:
        Result dictionary with claim_id and status (None if is_background=True)
    """
    # Generate IDs if not provided
    if claim_id is None:
        claim_id = f"CLM-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
    if run_id is None:
        run_id = f"run_{uuid.uuid4().hex}"
    if submitted_at is None:
        submitted_at = datetime.utcnow().isoformat() + "Z"
    
    logger.info(f"Starting workflow for claim {claim_id}")
    
    # Save uploaded file if present and image_path not provided
    if image_path is None and image:
        image_path = await save_uploaded_file(claim_id, image)
        logger.info(f"Saved image: {image_path}")
    
    # Save initial run metadata
    save_run(run_id, {
        "run_id": run_id,
        "claim_id": claim_id,
        "status": "running",
        "started_at": submitted_at
    })
    
    try:
        # Initialize claim state
        initial_state = {
            "claim_id": claim_id,
            "run_id": run_id,
            "claim_type": claim_data.get("claim_type"),
            "policy_number": claim_data.get("policy_number"),
            "description": claim_data.get("description"),
            "claim_data": claim_data,
            "image_path": image_path,
            "submitted_at": submitted_at,
            "status": "processing",
            "traces": [],
            "intermediate_steps": []  # Initialize for storing agent execution steps
        }
        
        # Create and compile workflow
        workflow = create_workflow()
        
        # Execute workflow
        final_state = workflow.invoke(initial_state)
        
        # Save results
        # final_decision is set as lowercase ("approved"/"rejected") by output_validation_node
        decision = final_state.get("final_decision", "rejected")
        # Normalize to capitalized for consistency
        if decision:
            decision = decision.capitalize()
        if decision not in ["Approved", "Rejected"]:
            decision = "Rejected"
        
        # Prepare claim data with all fields
        claim_update = {
            "claim_id": claim_id,
            "claim_type": final_state.get("claim_type"),
            "status": "completed",
            "decision": decision,
            "approved_amount": final_state.get("approved_amount", 0.0),
            "reasoning": final_state.get("reasoning", "No reasoning provided"),
            "policy_number": claim_data.get("policy_number"),
            "description": claim_data.get("description"),
            "submitted_at": submitted_at,
            "processed_at": datetime.utcnow().isoformat() + "Z",
            "claim_data": claim_data,
            "image_path": image_path
        }
        
        # If not background, preserve original status field behavior
        if not is_background:
            claim_update["status"] = final_state.get("status", "completed")
        
        save_claim(claim_id, claim_update)
        
        save_trace(claim_id, {
            "claim_id": claim_id,
            "run_id": run_id,
            "traces": final_state.get("traces", [])
        })
        
        save_run(run_id, {
            "run_id": run_id,
            "claim_id": claim_id,
            "status": "completed",
            "started_at": submitted_at,
            "completed_at": datetime.utcnow().isoformat() + "Z"
        })
        
        logger.info(f"Completed workflow for claim {claim_id}: {decision}")
        
        if is_background:
            return None
        
        return {
            "claim_id": claim_id,
            "run_id": run_id,
            "status": final_state.get("status", "completed")
        }
        
    except Exception as e:
        logger.error(f"Error in workflow execution for {claim_id}: {e}", exc_info=True)
        
        # Update claim status to "failed" if it exists
        try:
            claim = get_claim(claim_id) or {}
            save_claim(claim_id, {
                **claim,
                "status": "failed",
                "error": str(e),
                "failed_at": datetime.utcnow().isoformat() + "Z"
            })
        except Exception as save_error:
            logger.error(f"Failed to save error state for claim {claim_id}: {save_error}", exc_info=True)
        
        # Save error state in run
        save_run(run_id, {
            "run_id": run_id,
            "claim_id": claim_id,
            "status": "failed",
            "error": str(e),
            "started_at": submitted_at,
            "failed_at": datetime.utcnow().isoformat() + "Z"
        })
        
        if not is_background:
            raise


def run_claim_workflow_background(
    claim_id: str,
    run_id: str,
    claim_data: Dict[str, Any],
    image_path: Optional[str] = None,
    submitted_at: Optional[str] = None
) -> None:
    """
    Synchronous wrapper for running workflow in background tasks.
    
    This is a convenience function for FastAPI BackgroundTasks which require
    non-async functions. It calls run_claim_workflow with is_background=True.
    """
    import asyncio
    
    # Run the async function
    asyncio.run(run_claim_workflow(
        claim_data=claim_data,
        claim_id=claim_id,
        run_id=run_id,
        image_path=image_path,
        submitted_at=submitted_at,
        is_background=True
    ))


def run_claim_workflow_background_v2(
    claim_id: str,
    run_id: str,
    claim_data: Dict[str, Any],
    claim_type: str,
    damage_image_paths: Optional[List[str]] = None,
    pdf_paths: Optional[List[str]] = None,
    submitted_at: Optional[str] = None
) -> None:
    """
    Synchronous wrapper for running v2 workflow with multi-file support in background tasks.
    
    This function handles PDF-to-JPEG conversion and passes image paths to the workflow.
    
    Args:
        claim_id: Claim identifier
        run_id: Workflow run identifier
        claim_data: Claim information dictionary
        claim_type: Type of claim ('car' or 'health')
        damage_image_paths: List of paths to saved damage images (car claims only)
        pdf_paths: List of paths to saved PDF files
        submitted_at: ISO timestamp of claim submission
    """
    import asyncio
    
    try:
        # Convert PDFs to JPEGs
        document_image_paths = []
        if pdf_paths:
            logger.info(f"Converting {len(pdf_paths)} PDFs to JPEGs for claim {claim_id}")
            for pdf_path in pdf_paths:
                try:
                    # Convert relative path to absolute
                    abs_pdf_path = str(UPLOAD_DIR.parent / pdf_path)
                    converted_paths = convert_pdf_to_jpegs(abs_pdf_path, claim_id)
                    document_image_paths.extend(converted_paths)
                    logger.info(f"Converted PDF to {len(converted_paths)} JPEGs")
                except Exception as e:
                    logger.error(f"Error converting PDF {pdf_path}: {e}")
                    # Continue with other PDFs, don't fail the entire claim
        
        # Prepare initial state with proper image paths
        initial_state = {
            "claim_id": claim_id,
            "run_id": run_id,
            "claim_type": claim_type,
            "policy_number": claim_data.get("policy_number"),
            "description": claim_data.get("description"),
            "claim_data": claim_data,
            "damage_images": damage_image_paths or [],
            "document_images": document_image_paths or [],
            "submitted_at": submitted_at or datetime.utcnow().isoformat() + "Z",
            "status": "processing",
            "traces": [],
            "intermediate_steps": []
        }
        
        # Create and compile workflow
        workflow = create_workflow()
        
        # Execute workflow
        final_state = workflow.invoke(initial_state)
        
        # Save results
        # final_decision is set as lowercase ("approved"/"rejected") by output_validation_node
        decision = final_state.get("final_decision", "rejected")
        # Normalize to capitalized for consistency
        if decision:
            decision = decision.capitalize()
        if decision not in ["Approved", "Rejected"]:
            decision = "Rejected"
        
        # Prepare claim data with all fields
        claim_update = {
            "claim_id": claim_id,
            "claim_type": claim_type,
            "status": "completed",
            "decision": decision,
            "approved_amount": final_state.get("approved_amount", 0.0),
            "reasoning": final_state.get("reasoning", "No reasoning provided"),
            "policy_number": claim_data.get("policy_number"),
            "description": claim_data.get("description"),
            "submitted_at": initial_state["submitted_at"],
            "processed_at": datetime.utcnow().isoformat() + "Z",
            "claim_data": claim_data,
            "damage_image_paths": damage_image_paths or [],
            "pdf_paths": pdf_paths or [],
            "document_image_paths": document_image_paths or []
        }
        
        save_claim(claim_id, claim_update)
        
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
        
        logger.info(f"Completed v2 workflow for claim {claim_id}: {decision}")
        
    except Exception as e:
        logger.error(f"Error in v2 workflow execution for {claim_id}: {e}", exc_info=True)
        
        # Update claim status to "failed"
        try:
            claim = get_claim(claim_id) or {}
            save_claim(claim_id, {
                **claim,
                "status": "failed",
                "error": str(e),
                "failed_at": datetime.utcnow().isoformat() + "Z"
            })
        except Exception as save_error:
            logger.error(f"Failed to save error state for claim {claim_id}: {save_error}", exc_info=True)
        
        # Save error state in run
        save_run(run_id, {
            "run_id": run_id,
            "claim_id": claim_id,
            "status": "failed",
            "error": str(e),
            "started_at": submitted_at or datetime.utcnow().isoformat() + "Z",
            "failed_at": datetime.utcnow().isoformat() + "Z"
        })
