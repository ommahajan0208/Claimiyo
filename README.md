# FastAPI + LangGraph Insurance Claims System

An intelligent, AI-powered insurance claims processing backend that combines **LangGraph** for workflow orchestration and **LangChain ReAct agents** for automated, explainable claim assessment. The system uses multi-LLM validation to ensure accurate and fraud-resistant claim decisions.

## Features

- **Multi-domain Support**: Handles both car insurance (vehicle damage) and health insurance (medical) claims
- **Intelligent Routing**: Automatically routes claims to specialized domain agents based on claim type
- **ReAct Agent Pattern**: Uses LangChain's Reasoning + Acting pattern for transparent, step-by-step decision-making
- **Multi-LLM Validation**: 3-reviewer consensus system with verifier aggregation for reliable decisions
- **Automated Assessment**: AI-powered damage classification, OCR, medical code extraction, and cost estimation
- **Advanced Fraud Detection**: Built-in heuristics and AI-generated image detection
- **Full Traceability**: Complete execution trace with intermediate steps, tool usage, and reasoning
- **Dual API Versions**: v1 (single image) and v2 (multi-file support with PDF conversion)
- **Asynchronous Processing**: Background task execution with real-time status tracking
- **RESTful API**: Clean, versioned FastAPI endpoints with automatic OpenAPI documentation

## Architecture

The system uses a **5-stage LangGraph workflow** with specialized nodes:

1. **Planner Node**: Routes claims to appropriate agent (`car_agent` or `health_agent`) based on claim type
2. **Executor Node**: Runs specialized ReAct agent with domain-specific tools (~15 max iterations, 300s timeout)
3. **Verifier Node**: Performs fraud detection, policy validation, and coverage limit checks
4. **Output Validation Node**: Multi-reviewer validation system:
   - 3 independent LLM reviewers evaluate the agent's decision in parallel
   - 1 verifier LLM aggregates reviewer feedback and makes final judgment
   - Consensus-based decision with tie-breaking logic
5. **END**: Final decision output (Approved/Rejected/Needs Review)

## Quick Start

### Prerequisites

- **Python 3.12.10** (recommended) 
  - **Important**: Use Python 3.12.x for best compatibility. Avoid Python 3.13+ (missing pre-built wheels)
- HuggingFace API key and/or OpenRouter API key
- Ollama installed locally (only if you use `LLM_PROVIDER=ollama`)
  - Install from `https://ollama.com/download`
  - Pull the default model: `ollama pull llama3:latest`
- Tesseract OCR 

### Installation

#### Windows (PowerShell)

```powershell
# Verify Python version (should be 3.12.x)
py -3.12 --version

# Create virtual environment with Python 3.12
py -3.12 -m venv venv

# Activate virtual environment
.\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file for API keys
# Add your API keys:
# HUGGINGFACE_API_KEY=your_hf_key_here
# OPENROUTER_API_KEY=your_openrouter_key_here
```

#### Linux/Mac

```bash
# Verify Python version
python3.12 --version

# Create virtual environment
python3.12 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
# Add your API keys:
# HUGGINGFACE_API_KEY=your_hf_key_here
# OPENROUTER_API_KEY=your_openrouter_key_here
```

### Environment Configuration

Create a `.env` file in the project root with the following configuration:

