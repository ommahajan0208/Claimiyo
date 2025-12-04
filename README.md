# FastAPI + LangGraph Insurance Claims System

An intelligent insurance claims processing backend that uses LangGraph for orchestration and LangChain agents for automated claim assessment.

## Features

- **Multi-domain Support**: Handles both car and health insurance claims
- **Intelligent Routing**: Automatically routes claims to specialized agents
- **Automated Assessment**: Uses AI to analyze damage, extract information, and estimate costs
- **Fraud Detection**: Built-in heuristics for identifying suspicious claims
- **Full Traceability**: Track every step of the claim processing workflow
- **RESTful API**: Clean, versioned API for claim submission and status tracking

## Architecture

The system uses a LangGraph workflow with the following nodes:
1. **Ingest**: Validates claim data and stores uploaded files
2. **Planner**: Routes to appropriate agent (car/health)
3. **Executor**: Runs specialized agent with domain-specific tools
4. **Verifier**: Performs fraud checks and coverage validation
5. **Decision**: Makes final approve/reject decision

## Quick Start

### Prerequisites

- Python 3.10+
- OpenAI API key
- Tesseract OCR (optional, for document processing)

### Installation

```bash
# Create virtual environment
python -m venv venv

# Activate on Windows
venv\Scripts\activate

# Activate on Linux/Mac
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment - add your OpenAI API key
# Edit .env and replace your_openai_api_key_here with actual key
```

### Running the Server

```bash
# Development
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Or use the provided script (Linux/Mac)
chmod +x examples/local_run.sh
./examples/local_run.sh
```

### Testing the API

1. **Access API Documentation**: Open http://localhost:8000/docs

2. **Use the sample client**:
```bash
python examples/sample_client.py
```

3. **Manual testing with curl**:

```bash
# Health claim
curl -X POST http://localhost:8000/api/v1/claims \
  -F "claim_type=health" \
  -F "policy_number=HEALTH-2024-567890" \
  -F "description=Fractured wrist treatment" \
  -F 'claim_data={"claim_amount": 1850.0, "diagnosis_codes": ["S52.501A"]}'

# Get claim status
curl http://localhost:8000/api/v1/claims/{claim_id}
```

### API Endpoints

- `POST /api/v1/claims` - Submit a new claim
- `GET /api/v1/claims/{id}` - Get claim status and decision
- `GET /api/v1/claims/{id}/trace` - Get detailed execution trace
- `GET /api/v1/agents` - List available agents

## Project Structure

```
├── app/
│   ├── main.py              # FastAPI app entry point
│   ├── config.py            # Configuration management
│   ├── api/                 # API routes
│   ├── core/                # Workflow runner & task manager
│   ├── storage/             # JSON & file storage
│   ├── graph/               # LangGraph workflow definition
│   │   ├── graph_def.py     # Workflow structure
│   │   ├── state_schemas.py # State definitions
│   │   └── nodes/           # Workflow nodes
│   ├── agents/              # Domain-specific agents
│   │   ├── car_agent.py     # Car insurance agent
│   │   └── health_agent.py  # Health insurance agent
│   └── tools/               # Agent tools
│       ├── damage_classifier.py
│       ├── ocr.py
│       ├── policy_lookup.py
│       ├── estimate.py
│       ├── fraud_detector.py
│       └── medical_code_extractor.py
├── data/
│   ├── uploads/             # Uploaded files
│   └── db/                  # JSON databases
├── docs/                    # Documentation
├── samples/                 # Sample claim payloads
├── examples/                # Example scripts
└── tests/                   # Unit & integration tests
```

## Development

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run all tests
pytest

# Run specific test suite
pytest tests/unit/
pytest tests/integration/
```

### Code Style

```bash
# Format code
black app/

# Lint code
ruff check app/
```

## Extending the System

### Adding a New Claim Type

1. Create a new agent in `app/agents/`
2. Add tools specific to that claim type in `app/tools/`
3. Update the planner node to route to your new agent
4. Add sample claim in `samples/`

### Integrating Real Models

The current implementation uses stub/mock implementations for:
- Damage classification (replace with CV model)
- OCR (integrate pytesseract or cloud APIs)
- Fraud detection (add ML model)
- Medical code extraction (add NLP model)

See inline comments in tool files for integration notes.

## Production Considerations

- Replace JSON file storage with proper database (PostgreSQL, MongoDB)
- Add authentication & authorization
- Implement rate limiting
- Add comprehensive error handling
- Set up monitoring and logging (e.g., Sentry, CloudWatch)
- Use proper secrets management
- Deploy with Docker/Kubernetes
- Add caching layer (Redis)
- Implement async processing for long-running claims

## License

MIT
