# API Specification

## Overview

The Insurance Claims API provides **two versions** (v1 and v2) for submitting and tracking insurance claims. Both versions support car and health insurance claims with automated AI-powered processing.

- **v1 API**: Single file upload, simpler payload structure
- **v2 API**: Multi-file upload with PDF conversion support (recommended)

**Base URLs**:
- v1: `http://localhost:8000/api/v1`
- v2: `http://localhost:8000/api/v2`

**Default API Version**: Controlled by `API_VERSION` environment variable in `.env`

## v1 API Endpoints

### Submit Claim (v1)

**POST** `/api/v1/claims`

Submit a new insurance claim for processing with single file upload.

**Request** (multipart/form-data):

**Form Fields**:
- `claim_type` (required): "car" or "health"
- `policy_number` (required): Insurance policy number (e.g., "CAR-12345")
- `description` (required): Description of the incident/treatment
- `claim_data` (optional): JSON string with additional claim-specific data
- `image` (optional): Single image file (JPG/PNG) - typically for car damage

**Car Claim Example**:
```bash
curl -X POST http://localhost:8000/api/v1/claims \
  -F "claim_type=car" \
  -F "policy_number=CAR-12345" \
  -F "description=Rear-end collision on highway" \
  -F 'claim_data={"incident_date": "2024-01-15", "estimated_damage": "moderate"}' \
  -F "image=@car_damage.jpg"
```

**Health Claim Example**:
```bash
curl -X POST http://localhost:8000/api/v1/claims \
  -F "claim_type=health" \
  -F "policy_number=HEALTH-67890" \
  -F "description=Fractured wrist treatment" \
  -F 'claim_data={"claim_amount": 1850.0, "diagnosis_codes": ["S52.501A"], "patient_name": "John Doe"}'
```

**Response** (201 Created):
```json
{
  "claim_id": "CLM-20260129-ABC12345",
  "status": "processing",
  "submitted_at": "2026-01-29T14:30:00.123456Z",
  "message": "Claim submitted successfully and is being processed in the background"
}
```

### Get Claim Status (v1)

**GET** `/api/v1/claims/{claim_id}`

Retrieve current status and decision for a claim.

**Response** (200 OK) - Processing:
```json
{
  "claim_id": "CLM-20260129-ABC12345",
  "claim_type": "car",
  "status": "processing",
  "submitted_at": "2026-01-29T14:30:00Z"
}
```

**Response** (200 OK) - Completed:
```json
{
  "claim_id": "CLM-20260129-ABC12345",
  "claim_type": "car",
  "status": "completed",
  "decision": "approved",
  "approved_amount": 3500.00,
  "reasoning": "Minor to moderate damage confirmed via damage classification. Estimated repair cost of $3,500 is within policy coverage limits. No fraud indicators detected. Policy CARR-12345 is active with $50,000 coverage limit.",
  "selected_agent": "car_agent",
  "confidence_score": 0.85,
  "key_factors": [
    "Damage severity: moderate",
    "Estimated cost: $3,500",
    "Policy coverage: valid",
    "Fraud indicators: none"
  ],
  "submitted_at": "2026-01-29T14:30:00Z",
  "processed_at": "2026-01-29T14:31:45Z"
}
```

### Get Execution Trace (v1)

**GET** `/api/v1/claims/{claim_id}/trace`

Retrieve detailed node-by-node execution trace for debugging and auditing.

**Response** (200 OK):
```json
{
  "claim_id": "CLM-20260129-ABC12345",
  "run_id": "run_abc123xyz789",
  "traces": [
    {
      "node": "planner_node",
      "timestamp": "2026-01-29T14:30:05Z",
      "action": "Selected agent: car_agent",
      "selected_agent": "car_agent"
    },
    {
      "node": "executor_node",
      "timestamp": "2026-01-29T14:30:42Z",
      "agent": "car_agent",
      "action": "Agent execution completed",
      "decision": "APPROVE",
      "estimated_amount": 3500.00,
      "confidence_score": 0.85,
      "tools_used": ["classify_damage_from_image", "get_policy_information", "estimate_repair_cost"],
      "intermediate_steps_count": 8,
      "status": "success"
    },
    {
      "node": "verifier_node",
      "timestamp": "2026-01-29T14:31:12Z",
      "action": "Verification completed",
      "fraud_indicators_count": 0,
      "coverage_valid": true
    },
    {
      "node": "output_validation_node",
      "timestamp": "2026-01-29T14:31:45Z",
      "action": "Output validation completed",
      "reviewer_1_judgment": "agree",
      "reviewer_2_judgment": "agree",
      "reviewer_3_judgment": "agree",
      "final_judgment": "agree",
      "decision": "Approved",
      "approved_amount": 3500.00
    }
  ]
}
```

