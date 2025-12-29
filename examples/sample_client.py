"""Sample Python client for testing the Insurance Claims API."""
import requests
import json
import time
from pathlib import Path

# API configuration
API_BASE_URL = "http://localhost:8000/api/v1"


def submit_car_claim(image_path=None):
    """Submit a car insurance claim."""
    print("\n=== Submitting Car Claim ===")
    
    url = f"{API_BASE_URL}/claims"
    
    # Form data
    data = {
        "claim_type": "car",
        "policy_number": "CAR-2024-001234",
        "description": "Rear-end collision while stopped at traffic light. Moderate damage to bumper and trunk.",
        "claim_data": json.dumps({
            "incident_date": "2024-01-15",
            "incident_location": "Highway 101, Exit 23",
            "vehicle_info": {
                "make": "Toyota",
                "model": "Camry",
                "year": 2020
            }
        })
    }
    
    # Add image file if provided
    files = None
    if image_path and Path(image_path).exists():
        files = {"image": open(image_path, "rb")}
    
    try:
        response = requests.post(url, data=data, files=files)
        response.raise_for_status()
        
        result = response.json()
        print(f"✓ Claim submitted: {result['claim_id']}")
        return result["claim_id"]
        
    except requests.exceptions.RequestException as e:
        print(f"✗ Error submitting claim: {e}")
        return None
    finally:
        if files:
            files["image"].close()


def submit_health_claim():
    """Submit a health insurance claim."""
    print("\n=== Submitting Health Claim ===")
    
    url = f"{API_BASE_URL}/claims"
    
    # Health claims are JSON-based
    data = {
        "claim_type": "health",
        "policy_number": "HEALTH-2024-567890",
        "description": "X-ray and cast application for fractured wrist",
        "claim_data": json.dumps({
            "patient_name": "John Doe",
            "date_of_service": "2024-01-20",
            "provider": "City General Hospital",
            "diagnosis": "Closed fracture of distal radius, right wrist",
            "diagnosis_codes": ["S52.501A"],
            "procedure_codes": ["73110", "29065"],
            "claim_amount": 1850.00,
            "itemized_charges": [
                {"description": "Emergency room visit", "code": "99284", "amount": 450.00},
                {"description": "X-ray, wrist, 3 views", "code": "73110", "amount": 200.00},
                {"description": "Cast application", "code": "29065", "amount": 150.00},
                {"description": "Physician services", "code": "99213", "amount": 250.00},
                {"description": "Medical supplies", "amount": 800.00}
            ]
        })
    }
    
    try:
        response = requests.post(url, data=data)
        response.raise_for_status()
        
        result = response.json()
        print(f"✓ Claim submitted: {result['claim_id']}")
        return result["claim_id"]
        
    except requests.exceptions.RequestException as e:
        print(f"✗ Error submitting claim: {e}")
        return None


def get_claim_status(claim_id):
    """Get claim status and decision."""
    print(f"\n=== Getting Status for {claim_id} ===")
    
    url = f"{API_BASE_URL}/claims/{claim_id}"
    
    try:
        response = requests.get(url)
        response.raise_for_status()
        
        claim = response.json()
        
        print(f"Status: {claim.get('status')}")
        print(f"Decision: {claim.get('final_decision')}")
        print(f"Amount: ${claim.get('approved_amount', 0):,.2f}")
        print(f"Reasoning: {claim.get('reasoning', 'N/A')}")
        
        return claim
        
    except requests.exceptions.RequestException as e:
        print(f"✗ Error getting claim status: {e}")
        return None


def get_claim_trace(claim_id):
    """Get execution trace for a claim."""
    print(f"\n=== Getting Trace for {claim_id} ===")
    
    url = f"{API_BASE_URL}/claims/{claim_id}/trace"
    
    try:
        response = requests.get(url)
        response.raise_for_status()
        
        trace = response.json()
        
        print(f"Run ID: {trace.get('run_id')}")
        print(f"Trace steps: {len(trace.get('traces', []))}")
        
        for step in trace.get("traces", []):
            print(f"  - {step.get('node')}: {step.get('action')}")
        
        return trace
        
    except requests.exceptions.RequestException as e:
        print(f"✗ Error getting trace: {e}")
        return None


def list_agents():
    """List available agents."""
    print("\n=== Available Agents ===")
    
    url = f"{API_BASE_URL}/agents"
    
    try:
        response = requests.get(url)
        response.raise_for_status()
        
        data = response.json()
        
        for agent in data.get("agents", []):
            print(f"\n{agent['name']}:")
            print(f"  Description: {agent['description']}")
            print(f"  Tools: {', '.join(agent['tools'])}")
        
    except requests.exceptions.RequestException as e:
        print(f"✗ Error listing agents: {e}")


def main():
    """Run sample API interactions."""
    print("=" * 60)
    print("Insurance Claims API - Sample Client")
    print("=" * 60)
    
    # List available agents
    list_agents()
    
    # Submit a car claim
    car_claim_id = submit_car_claim()
    
    # Wait a moment for processing
    if car_claim_id:
        print("\nWaiting for processing...")
        time.sleep(2)
        
        # Get claim status
        get_claim_status(car_claim_id)
        
        # Get execution trace
        get_claim_trace(car_claim_id)
    
    # Submit a health claim
    health_claim_id = submit_health_claim()
    
    if health_claim_id:
        print("\nWaiting for processing...")
        time.sleep(2)
        
        # Get claim status
        get_claim_status(health_claim_id)
        
        # Get execution trace
        get_claim_trace(health_claim_id)
    
    print("\n" + "=" * 60)
    print("Sample client completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
