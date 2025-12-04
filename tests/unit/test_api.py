"""Unit tests for API endpoints."""
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_root_endpoint():
    """Test root endpoint."""
    response = client.get("/")
    
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "version" in data


def test_health_check():
    """Test health check endpoint."""
    response = client.get("/health")
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


def test_list_agents():
    """Test listing available agents."""
    response = client.get("/api/v1/agents")
    
    assert response.status_code == 200
    data = response.json()
    assert "agents" in data
    assert len(data["agents"]) >= 2  # car and health agents


def test_get_agent_info():
    """Test getting specific agent info."""
    response = client.get("/api/v1/agents/car_agent")
    
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "car_agent"
    assert "tools" in data


def test_get_nonexistent_claim():
    """Test getting a claim that doesn't exist."""
    response = client.get("/api/v1/claims/NONEXISTENT-001")
    
    assert response.status_code == 404


# Note: Testing actual claim submission requires mocking the workflow
# See integration tests for end-to-end testing