### List Agents (v1)

**GET** `/api/v1/agents`

List available agents and their capabilities.

**Response** (200 OK):
```json
{
  "agents": [
    {
      "name": "car_agent",
      "description": "Specialized agent for car insurance claims with damage classification and cost estimation",
      "claim_types": ["car"],
      "tools": [
        "classify_damage_from_image",
        "extract_text_from_image",
        "detect_ai_generated_image",
        "get_policy_information",
        "estimate_repair_cost",
        "check_fraud_indicators"
      ]
    },
    {
      "name": "health_agent",
      "description": "Specialized agent for health insurance claims with medical code validation",
      "claim_types": ["health"],
      "tools": [
        "extract_medical_codes",
        "extract_text_from_image",
        "detect_ai_generated_image",
        "get_policy_information",
        "estimate_repair_cost",
        "check_fraud_indicators"
      ]
    }
  ]
}
```

## v2 API Endpoints

### Submit Claim (v2)

**POST** `/api/v2/claims`

Submit a claim with **multi-file upload support** and automatic PDF-to-JPEG conversion.

**Request** (multipart/form-data):

**Form Fields**:
- `claim_type` (required): "car" or "health"
- `policy_number` (required): Insurance policy number
- `description` (required): Description of the incident/treatment
- `claim_data` (optional): JSON string with additional data
- `damage_images` (optional, multiple): Car damage photos (JPG/PNG)
- `document_images` (optional, multiple): Medical documents, prescriptions (JPG/PNG/PDF)

**Note**: PDFs are automatically converted to JPEGs for processing.

**Car Claim Example** (Multiple Damage Photos):
```bash
curl -X POST http://localhost:8000/api/v2/claims \
  -F "claim_type=car" \
  -F "policy_number=CAR-12345" \
  -F "description=Multi-vehicle accident with front and rear damage" \
  -F 'claim_data={"incident_date": "2026-01-29"}' \
  -F "damage_images=@front_damage.jpg" \
  -F "damage_images=@rear_damage.jpg" \
  -F "damage_images=@side_view.jpg"
```

**Health Claim Example** (With PDFs):
```bash
curl -X POST http://localhost:8000/api/v2/claims \
  -F "claim_type=health" \
  -F "policy_number=HEALTH-67890" \
  -F "description=Surgery with follow-up treatment" \
  -F 'claim_data={"claim_amount": 12500.0, "patient_name": "Jane Doe"}' \
  -F "document_images=@medical_records.pdf" \
  -F "document_images=@prescription.jpg"
```

**Response** (201 Created):
```json
{
  "claim_id": "CLM-20260129-ABC12345",
  "status": "processing",
  "submitted_at": "2026-01-29T14:30:00.123456Z",
  "message": "Claim submitted successfully and is being processed in the background",
  "files_uploaded": {
    "damage_images": 3,
    "document_images": 2,
    "pdfs_converted": 1
  }
}
```

### Get Claim Status (v2)

**GET** `/api/v2/claims/{claim_id}`

Same response structure as v1, with additional file information.

### Get Execution Trace (v2)

**GET** `/api/v2/claims/{claim_id}/trace`

Same response structure as v1.

### List Agents (v2)

**GET** `/api/v2/agents`

Same response structure as v1.

## Status Codes

- `200 OK`: Request successful
- `201 Created`: Claim created successfully
- `400 Bad Request`: Invalid input data
- `404 Not Found`: Claim not found
- `422 Unprocessable Entity`: Validation error
- `500 Internal Server Error`: Server error

## Error Response Format

```json
{
  "detail": "Error message describing what went wrong"
}
```

## Rate Limiting

Currently no rate limiting is implemented. In production, consider adding rate limits per API key or IP address.

## Authentication

Currently no authentication is required. In production, implement API key or OAuth2 authentication.
