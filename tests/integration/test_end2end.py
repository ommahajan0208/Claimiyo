"""End-to-end integration tests for claim processing."""
import pytest
from fastapi.testclient import TestClient
from app.main import app
import time

client = TestClient(app)


@pytest.mark.integration
def test_submit_and_process_health_claim():
    """Test submitting and processing a complete health claim."""
    # Submit claim
    claim_data = {
        "claim_type": "health",
        "policy_number": "HEALTH-2024-567890",
        "description": "Fractured wrist treatment",
        "claim_data": '{"claim_amount": 1850.0, "diagnosis_codes": ["S52.501A"], "procedure_codes": ["73110", "29065"]}'
    }
    
    response = client.post("/api/v1/claims", data=claim_data)
    
    assert response.status_code == 201
    result = response.json()
    assert "claim_id" in result
    claim_id = result["claim_id"]
    
    # Give it a moment to process
    time.sleep(1)
    
    # Get claim status
    response = client.get(f"/api/v1/claims/{claim_id}")
    
    assert response.status_code == 200
    claim = response.json()
    assert claim["claim_id"] == claim_id
    assert claim["status"] in ["processing", "completed"]
    
    # If completed, check decision
    if claim["status"] == "completed":
        assert "decision" in claim
        assert claim["decision"] in ["approved", "rejected", "needs_review"]
    
    # Get trace
    response = client.get(f"/api/v1/claims/{claim_id}/trace")
    
    assert response.status_code == 200
    trace = response.json()
    assert "traces" in trace
    assert len(trace["traces"]) > 0


@pytest.mark.integration
def test_submit_car_claim_no_image():
    """Test submitting a car claim without an image."""
    claim_data = {
        "claim_type": "car",
        "policy_number": "CAR-2024-001234",
        "description": "Minor scratch on door",
        "claim_data": '{"incident_date": "2024-01-15", "vehicle_info": {"year": 2020}}'
    }
    
    response = client.post("/api/v1/claims", data=claim_data)
    
    assert response.status_code == 201
    result = response.json()
    assert "claim_id" in result


# Add more integration tests:
# - Test claim rejection scenarios
# - Test high-value claims requiring review
# - Test fraud detection triggers
# - Test invalid policy numbers
# - Test missing required fields
