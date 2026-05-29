"""Claims API v2 endpoints with multi-file support."""
import logging
import json
import uuid
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, BackgroundTasks, Query
from pydantic import BaseModel, Field
from datetime import datetime, timezone

from app.core.runner import run_claim_workflow_background_v2
from app.storage.json_store import get_claim, get_trace, save_claim, get_all_claims, get_all_traces
from app.storage.file_store import save_uploaded_file

logger = logging.getLogger(__name__)

router = APIRouter()


class ClaimResponse(BaseModel):
    """Claim submission response."""
    claim_id: str
    status: str
    submitted_at: str
    message: str


def _parse_iso_datetime(value: Optional[str]) -> Optional[datetime]:
    """Parse an ISO datetime string with optional Z suffix."""
    if not value:
        return None

    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except Exception:
        return None


def _normalize_status(claim: Dict[str, Any]) -> str:
    """Normalize claim status for filtering and display."""
    status = str(claim.get("status", "")).lower()
    decision = str(claim.get("decision", claim.get("final_decision", ""))).lower()

    if status in ["processing", "failed"]:
        return status

    if decision == "approved":
        return "approved"
    if decision == "rejected":
        return "rejected"
    if decision == "needs_review":
        return "needs_review"

    return status or "unknown"


def _extract_trace_summary(trace_record: Dict[str, Any]) -> Dict[str, Any]:
    """Extract fraud and consensus summary from trace nodes."""
    traces = trace_record.get("traces", [])
    fraud_indicators_count = 0
    reviewer_judgments: List[str] = []

    for node in traces:
        if node.get("node") == "verifier_node":
            fraud_indicators_count = int(node.get("fraud_indicators_count", 0) or 0)
        if node.get("node") == "output_validation_node":
            for key in ["reviewer_1_judgment", "reviewer_2_judgment", "reviewer_3_judgment"]:
                reviewer_judgment = str(node.get(key, "")).strip().lower()
                if reviewer_judgment:
                    reviewer_judgments.append(reviewer_judgment)

    distinct_judgments = {j for j in reviewer_judgments if j in ["agree", "disagree"]}
    reviewer_disagreement = len(distinct_judgments) > 1

    return {
        "fraud_indicators_count": fraud_indicators_count,
        "reviewer_disagreement": reviewer_disagreement,
    }


@router.get("/claims")
async def list_claims(
    status: Optional[str] = Query(None, description="Filter by status"),
    claim_type: Optional[str] = Query(None, description="Filter by claim type: car|health"),
    q: Optional[str] = Query(None, description="Search query by claim_id, policy_number, description"),
    has_fraud: Optional[bool] = Query(None, description="Filter by fraud indicators"),
    sort_by: str = Query("submitted_at", description="Sort field"),
    sort_order: str = Query("desc", description="Sort order: asc|desc"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(10, ge=1, le=100, description="Items per page"),
):
    """List claims with filtering, sorting, and pagination."""
    try:
        claims_map = get_all_claims()
        traces_map = get_all_traces()

        items: List[Dict[str, Any]] = []
        for claim_id, claim in claims_map.items():
            trace_summary = _extract_trace_summary(traces_map.get(claim_id, {}))
            normalized_status = _normalize_status(claim)

            item = {
                **claim,
                "claim_id": claim_id,
                "normalized_status": normalized_status,
                "fraud_indicators_count": trace_summary["fraud_indicators_count"],
                "reviewer_disagreement": trace_summary["reviewer_disagreement"],
                "claim_amount": float(claim.get("claim_data", {}).get("claim_amount", 0) or 0),
            }
            items.append(item)

        if status:
            status_lower = status.lower()
            items = [item for item in items if str(item.get("normalized_status", "")).lower() == status_lower]

        if claim_type:
            claim_type_lower = claim_type.lower()
            items = [item for item in items if str(item.get("claim_type", "")).lower() == claim_type_lower]

        if has_fraud is not None:
            if has_fraud:
                items = [item for item in items if int(item.get("fraud_indicators_count", 0)) > 0]
            else:
                items = [item for item in items if int(item.get("fraud_indicators_count", 0)) == 0]

        if q:
            query = q.lower().strip()
            items = [
                item for item in items
                if query in str(item.get("claim_id", "")).lower()
                or query in str(item.get("policy_number", "")).lower()
                or query in str(item.get("description", "")).lower()
            ]

        sort_key = sort_by.lower()
        reverse = sort_order.lower() != "asc"

        if sort_key == "approved_amount":
            items.sort(key=lambda x: float(x.get("approved_amount", 0) or 0), reverse=reverse)
        elif sort_key == "claim_amount":
            items.sort(key=lambda x: float(x.get("claim_amount", 0) or 0), reverse=reverse)
        elif sort_key == "status":
            items.sort(key=lambda x: str(x.get("normalized_status", "")), reverse=reverse)
        elif sort_key == "fraud_indicators_count":
            items.sort(key=lambda x: int(x.get("fraud_indicators_count", 0) or 0), reverse=reverse)
        else:
            items.sort(
                key=lambda x: _parse_iso_datetime(x.get("submitted_at")) or datetime.min.replace(tzinfo=timezone.utc),
                reverse=reverse,
            )

        total = len(items)
        start = (page - 1) * page_size
        end = start + page_size
        paginated_items = items[start:end]

        return {
            "items": paginated_items,
            "meta": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "total_pages": (total + page_size - 1) // page_size,
            },
        }
    except Exception as e:
        logger.error(f"Error listing claims: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/claims/stats")
