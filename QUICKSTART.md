# Quick Start Guide

Get your FastAPI + LangGraph Insurance Claims API running in 5 minutes!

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

## Step 2: Configure API Keys

Edit the `.env` file and add your OpenAI API key:

```
OPENAI_API_KEY=sk-your-actual-api-key-here
```

**Note**: The system will work without an API key for testing, but LLM-based features won't function.

## Step 3: Start the Server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
```

## Step 4: Test the API

### Option 1: Interactive API Docs
Open your browser to: http://localhost:8000/docs

Try submitting a claim directly from the Swagger UI!

### Option 2: Sample Client Script
```bash
python examples/sample_client.py
```

### Option 3: Manual cURL
```bash
# Submit a health claim
curl -X POST http://localhost:8000/api/v1/claims \
  -F "claim_type=health" \
  -F "policy_number=HEALTH-2024-567890" \
  -F "description=Fractured wrist treatment" \
  -F 'claim_data={"claim_amount": 1850.0, "diagnosis_codes": ["S52.501A"]}'
```

## Next Steps

### View Your Claim
After submitting, you'll get a `claim_id`. Use it to check status:
```bash
curl http://localhost:8000/api/v1/claims/YOUR_CLAIM_ID
```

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
