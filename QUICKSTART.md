# Quick Start Guide

Get your **FastAPI + LangGraph Insurance Claims API** running in 5 minutes!

## Prerequisites

- **Python 3.12.10** (recommended) - [Download here](https://www.python.org/downloads/release/python-31210/)
  - ⚠️ **Important**: Use Python 3.12.x for best compatibility. Avoid Python 3.13+ (missing pre-built wheels for some dependencies)
- **HuggingFace API key** (primary) - [Get here](https://huggingface.co/settings/tokens)
- **OpenRouter API key** (fallback) - [Get here](https://openrouter.ai/keys)
- **Tesseract OCR** (optional, for document processing) - [Installation guide](https://github.com/tesseract-ocr/tesseract)

## Step 1: Setup Environment

### On Windows (PowerShell)
```powershell
# Create and activate virtual environment
python -m venv venv
.\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### On Linux/Mac
```bash
# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Step 2: Configure Environment Variables

Create a `.env` file in the project root:

```env
# Primary LLM (for agents)
HUGGINGFACE_API_KEY=hf_your_actual_key_here
OPENROUTER_API_KEY=sk-or-your_actual_key_here
LLM_PROVIDER=huggingface
LLM_MODEL=meta-llama/Llama-3.3-70B-Instruct

# Reviewer LLMs (3 independent reviewers)
REVIEWER_1_MODEL=meta-llama/Llama-3.3-70B-Instruct
REVIEWER_1_API_KEY=hf_your_key_here
REVIEWER_1_FALLBACK_API_KEY=sk-or-your_key_here

REVIEWER_2_MODEL=meta-llama/Llama-3.3-70B-Instruct
REVIEWER_2_API_KEY=hf_your_key_here
REVIEWER_2_FALLBACK_API_KEY=sk-or-your_key_here

REVIEWER_3_MODEL=meta-llama/Llama-3.3-70B-Instruct
REVIEWER_3_API_KEY=hf_your_key_here
REVIEWER_3_FALLBACK_API_KEY=sk-or-your_key_here

# Verifier LLM (aggregates reviewe (Recommended)
Open your browser to: **http://localhost:8000/docs**

Try submitting a claim directly from the Swagger UI:
1. Click on `POST /api/v2/claims`
2. Click "Try it out"
3. Fill in the form fields
4. Upload files (optional)
5. Click "Execute"
6. Copy the `claim_id` from the response
7. Use `GET /api/v2/claims/{claim_id}` to check status

### Option 2: Sample Client Script
```bash
python examples/sample_client.py
```

This script demonstrates:
- Submitting car and health claims
- Polling for claim status
- Retrieving execution traces

### Option 3: cURL Commands

**Submit Car Claim** (v2 with multiple images):
```bash
curl -X POST http://localhost:8000/api/v2/claims \
  -F "claim_type=car" \
  -F "policy_number=CAR-2024-123456" \
  -F "description=Rear-end collision on highway, moderate damage to bumper and trunk" \
  -F 'claim_data={"incident_date": "2026-01-29"}' \
  -F "damage_images=@path/to/front_damage.jpg" \
  -F "damage_images=@path/to/rear_damage.jpg"
```

**Submit Health Claim** (v2 with PDF):
```bash
curl -X POST http://localhost:8000/api/v2/claims \
  -F "claim_type=health" \
  -F "policy_number=HEALTH-2024-567890" \
  -F "description=Fractured wrist treatment with X-ray and cast application" \
  -F 'claim_data={"claim_amount": 1850.0, "diagnosis_codes": ["S52.501A"], "patient_name": "John Doe"}' \
  -F "document_images=@path/to/medical_records.pdf"
```

**Check Claim Status**:
```bash
# Replace with yours
After submitting, you'll get a `claim_id` in format `CLM-YYYYMMDD-{UUID}`. Use it to:

**Check processing status**:
```bash
curl http://localhost:8000/api/v2/claims/YOUR_CLAIM_ID
```

Response will show:
- `status`: "processing" or "completed"
- `decision`: "approved" or "rejected" (when completed)
- `approved_amount`: Final approved amount
- `reasoning`: Complete explanation with key factors

**View detailed execution trace**:
```bash
curl http://localhost:8000/api/v2/claims/YOUR_CLAIM_ID/trace
```

This shows step-by-step execution through all workflow nodes:
- Planner node: Agent selection
- Executor node: ReAct agent execution with tool usage
- Verifier node: Fraud detection results
- Output validation node: Multi-reviewer consensus

### Explore the Data

Claims are stor number:
```bash
uvicorn app.main:app --reload --port 8001
```

### Missing Dependencies
Make sure you activated the virtual environment:
- **Windows**: `.\venv\Scripts\activate`
- **Linux/Mac**: `source venv/bin/activate`

Then reinstall:
```bash
pip install -r requirements.txt
```

### Import Errors
Ensure you're running from the project root directory:
```bash
# Check current directory
pwd  # or "cd" on Windows

# Should show: .../hackathon/Techfiesta
```

### LLM API Errors

**HuggingFace 402 (Payment Required)**:
- Add credits to your HuggingFace account
- Or switch to free models: `LLM_MODEL=google/gemma-2-9b-it`

**OpenRouter 401 (Authentication)**:
- Verify API key at https://openrouter.ai/keys
- Regenerate key if needed

**Timeout Errors**:
- Increase timeout in `.env`: `AGENT_TIMEOUT=120`

### File Upload Issues

**File too large**:
- Default limit is 10MB per file
- Modify in `app/config.py`: `MAX_FILE_SIZE`

**PDF conversion fails**:
- Ensure `pdf2image` and `poppler` are installed
- Windows: Download poppler from https://github.com/oschwartz10612/poppler-windows
pytest

# Run only unit tests
pytest tests/unit/

# Run only integration tests
pytest tests/integration/

# Run with verbose output
pytest -v -smple_client.py
```

### Option 3: Manual cURL
```bash
# Submit a health claim
curl -X POST http://localhost:8000/api/v1/claims \
  -F "claim_type=health" \
  -F "policLLM Models
Edit `.env` to use different models:

**Free/Cheaper Options**:
```env
LLM_MODEL=google/gemma-2-9b-it  # Free on HuggingFace
# or
LLM_MODEL=meta-llama/Llama-3.2-3B-Instruct  # Smaller, faster
```

**Premium Options**:
```env
LLM_PROVIDER=openrouter
LLM_MODEL=openai/gpt-4o  # Latest OpenAI
# or
LL**Full API docs**: http://localhost:8000/docs (Swagger UI)
- **Alternative API docs**: http://localhost:8000/redoc (ReDoc)
- **Architecture guide**: [docs/architecture.md](docs/architecture.md)
- **API specification**: [docs/api_spec.md](docs/api_spec.md)
- **Complete workflow cycle**: [docs/WORKFLOW_CYCLE.md](docs/WORKFLOW_CYCLE.md)
- **Sample payloads**: [samples/](samples/)
- **Project README**: [README.md](README.md)

## Performance Tips

1. **Use v2 API** for better multi-file handling
2. **Enable caching** for policy lookups (modify tools)
3. **Reduce max iterations** for faster processing (default: 15)
4. **Use smaller models** for development (e.g., Llama-3.2-3B)
5. **Disable verbose logging** in production (`AGENT_VERBOSE=false`)

## What's Happening Under the Hood?

When you submit a claim:
1. **API receives request** → Creates background task
2. **Planner routes** → Selects car_agent or health_agent
3. **Agent executes** → Uses ReAct pattern with tools (15 iterations max)
4. **Verifier checks** → Fraud detection + coverage validation
5. **Reviewers validate** → 3 LLMs independently review + 1 verifier aggregates
6. **Decision made** → Approved/Rejected with complete reasoning
7. **Data saved** → Claims, traces, runs stored in JSON
8. **API responds** → Status updates available via GET endpoint

**Total processing time**: ~30-60 seconds depending on claim complexity and LLM speed

## Need Help?

- **Check logs**: Server outputs detailed execution logs
- **View traces**: Use `/claims/{id}/trace` endpoint for debugging
- **Read documentation**: [docs/](docs/) folder has comprehensive guides
- **Run tests**: `pytest` to verify system integrity
- **Check issues**: Review error messages in terminal output

Happy claiming! 🚗🏥💰             # Per-LLM-call timeout
AGENT_VERBOSE=true               # Enable detailed logging
```

### Switch API Versions
Use v1 (single file) or v2 (multi-file):

```env
API_VERSION=v1  # Single file upload
# or
API_VERSION=v2  # Multi-file upload with PDF support
```

Both versions coexist - you can use both endpoints simultaneously.

### Modify Workflow
To change the claim processing pipeline:
1. Edit `app/graph/graph_def.py` - Add/remove nodes
2. Edit node logic in `app/graph/nodes/` - Modify node behavior
3. Update state schema in `app/graph/state_schemas.py` if adding new fields

### Add New Tools
Create custom tools for agents:
1. Create tool in `app/tools/your_tool.py`
2. Register in `app/tools/langchain_tools.py` using `@tool` decorator
3. Add to `get_car_agent_tools()` or `get_health_agent_tools()`

### View Execution Trace
See the detailed workflow execution:
```bash
curl http://localhost:8000/api/v1/claims/YOUR_CLAIM_ID/trace
```

### Run Tests
```bash
# Install test dependencies
pip install pytest pytest-asyncio

# Run all tests
pytest

# Run only unit tests
pytest tests/unit/
```

## Common Issues

### Port Already in Use
Change the port:
```bash
uvicorn app.main:app --reload --port 8001
```

### Missing Dependencies
Make sure you activated the virtual environment:
- Windows: `.\venv\Scripts\activate`
- Linux/Mac: `source venv/bin/activate`

### Import Errors
Make sure you're running from the project root directory.

## Project Structure Overview

```
app/
├── main.py           # Start here - FastAPI app
├── api/              # REST endpoints
├── graph/            # LangGraph workflow
├── agents/           # Car & health insurance agents
├── tools/            # Agent tools (OCR, fraud detection, etc.)
└── storage/          # JSON database & file storage
```

## Customization

### Change Models
Edit `.env`:
```
LLM_MODEL=gpt-3.5-turbo  # Cheaper option
LLM_TEMPERATURE=0.0      # Deterministic responses
```

### Modify Workflow
Edit `app/graph/graph_def.py` to change the node flow.

### Add New Tools
Create new tools in `app/tools/` and register them with agents.

## Documentation

- Full API docs: http://localhost:8000/docs
- Architecture: `docs/architecture.md`
- API spec: `docs/api_spec.md`
- Sample payloads: `samples/`

## Need Help?

Check the main `README.md` for detailed documentation!

Happy claiming! 🚗🏥