async def get_claim_stats(period: str = Query("today", description="today|all")):
    """Return aggregate claim statistics for dashboard cards."""
    try:
        claims_map = get_all_claims()
        traces_map = get_all_traces()

        now = datetime.utcnow()

        def in_period(claim: Dict[str, Any]) -> bool:
            if period == "all":
                return True
            submitted_at = _parse_iso_datetime(claim.get("submitted_at"))
            if not submitted_at:
                return False
            return submitted_at.date() == now.date()

        claims = [claim for claim in claims_map.values() if in_period(claim)]

        enriched_claims: List[Dict[str, Any]] = []
        for claim in claims:
            claim_id = claim.get("claim_id")
            trace_summary = _extract_trace_summary(traces_map.get(claim_id, {}))
            enriched_claims.append({
                **claim,
                "normalized_status": _normalize_status(claim),
                "fraud_indicators_count": trace_summary["fraud_indicators_count"],
            })

        total_claims = len(enriched_claims)
        pending_review = len([
            c for c in enriched_claims
            if c.get("normalized_status") in ["processing", "needs_review"]
        ])
        fraud_alerts = len([
            c for c in enriched_claims
            if int(c.get("fraud_indicators_count", 0) or 0) > 0
        ])

        completed_claims = [
            c for c in enriched_claims
            if c.get("normalized_status") in ["approved", "rejected"]
        ]
        approved_claims = [
            c for c in completed_claims
            if c.get("normalized_status") == "approved"
        ]

        approval_rate = 0.0
        if completed_claims:
            approval_rate = (len(approved_claims) / len(completed_claims)) * 100

        total_payout = sum(float(c.get("approved_amount", 0) or 0) for c in approved_claims)

        processing_durations: List[float] = []
        for claim in completed_claims:
            submitted_at = _parse_iso_datetime(claim.get("submitted_at"))
            processed_at = _parse_iso_datetime(claim.get("processed_at"))
            if submitted_at and processed_at:
                processing_durations.append((processed_at - submitted_at).total_seconds())

        avg_processing_time_seconds = 0.0
        if processing_durations:
            avg_processing_time_seconds = sum(processing_durations) / len(processing_durations)

        return {
            "period": period,
            "total_claims": total_claims,
            "pending_review": pending_review,
            "fraud_alerts": fraud_alerts,
            "avg_processing_time_seconds": round(avg_processing_time_seconds, 2),
            "approval_rate": round(approval_rate, 2),
            "total_payout": round(total_payout, 2),
        }
    except Exception as e:
        logger.error(f"Error computing claim stats: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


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
        if trace:
            return trace

        claim = get_claim(claim_id)
        if not claim:
            raise HTTPException(status_code=404, detail=f"Claim {claim_id} not found")

        # Trace is created at the end of processing; avoid surfacing this as a hard 404.
        return {
            "claim_id": claim_id,
            "status": str(claim.get("status", "processing")),
            "trace_available": False,
            "message": "Trace is not available yet. Claim is still processing."
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving trace for {claim_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
