"""Task manager for managing claims lifecycle and persistence."""
import logging
from typing import Dict, Any, List
from app.storage.json_store import get_all_claims, get_claim, save_claim

logger = logging.getLogger(__name__)


class TaskManager:
    """Manages claims and their lifecycle."""
    
    @staticmethod
    def get_pending_claims() -> List[Dict[str, Any]]:
        """Get all claims that are still processing."""
        all_claims = get_all_claims()
        return [
            claim for claim in all_claims.values()
            if claim.get("status") == "processing"
        ]
    
    @staticmethod
    def get_completed_claims() -> List[Dict[str, Any]]:
        """Get all completed claims."""
        all_claims = get_all_claims()
        return [
            claim for claim in all_claims.values()
            if claim.get("status") == "completed"
        ]
    
    @staticmethod
    def update_claim_status(claim_id: str, status: str, **kwargs):
        """Update claim status and additional fields."""
        claim = get_claim(claim_id)
        if claim:
            claim["status"] = status
            claim.update(kwargs)
            save_claim(claim_id, claim)
            logger.info(f"Updated claim {claim_id} status to {status}")
        else:
            logger.warning(f"Claim {claim_id} not found")
    
    @staticmethod
    def get_claim_summary(claim_id: str) -> Dict[str, Any]:
        """Get a summary of claim information."""
        claim = get_claim(claim_id)
        if not claim:
            return {}
        
        return {
            "claim_id": claim.get("claim_id"),
            "claim_type": claim.get("claim_type"),
            "status": claim.get("status"),
            "decision": claim.get("decision"),
            "submitted_at": claim.get("submitted_at"),
            "processed_at": claim.get("processed_at")
        }
