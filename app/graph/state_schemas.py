"""State schemas for LangGraph workflow."""
from typing import Dict, Any, List, Optional
from typing_extensions import TypedDict


class ClaimState(TypedDict, total=False):
    """State that flows through the claim processing workflow."""
    
    # Claim identification
    claim_id: str
    run_id: str
    
    # Claim data
    claim_type: str  # 'car' or 'health'
    policy_number: str
    description: str
    claim_data: Dict[str, Any]
    
    # File uploads
    image_path: Optional[str]  # Legacy: single image path (for backwards compatibility)
    damage_images: List[str]   # Car damage photos (v2 API)
    document_images: List[str] # PDF-derived JPEGs for both claim types (v2 API)
    
    # Workflow control
    status: str  # 'processing', 'completed', 'failed'
    submitted_at: str
    
    # Agent selection
    selected_agent: Optional[str]
    
    # Agent outputs
    agent_output: Optional[Dict[str, Any]]
    agent_reasoning: Optional[str]
    estimated_amount: Optional[float]
    intermediate_steps: Optional[List[Dict[str, Any]]]  # ReAct agent execution steps
    
    # Verification
    verification_result: Optional[Dict[str, Any]]
    fraud_indicators: Optional[List[str]]
    coverage_valid: Optional[bool]
    
    # Output validation layer
    reviewer_1_output: Optional[Dict[str, Any]]
    reviewer_2_output: Optional[Dict[str, Any]]
    reviewer_3_output: Optional[Dict[str, Any]]
    verifier_output: Optional[Dict[str, Any]]
    final_judgment: Optional[str]  # 'agree' or 'disagree'
    
    # Final decision
    final_decision: Optional[str]  # 'approved', 'rejected', 'needs_review'
    approved_amount: Optional[float]
    reasoning: Optional[str]
    
    # Tracing
    traces: List[Dict[str, Any]]

