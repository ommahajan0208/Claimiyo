# AI Coding Agent Instructions for Insurance Claims System

## System Overview

This is a **LangGraph-based insurance claims processing backend** that uses LangChain agents to automatically assess car and health insurance claims. The system orchestrates a multi-stage workflow with specialized agents, fraud detection, and consensus-based verification.

**Key Architecture**: FastAPI → LangGraph Workflow → Specialized Agents → Verification Layer → JSON Storage

## Critical Workflow: 5-Stage Pipeline

The claim processing follows an immutable sequence defined in [app/graph/graph_def.py](app/graph/graph_def.py):

1. **Planner** (Routing): Routes claims to `car_agent` or `health_agent` based on claim type
2. **Executor** (Agent Work): ReAct agent runs with domain-specific tools (~15 max iterations, 300s timeout)
3. **Verifier** (Fraud Check): Validates coverage and detects fraud patterns
4. **Output Validator** (Consensus): 3 independent reviewers vote on decision; verifier breaks ties
5. **Decision** (Final): Outputs approved/rejected/needs_review

State flows through [app/graph/state_schemas.py](app/graph/state_schemas.py) `ClaimState` TypedDict—preserve all fields when modifying state.

## Data Flow & Persistence

- **Claim IDs**: Format `CLM-YYYYMMDD-{8-char-UUID}` (e.g., `CLM-20260101-A1B2C3D4`)
- **JSON Storage**: [data/db/](data/db/) contains claims.json, traces.json, runs.json (NOT a database—manual JSON files)
- **File Uploads**: [data/uploads/{claim_id}/](data/uploads/) stores images and converted PDFs
- **Image Handling**: Single image (v1 API) or multi-image support (v2 API) with automatic PDF→JPEG conversion

**Pattern**: Always use [app/storage/json_store.py](app/storage/json_store.py) functions (`save_claim`, `get_claim`, `save_trace`) rather than direct file I/O.

## Agent Framework (ReAct Pattern)

Both agents follow [langchain ReAct agent executor](https://python.langchain.com/docs/modules/agents/agent_types/react/) with:

- **Max iterations**: Configurable via `AGENT_MAX_ITERATIONS` (default 15)
- **Tools**: Domain-specific tools injected via `get_car_agent_tools()` / `get_health_agent_tools()`
- **Prompts**: [app/agents/prompts.py](app/agents/prompts.py) contains system messages (not prompts—custom structure)
- **Deterministic**: Temperature=0.0 for consistent decisions
- **Output format**: Must parse `agent_output` dict with keys: `decision`, `reasoning`, `estimated_amount`, `confidence_score`, `key_factors`, `tools_used`, `intermediate_steps`

**Example tool usage**: Damage classifier returns JSON with `severity` (minor/moderate/severe), `damage_types`, `confidence`, `location`.

## API Versioning Pattern

- **v1 API** ([app/api/v1/](app/api/v1/)): Single image, simple claim submission
- **v2 API** ([app/api/v2/](app/api/v2/)): Multi-file support (damage_images[], document_images[]), PDF handling
- Both exist in parallel; API_VERSION env var controls default route
- Endpoint format: `/api/{version}/claims` and `/api/{version}/agents`

## Configuration & Environment

All config via [app/config.py](app/config.py)—uses dotenv pattern:

- **LLM**: HuggingFace primary (DeepSeek-V3.2), OpenRouter fallback
- **Reviewer Models**: 3 independent LLM instances (can use different models)
- **Agent Timeouts**: `AGENT_TIMEOUT=60s`, `REVIEWER_TIMEOUT=60s`, `VERIFIER_TIMEOUT=60s`
- **Database Paths**: Env-configurable (PROJECT_ROOT relative)

## Testing Patterns

- **Integration tests** ([tests/integration/test_end2end.py](tests/integration/test_end2end.py)): Use FastAPI TestClient, test full workflow
- **Unit tests** ([tests/unit/test_api.py](tests/unit/test_api.py)): Test tools and API endpoints
- **Run tests**: `pytest` (requires pytest.ini config)
- **Key pattern**: Claims run asynchronously; use `time.sleep(1)` to allow processing before status checks

## Common Development Tasks

1. **Add new tool**: Create function in [app/tools/](app/tools/), wrap with `@tool` decorator in [app/tools/langchain_tools.py](app/tools/langchain_tools.py)
2. **Modify workflow**: Edit [app/graph/graph_def.py](app/graph/graph_def.py)—must update node names and edges
3. **Change agent behavior**: Update system prompt in [app/agents/prompts.py](app/agents/prompts.py)
4. **Add new node**: Implement in [app/graph/nodes/](app/graph/nodes/), add to graph, ensure state updates
5. **Test locally**: `uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`

## Critical Constraints & Gotchas

1. **State immutability**: ClaimState fields are TypedDict—always return modified state, don't mutate in-place
2. **Async context**: Workflow runs sync; use `run_claim_workflow()` with `is_background=True` for async calls
3. **Image paths**: Must exist in [data/uploads/](data/uploads/)—relative paths fail; use absolute paths
4. **Traces accumulate**: Each node appends to `state["traces"]`—important for debugging workflow execution
5. **JSON storage locks**: Simple file-based storage; no concurrency control—risk of race conditions in high-load scenarios
6. **Model fallback**: All reviewers/verifier have fallback API keys (HF → OpenRouter); check config before deployment

## File Organization

- **Core Logic**: [app/graph/](app/graph/) (workflow), [app/agents/](app/agents/) (agents), [app/tools/](app/tools/) (tools)
- **API Layer**: [app/api/](app/api/) (routers)
- **Storage**: [app/storage/](app/storage/) (JSON store, file operations)
- **Models**: [app/model/](app/model/) (damage detection, OCR)
- **Config**: [app/config.py](app/config.py), [app/logging_config.py](app/logging_config.py)

## Troubleshooting Tips

- **Agent timeouts**: Check `AGENT_TIMEOUT` and `AGENT_MAX_ITERATIONS`
- **Missing traces**: Verify nodes append to `state["traces"]` before returning
- **API 404 errors**: Confirm v1 vs v2 endpoint usage matches API_VERSION env
- **Image processing fails**: Verify image_path is absolute, file exists in data/uploads/
- **Tool not found**: Ensure tool is registered in `get_*_agent_tools()` function
