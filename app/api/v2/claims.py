"""Claims API v2 endpoints with multi-file support."""
import logging
import json
import uuid
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, BackgroundTasks
from pydantic import BaseModel, Field
from datetime import datetime

from app.core.runner import run_claim_workflow_background_v2
from app.storage.json_store import get_claim, get_trace, save_claim
from app.storage.file_store import save_uploaded_file, convert_pdf_to_jpegs

logger = logging.getLogger(__name__)

router = APIRouter()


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
    damage_images: List[UploadFile] = File(None),  # Car damage photos (car claims only)
    pdfs: List[UploadFile] = File(None)  # Insurance/medical documents (both claim types)
):
    """
    Submit a new insurance claim with support for multiple files (v2 API).
    
    Returns immediately with status "processing". The claim will be processed
    in the background. Use GET /claims/{claim_id} to check the status.
    
    For car claims:
    - damage_images: Optional list of damage photos (max 5 files, max 20MB total)
    - pdfs: Optional list of insurance documents, receipts, etc.
    
    For health claims:
    - pdfs: Optional list of medical records, prescriptions, etc. (max 5 files, max 20MB total)
    - damage_images: Not applicable (will be rejected)
    
    Args:
        claim_type: "car" or "health"
        policy_number: Insurance policy number
        description: Description of the incident
        claim_data: JSON string with additional claim data
        damage_images: List of damage photos (car claims only)
        pdfs: List of PDF documents
        
    Returns:
        ClaimResponse with claim_id and processing status
    """
    try:
        # Validate claim type
        if claim_type not in ["car", "health"]:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid claim_type '{claim_type}'. Must be 'car' or 'health'."
            )
        
        # Validate damage_images for health claims
        if claim_type == "health" and damage_images:
            raise HTTPException(
                status_code=400,
                detail="damage_images field is not applicable for health claims. Use pdfs field only."
            )
        
        # Parse additional data
        additional_data = json.loads(claim_data) if claim_data else {}
        
        # Generate claim ID and run ID upfront
        claim_id = f"CLM-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
        run_id = f"run_{uuid.uuid4().hex}"
        submitted_at = datetime.utcnow().isoformat() + "Z"
        
        # Validate total file count and size
        total_files = 0
        total_size = 0
        
        if damage_images:
            total_files += len(damage_images)
        if pdfs:
            total_files += len(pdfs)
        
        if total_files > 5:
            raise HTTPException(
                status_code=400,
                detail=f"Too many files. Maximum 5 files allowed, got {total_files}."
            )
        
        # Calculate total size
        max_total_size = 20 * 1024 * 1024  # 20 MB
        
        if damage_images:
            for file in damage_images:
                # Read to check size
                content = await file.read()
                total_size += len(content)
                await file.seek(0)  # Reset for actual saving
        
        if pdfs:
            for file in pdfs:
                content = await file.read()
                total_size += len(content)
                await file.seek(0)  # Reset for actual saving
        
        if total_size > max_total_size:
            size_mb = total_size / (1024 * 1024)
            raise HTTPException(
                status_code=400,
                detail=f"Total file size exceeds limit. Max 20 MB, got {size_mb:.2f} MB."
            )
        
        # Save damage images
        damage_image_paths = []
        if damage_images:
            logger.info(f"Saving {len(damage_images)} damage images for claim {claim_id}")
            for image_file in damage_images:
                try:
                    image_path = await save_uploaded_file(claim_id, image_file)
                    damage_image_paths.append(image_path)
                    logger.info(f"Saved damage image: {image_path}")
                except Exception as e:
                    logger.error(f"Error saving damage image: {e}")
                    raise HTTPException(
                        status_code=500,
                        detail=f"Failed to save damage image: {str(e)}"
                    )
        
        # Save PDFs
        pdf_paths = []
        if pdfs:
            logger.info(f"Saving {len(pdfs)} PDF files for claim {claim_id}")
            for pdf_file in pdfs:
                try:
                    pdf_path = await save_uploaded_file(claim_id, pdf_file)
                    pdf_paths.append(pdf_path)
                    logger.info(f"Saved PDF file: {pdf_path}")
                except Exception as e:
                    logger.error(f"Error saving PDF: {e}")
                    raise HTTPException(
                        status_code=500,
                        detail=f"Failed to save PDF: {str(e)}"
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
            "damage_image_paths": damage_image_paths,
            "pdf_paths": pdf_paths
        })
        
        # Add background task to process the workflow
        background_tasks.add_task(
            run_claim_workflow_background_v2,
            claim_id=claim_id,
            run_id=run_id,
            claim_data=claim_payload,
            claim_type=claim_type,
            damage_image_paths=damage_image_paths,
            pdf_paths=pdf_paths,
            submitted_at=submitted_at
        )
        
        logger.info(f"Claim {claim_id} submitted and queued for processing (v2 API)")
        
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