```env
# Primary LLM Provider (for agents)
HUGGINGFACE_API_KEY=your_huggingface_api_key_here
OPENROUTER_API_KEY=your_openrouter_api_key_here
LLM_PROVIDER=ollama  # "huggingface" | "openrouter" | "ollama"
LLM_MODEL=meta-llama/Llama-3.3-70B-Instruct  # used by huggingface/openrouter

# Ollama (local) activation
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3:latest

# Reviewer LLMs (3 independent reviewers for output validation)
REVIEWER_1_MODEL=meta-llama/Llama-3.3-70B-Instruct
REVIEWER_1_API_KEY=your_hf_api_key
REVIEWER_1_FALLBACK_API_KEY=your_openrouter_api_key

REVIEWER_2_MODEL=meta-llama/Llama-3.3-70B-Instruct
REVIEWER_2_API_KEY=your_hf_api_key
REVIEWER_2_FALLBACK_API_KEY=your_openrouter_api_key

REVIEWER_3_MODEL=meta-llama/Llama-3.3-70B-Instruct
REVIEWER_3_API_KEY=your_hf_api_key
REVIEWER_3_FALLBACK_API_KEY=your_openrouter_api_key

# Verifier LLM (aggregates reviewer feedback)
VERIFIER_MODEL=meta-llama/Llama-3.3-70B-Instruct
VERIFIER_API_KEY=your_hf_api_key
VERIFIER_FALLBACK_API_KEY=your_openrouter_api_key

# API Version (v1 or v2)
API_VERSION=v2  # v2 supports multi-file uploads and PDF conversion

# Optional: Timeouts and Limits
AGENT_TIMEOUT=60
REVIEWER_TIMEOUT=60
VERIFIER_TIMEOUT=60
AGENT_MAX_ITERATIONS=15
AGENT_MAX_EXECUTION_TIME=300
```

**Note**: If `LLM_PROVIDER=ollama`, the system uses `OLLAMA_MODEL` (default `llama3:latest`) for main and reviewer/verifier LLM calls through LangChain's Ollama chat model integration. For non-ollama providers, the existing HuggingFace/OpenRouter fallback behavior remains unchanged.

**Compatibility note**: This repo currently uses `langchain==0.1.0` and `langchain-community==0.0.10`, so Ollama support is provided via `langchain_community.chat_models.ChatOllama`. Do not add `langchain-ollama` unless you upgrade the full LangChain stack together.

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

#### v1 API (Single File Upload)
- `POST /api/v1/claims` - Submit a new claim with single image
- `GET /api/v1/claims/{id}` - Get claim status and decision
- `GET /api/v1/claims/{id}/trace` - Get detailed execution trace
- `GET /api/v1/agents` - List available agents

#### v2 API (Multi-File Upload with PDF Support)
- `POST /api/v2/claims` - Submit a new claim with multiple damage_images and document_images
- `GET /api/v2/claims/{id}` - Get claim status and decision
- `GET /api/v2/claims/{id}/trace` - Get detailed execution trace
- `GET /api/v2/agents` - List available agents

**v2 Features**:
- Multiple damage image uploads for car claims
- Multiple document uploads (PDFs automatically converted to JPEGs)
- Better suited for complex claims with multiple evidence files

## Project Structure

