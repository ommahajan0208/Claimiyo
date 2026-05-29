# Quick Start (Backend + Optional Frontend)

This repo contains a FastAPI backend for AI-assisted insurance-claims processing (LangGraph + LangChain) and a Vite/React frontend.

If you only want to try the system quickly, start the backend and use Swagger at `http://localhost:8000/docs`.

## Prerequisites

- Python 3.12.x recommended (some ML deps may not ship wheels for 3.13+)
- An LLM API key:
  - OpenRouter: set `OPENROUTER_API_KEY` (default provider in code)
  - HuggingFace: set `HUGGINGFACE_API_KEY` and `LLM_PROVIDER=huggingface`
  - Ollama (local): install Ollama, run `ollama pull llama3:latest`, and set `LLM_PROVIDER=ollama`
- Optional (only needed for certain tools):
  - Tesseract OCR (for `pytesseract`)
  - Poppler (for PDF → image conversion via `pdf2image` on Windows)

## 1) Create & activate a virtualenv

### Windows (PowerShell)

```powershell
py -3.12 -m venv venv
./venv/Scripts/Activate.ps1
python -m pip install -U pip
pip install -r requirements.txt
```

### macOS/Linux (bash)

```bash
python3.12 -m venv venv
source venv/bin/activate
python -m pip install -U pip
pip install -r requirements.txt
```

## 2) Configure environment variables

Create a `.env` file in the repo root (same folder as `requirements.txt`). The backend loads it automatically.

Minimum for OpenRouter (recommended default):

```env
OPENROUTER_API_KEY=your_openrouter_key

# Defaults are already set in app/config.py, but you can override them:
LLM_PROVIDER=openrouter
LLM_MODEL=openai/gpt-4o-mini

# Keep this as v1 unless you know what you’re doing.
# The backend always mounts the dedicated v2 router at /api/v2.
API_VERSION=v1
```

Minimum for HuggingFace:

```env
HUGGINGFACE_API_KEY=hf_your_token
LLM_PROVIDER=huggingface
```

Minimum for Ollama (local):

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3:latest
```

Run Ollama before starting the backend:

```bash
ollama serve
ollama pull llama3:latest
```

Compatibility note:
- This repo is pinned to `langchain==0.1.0` and `langchain-community==0.0.10`.
- Ollama integration uses `langchain_community.chat_models.ChatOllama`.
- Do not add `langchain-ollama` unless you upgrade the full LangChain stack together.

Optional knobs (timeouts/limits):

```env
AGENT_MAX_ITERATIONS=15
AGENT_MAX_EXECUTION_TIME=300
AGENT_TIMEOUT=60
MAX_UPLOAD_SIZE_MB=10
LOG_LEVEL=INFO
```

## 3) Start the backend

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Quick checks:

- `GET http://localhost:8000/health`
- Swagger UI: `http://localhost:8000/docs`

## 4) Use the API

### v1 (single image field)

The v1 routes are mounted under `/api/v1` when `API_VERSION=v1`.

Submit a health claim (no file required):

```bash
curl -X POST http://localhost:8000/api/v1/claims \
  -F "claim_type=health" \
  -F "policy_number=HEALTH-2024-567890" \
  -F "description=Fractured wrist treatment" \
  -F 'claim_data={"claim_amount": 1850.0, "diagnosis_codes": ["S52.501A"], "procedure_codes": ["73110", "29065"]}'
```

Windows (PowerShell) one-liner:

```powershell
curl.exe -X POST "http://localhost:8000/api/v1/claims" -F "claim_type=health" -F "policy_number=HEALTH-2024-567890" -F "description=Fractured wrist treatment" -F 'claim_data={"claim_amount":1850.0,"diagnosis_codes":["S52.501A"],"procedure_codes":["73110","29065"]}'
```

Submit a car claim (optional single image via `image`):

```bash
curl -X POST http://localhost:8000/api/v1/claims \
  -F "claim_type=car" \
  -F "policy_number=CAR-2024-001234" \
  -F "description=Minor scratch on door" \
  -F 'claim_data={"incident_date": "2024-01-15"}' \
  -F "image=@path/to/damage.jpg"
```

Windows (PowerShell) one-liner:

```powershell
curl.exe -X POST "http://localhost:8000/api/v1/claims" -F "claim_type=car" -F "policy_number=CAR-2024-001234" -F "description=Minor scratch on door" -F 'claim_data={"incident_date":"2024-01-15"}' -F "image=@path\\to\\damage.jpg"
```

Check status and trace:

```bash
curl http://localhost:8000/api/v1/claims/CLM-YYYYMMDD-XXXXXXXX
curl http://localhost:8000/api/v1/claims/CLM-YYYYMMDD-XXXXXXXX/trace
```

### v2 (multi-file: damage images + PDFs)

The v2 routes are always mounted at `/api/v2`.

```bash
curl -X POST http://localhost:8000/api/v2/claims \
  -F "claim_type=car" \
  -F "policy_number=CAR-2024-123456" \
  -F "description=Rear-end collision, bumper damage" \
  -F 'claim_data={"incident_date": "2026-01-29"}' \
  -F "damage_images=@path/to/front.jpg" \
  -F "damage_images=@path/to/rear.jpg" \
  -F "pdfs=@path/to/estimate.pdf"
```

Windows (PowerShell) one-liner:

```powershell
curl.exe -X POST "http://localhost:8000/api/v2/claims" -F "claim_type=car" -F "policy_number=CAR-2024-123456" -F "description=Rear-end collision, bumper damage" -F 'claim_data={"incident_date":"2026-01-29"}' -F "damage_images=@path\\to\\front.jpg" -F "damage_images=@path\\to\\rear.jpg" -F "pdfs=@path\\to\\estimate.pdf"
```

Notes for v2:

- `damage_images` is only valid for `claim_type=car`
- PDFs are sent in the `pdfs` field
- Total files: max 5; total payload size: max 20 MB (server-side validation)

## 5) Run the sample client

With the backend running:

```bash
python examples/sample_client.py
```

## 6) (Optional) Run the frontend

The frontend is in `frontend/`.

```powershell
cd frontend
npm install
npm run dev
```

Important: the frontend currently calls `baseURL: "/api/v1"`. In Vite dev mode you’ll typically need a proxy (not configured yet in `frontend/vite.config.ts`) or run the frontend behind the same origin as the backend.

## 7) Run tests

```bash
pytest
```

## Troubleshooting

- Missing Poppler (PDF conversion on Windows): `pdf2image` needs Poppler available on `PATH`.
- Tesseract not found: install Tesseract and ensure the `tesseract` executable is on `PATH`.
- Route confusion: keep `API_VERSION=v1` so v1 stays at `/api/v1` and v2 stays at `/api/v2`.

More docs:

- `README.md`
- `docs/architecture.md`
- `docs/api_spec.md`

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
