"""Claims API endpoints."""
import logging
from typing import Dict, Any
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel, Field
from datetime import datetime

from app.core.runner import run_claim_workflow
from app.storage.json_store import get_claim, get_trace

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
    claim_type: str = Form(...),
    policy_number: str = Form(...),
    description: str = Form(...),
    claim_data: str = Form("{}"),  # JSON string of additional data
    image: UploadFile = File(None)
):
    """
    Submit a new insurance claim.
    
    For car claims, include an image file.
    For health claims, include medical data in claim_data.
    """
    try:
        import json
        additional_data = json.loads(claim_data) if claim_data else {}
        
        # Create claim payload
        claim_payload = {
            "claim_type": claim_type,
            "policy_number": policy_number,
            "description": description,
            **additional_data
        }
        
        # Need to rewrite it as result step takes time
        # Run workflow
        result = await run_claim_workflow(claim_payload, image)
        
        return ClaimResponse(
            claim_id=result["claim_id"],
            status="processing",
            submitted_at=datetime.utcnow().isoformat() + "Z",
            message="Claim submitted successfully"
        )
        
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
