"""Unit tests for tools."""
import pytest
from app.tools import policy_lookup, estimate, fraud_detector
from app.graph.state_schemas import ClaimState


def test_policy_lookup_car():
    """Test policy lookup for car insurance."""
    policy = policy_lookup.get_policy_info("CAR-2024-001234")
    
    assert policy["policy_type"] == "car"
    assert policy["coverage_limit"] == 50000.00
    assert policy["deductible"] == 500.00


def test_policy_lookup_health():
    """Test policy lookup for health insurance."""
    policy = policy_lookup.get_policy_info("HEALTH-2024-567890")
    
    assert policy["policy_type"] == "health"
    assert policy["coverage_limit"] == 100000.00
    assert "copay" in policy


def test_policy_lookup_unknown():
    """Test policy lookup with unknown policy number."""
    policy = policy_lookup.get_policy_info("UNKNOWN-123")
    
    assert policy["policy_type"] == "unknown"
    assert policy["coverage_limit"] > 0


def test_estimate_car_repair():
    """Test car repair cost estimation."""
    data = {
        "claim_type": "car",
        "damage_severity": "moderate",
        "vehicle_info": {"year": 2020}
    }
    
    cost = estimate.estimate_cost(data)
    
    assert cost > 0
    assert isinstance(cost, float)


def test_estimate_health_claim():
    """Test health claim cost estimation."""
    data = {
        "claim_type": "health",
        "claim_amount": 2000.0,
        "policy_info": {
            "deductible": 500.0,
            "copay": 25.0
        }
    }
    
    cost = estimate.estimate_cost(data)
    
    assert cost > 0
    assert cost < 2000.0  # Should be less than claimed due to deductibles


def test_fraud_detector_clean():
    """Test fraud detection on clean claim."""
    state: ClaimState = {
        "claim_id": "TEST-001",
        "claim_type": "car",
        "description": "Minor damage",
        "estimated_amount": 2000.0,
        "claim_data": {}
    }
    
    result = fraud_detector.check_fraud(state)
    
    assert "fraud_score" in result
    assert result["fraud_score"] < 0.5
    assert len(result["indicators"]) == 0


def test_fraud_detector_suspicious():
    """Test fraud detection on suspicious claim."""
    state: ClaimState = {
        "claim_id": "TEST-002",
        "claim_type": "car",
        "description": "minor scratch",
        "estimated_amount": 15000.0,  # High for minor damage
        "claim_data": {}
    }
    
    result = fraud_detector.check_fraud(state)
    
    assert "fraud_score" in result
    # Should have at least one indicator for inconsistent description
    assert len(result["indicators"]) > 0
