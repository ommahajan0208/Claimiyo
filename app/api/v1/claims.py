"""Claims API endpoints."""
import logging
import json
import uuid
from typing import Dict, Any
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, BackgroundTasks
from pydantic import BaseModel, Field
from datetime import datetime

from app.core.runner import run_claim_workflow_background
from app.storage.json_store import get_claim, get_trace, save_claim
from app.storage.file_store import save_uploaded_file

logger = logging.getLogger(__name__)

router = APIRouter()


class ClaimSubmission(BaseModel):
    """Base claim submission model."""
    claim_type: str = Field(..., description="Type of claim: 'car' or 'health'")
    policy_number: str = Field(..., description="Insurance policy number")
    description: str = Field(..., description="Description of the incident")
    claim_data: Dict[str, Any] = Field(default_factory=dict, description="Additional claim-specific data")


class ClaimResponse(BaseModel):
    """Claim submission response."""
    claim_id: str
    status: str
    submitted_at: str
    message: str


@router.post("/claims", response_model=ClaimResponse, status_code=201)
async def submit_claim(
    background_tasks: BackgroundTasks,
    claim_type: str = Form(...),
    policy_number: str = Form(...),
    description: str = Form(...),
    claim_data: str = Form("{}"),  # JSON string of additional data
    image: UploadFile = File(None)
):
    """
    Submit a new insurance claim.
    
    Returns immediately with status "processing". The claim will be processed
    in the background. Use GET /claims/{claim_id} to check the status.
    
    For car claims, include an image file.
    For health claims, include medical data in claim_data.
    """
    try:
        # Parse additional data
        additional_data = json.loads(claim_data) if claim_data else {}
        
        # Generate claim ID and run ID upfront
        claim_id = f"CLM-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
        run_id = f"run_{uuid.uuid4().hex}"
        submitted_at = datetime.utcnow().isoformat() + "Z"
        
        # Save uploaded file if present (before background task)
        image_path = None
        if image:
            try:
                image_path = await save_uploaded_file(claim_id, image)
                logger.info(f"Saved image: {image_path}")
            except Exception as e:
                logger.error(f"Error saving image for claim {claim_id}: {e}", exc_info=True)
                raise HTTPException(
                    status_code=500, 
                    detail=f"Failed to save uploaded image: {str(e)}"
                )
        
        # Create claim payload
        claim_payload = {
            "claim_type": claim_type,
            "policy_number": policy_number,
            "description": description,
            **additional_data
        }
        
        # Save initial claim record with "processing" status
        save_claim(claim_id, {
            "claim_id": claim_id,
            "claim_type": claim_type,
            "status": "processing",
            "policy_number": policy_number,
            "description": description,
            "submitted_at": submitted_at,
            "claim_data": claim_payload,
            "image_path": image_path
        })
        
        # Add background task to process the workflow
        background_tasks.add_task(
            run_claim_workflow_background,
            claim_id=claim_id,
            run_id=run_id,
            claim_data=claim_payload,
            image_path=image_path,
            submitted_at=submitted_at
        )
        
        logger.info(f"Claim {claim_id} submitted and queued for processing")
        
        return ClaimResponse(
            claim_id=claim_id,
            status="processing",
            submitted_at=submitted_at,
            message="Claim submitted successfully and is being processed"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error submitting claim: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/claims/{claim_id}")
async def get_claim_status(claim_id: str):
    """
    Get claim status and decision.
    """
    try:
        claim = get_claim(claim_id)
        if not claim:
            raise HTTPException(status_code=404, detail=f"Claim {claim_id} not found")
        
        return claim
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving claim {claim_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/claims/{claim_id}/trace")
async def get_claim_trace(claim_id: str):
    """
    Get detailed execution trace for a claim.
    """
    try:
        trace = get_trace(claim_id)
        if not trace:
            raise HTTPException(status_code=404, detail=f"Trace for claim {claim_id} not found")
        
        return trace
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving trace for {claim_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