```
├── app/
│   ├── main.py                    # FastAPI app entry point with CORS
│   ├── config.py                  # Configuration management (env vars, paths, timeouts)
│   ├── langchain_utils.py         # LLM creation utilities with multi-provider fallback
│   ├── logging_config.py          # Logging configuration
│   ├── api/                       # API routes
│   │   ├── routes.py              # Main router combining v1 and v2
│   │   ├── v1/                    # v1 API (single file upload)
│   │   │   ├── claims.py          # Claims endpoints
│   │   │   └── agents.py          # Agent listing endpoint
│   │   └── v2/                    # v2 API (multi-file upload + PDF support)
│   │       ├── claims.py          # Claims endpoints
│   │       └── agents.py          # Agent listing endpoint
│   ├── core/                      # Workflow execution
│   │   └── runner.py              # LangGraph workflow runner (sync & async)
│   ├── storage/                   # Data persistence
│   │   ├── json_store.py          # Claims, traces, runs JSON storage
│   │   └── file_store.py          # File upload handling & PDF conversion
│   ├── graph/                     # LangGraph workflow orchestration
│   │   ├── graph_def.py           # Workflow graph structure (5 nodes)
│   │   ├── state_schemas.py       # ClaimState TypedDict definition
│   │   └── nodes/                 # Workflow node implementations
│   │       ├── planner_node.py    # Routes to car/health agent
│   │       ├── executor_node.py   # Runs ReAct agent with tools
│   │       ├── verifier_node.py   # Fraud detection & coverage validation
│   │       └── output_validation_node.py  # 3-reviewer + verifier validation
│   ├── agents/                    # ReAct agents
│   │   ├── car_agent.py           # Car insurance ReAct agent
│   │   ├── health_agent.py        # Health insurance ReAct agent
│   │   └── prompts.py             # System prompts for agents & reviewers
│   ├── tools/                     # Agent tools (LangChain tools)
│   │   ├── langchain_tools.py     # Tool registration & exports
│   │   ├── damage_classifier.py   # Image-based damage classification
│   │   ├── ocr.py                 # Text extraction from images
│   │   ├── policy_lookup.py       # Policy information retrieval
│   │   ├── estimate.py            # Cost estimation
│   │   ├── fraud_detector.py      # Fraud heuristics & pattern detection
│   │   ├── ai_image_detector.py   # AI-generated image detection
│   │   └── medical_code_extractor.py  # ICD/CPT medical code extraction
│   └── model/                     # ML models (optional)
│       ├── car_damage_detection.py
│       ├── car-damage.pt          # YOLO weights
│       └── AI_Image_Detector.py
├── data/
│   ├── uploads/                   # Uploaded files organized by claim_id
│   └── db/                        # JSON databases
│       ├── claims.json            # Final claim decisions
│       ├── traces.json            # Execution traces
│       └── runs.json              # Workflow run metadata
├── docs/                          # Documentation
│   ├── architecture.md            # System architecture details
│   ├── api_spec.md                # API specification
│   └── WORKFLOW_CYCLE.md          # Complete execution cycle documentation
├── samples/                       # Sample claim payloads
│   ├── sample_car_claim.json
│   └── sample_health_claim.json
├── examples/                      # Example scripts
│   ├── sample_client.py           # Python client example
│   └── local_run.sh               # Server startup script
└── tests/                         # Unit & integration tests
    ├── unit/                      # Unit tests for tools and API
    └── integration/               # End-to-end workflow tests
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

### Data Layer
- **Replace JSON storage** with production database (PostgreSQL for relational data, MongoDB for document storage)
- **Add database migrations** for schema version management
- **Implement connection pooling** for database efficiency
- **Add Redis caching** for policy lookups and frequent queries

### Security
- **Authentication & Authorization**: Implement API key authentication or OAuth2
- **Rate limiting**: Add rate limiting per API key/IP (e.g., 100 requests/minute)
- **Input validation**: Strengthen file upload validation (file size, type, malware scanning)
- **Secrets management**: Use AWS Secrets Manager, Azure Key Vault, or HashiCorp Vault
- **HTTPS enforcement**: Deploy behind reverse proxy with TLS certificates

### Scalability
- **Containerization**: Package with Docker for consistent deployment
- **Orchestration**: Deploy on Kubernetes with horizontal pod autoscaling
- **Message queue**: Use Celery + RabbitMQ/Redis for background task processing
- **Load balancing**: Use nginx or cloud load balancers for traffic distribution
- **Stateless design**: Ensure API servers are stateless for horizontal scaling

### Monitoring & Observability
- **Application monitoring**: Sentry or Rollbar for error tracking
- **Performance monitoring**: New Relic, DataDog, or Prometheus + Grafana
- **Logging**: Centralized logging with ELK Stack (Elasticsearch, Logstash, Kibana)
- **Tracing**: Distributed tracing with Jaeger or OpenTelemetry
- **Metrics**: Track claim processing times, approval rates, fraud detection accuracy

### AI/LLM Considerations
- **Cost optimization**: Implement request caching, use smaller models for simple tasks
- **Fallback strategies**: Multiple LLM provider support (already implemented)
- **Response validation**: Add schema validation for LLM outputs
- **Prompt versioning**: Version control for agent prompts with A/B testing
- **Token usage tracking**: Monitor and alert on API usage limits

### Compliance & Audit
- **Audit trail**: Enhanced logging for all claim decisions and changes
- **Data retention**: Implement policies for GDPR/HIPAA compliance
- **Explainability**: Maintain detailed decision traces (already implemented)
- **Manual review workflow**: Add human-in-the-loop for edge cases

### Testing & CI/CD
- **Automated testing**: Expand unit and integration test coverage (>80%)
- **CI/CD pipeline**: GitHub Actions, GitLab CI, or Jenkins
- **Staging environment**: Mirror production for pre-deployment validation
- **Canary deployments**: Gradual rollout of new versions

## License

Apache-2.0 license
