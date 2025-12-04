# API Specification

Base URL: `http://localhost:8000/api/v1`

## Endpoints

### Submit Claim

**POST** `/claims`

Submit a new insurance claim for processing.

**Request Body** (multipart/form-data for car claims, JSON for health):

Car Claim:
```json
{
  "claim_type": "car",
  "policy_number": "CAR-12345",
  "incident_date": "2024-01-15",
  "description": "Rear-end collision on highway",
  "estimated_damage": "moderate"
}
```
+ File upload: `image` (JPG/PNG)

Health Claim:
```json
{
  "claim_type": "health",
  "policy_number": "HEALTH-67890",
  "patient_name": "John Doe",
  "date_of_service": "2024-01-20",
  "provider": "City Hospital",
  "diagnosis": "Fractured wrist",
  "treatment_description": "X-ray and cast application",
  "claim_amount": 1500.00,
  "medical_documents": "base64_encoded_or_url"
}
```

**Response** (201 Created):
```json
{
  "claim_id": "CLM-20240115-ABC123",
  "status": "processing",
  "submitted_at": "2024-01-15T14:30:00Z",
  "message": "Claim submitted successfully"
}
```

### Get Claim Status

**GET** `/claims/{claim_id}`

Retrieve current status and decision for a claim.

**Response** (200 OK):
```json
{
  "claim_id": "CLM-20240115-ABC123",
  "claim_type": "car",
  "status": "completed",
  "decision": "approved",
  "approved_amount": 3500.00,
  "reasoning": "Minor to moderate damage confirmed. Within policy coverage limits. No fraud indicators detected.",
  "processed_at": "2024-01-15T14:35:22Z",
  "submitted_at": "2024-01-15T14:30:00Z"
}
```

### Get Execution Trace

**GET** `/claims/{claim_id}/trace`

Retrieve detailed node-by-node execution trace.

**Response** (200 OK):
```json
{
  "claim_id": "CLM-20240115-ABC123",
  "run_id": "run_abc123xyz",
  "traces": [
    {
      "node": "ingest_node",
      "timestamp": "2024-01-15T14:30:05Z",
      "input": {...},
      "output": {...},
      "duration_ms": 234
    },
    {
      "node": "planner_node",
      "timestamp": "2024-01-15T14:30:06Z",
      "input": {...},
      "output": {"selected_agent": "car"},
      "duration_ms": 123
    }
  ]
}
```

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
