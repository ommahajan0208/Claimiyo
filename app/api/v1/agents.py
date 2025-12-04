"""Agents API endpoints (optional management endpoints)."""
from fastapi import APIRouter

router = APIRouter()


@router.get("/agents")
async def list_agents():
    """
    List available agents.
    """
    return {
        "agents": [
            {
                "name": "car_agent",
                "description": "Specialized agent for car insurance claims",
                "tools": ["damage_classifier", "ocr", "policy_lookup", "estimate", "fraud_detector"]
            },
            {
                "name": "health_agent",
                "description": "Specialized agent for health insurance claims",
                "tools": ["medical_code_extractor", "ocr", "policy_lookup", "estimate", "fraud_detector"]
            }
        ]
    }


@router.get("/agents/{agent_name}")
async def get_agent_info(agent_name: str):
    """
    Get detailed information about a specific agent.
    """
    agents = {
        "car_agent": {
            "name": "car_agent",
            "description": "Specialized agent for car insurance claims",
            "capabilities": [
                "Damage assessment from images",
                "OCR for document extraction",
                "Policy coverage validation",
                "Repair cost estimation",
                "Fraud detection"
            ],
            "tools": ["damage_classifier", "ocr", "policy_lookup", "estimate", "fraud_detector"]
        },
        "health_agent": {
            "name": "health_agent",
            "description": "Specialized agent for health insurance claims",
            "capabilities": [
                "Medical code extraction",
                "Document text extraction",
                "Policy coverage validation",
                "Medical cost estimation",
                "Fraud detection"
            ],
            "tools": ["medical_code_extractor", "ocr", "policy_lookup", "estimate", "fraud_detector"]
        }
    }
    
    if agent_name not in agents:
        return {"error": "Agent not found"}
    
    return agents[agent_name]
