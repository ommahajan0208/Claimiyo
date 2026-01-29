# Architecture Documentation

## System Overview

This system is an **AI-powered insurance claims processing backend** that combines:
- **FastAPI** for the REST API layer with automatic OpenAPI documentation
- **LangGraph** for deterministic workflow orchestration with state management
- **LangChain** for ReAct agent execution with tool integration
- **Multi-LLM validation** for consensus-based decision making with fraud resistance

The architecture follows a **layered, modular design** with clear separation of concerns, enabling extensibility and testability.

## Component Layers

### 1. API Layer (`app/api/`)
- Handles HTTP requests/responses
- Validates input data
- Routes to appropriate services
- Versioned endpoints (v1)

### 2. Core Layer (`app/core/`)
- **Runner**: Executes LangGraph workflows
- **Task Manager**: Manages claim lifecycle and persistence

### 3. Storage Layer (`app/storage/`)
- **JSON Store**: File-based storage for claims, traces, and runs
- **File Store**: Manages uploaded images and documents

### 4. Graph Layer (`app/graph/`)
- **State Schema**: Defines workflow state structure
- **Graph Definition**: Defines node connections and flow
- **Nodes**: Individual processing steps

### 5. Agent Layer (`app/agents/`)
- **Car Agent**: Specialized for vehicle damage claims
- **Health Agent**: Specialized for medical claims
- Both use ReAct pattern with tool access

### 6. Tools Layer (`app/tools/`)
Domain-specific tools available to agents:
- Damage classifier
- OCR extraction
- Policy lookup
- Cost estimation
- Fraud detection
- Medical code extraction

## Workflow Flow

The system implements a **5-stage LangGraph StateGraph** that processes claims through sequential nodes:

```
┌─────────────────────┐
│  Claim Submission   │  ← FastAPI endpoint (v1 or v2)
│   (Background Task) │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│   Planner Node      │  ← Routes to car_agent or health_agent
│  (claim_type        │     based on claim_type field
│   routing)          │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│   Executor Node     │  ← Runs ReAct agent with domain tools
### ClaimState TypedDict Schema

Each claim has a `ClaimState` (TypedDict) that flows immutably through the workflow:

**Claim Identification**:
- `claim_id`: Unique ID in format `CLM-YYYYMMDD-{8-char-UUID}`
- `run_id`: Workflow execution ID in format `run_{UUID}`

**Claim Data**:
- `claim_type`: "car" or "health"
- `policy_number`: Insurance policy identifier
- `description`: Incident/treatment description
- `claim_data`: Dictionary with additional claim-specific data

**File Uploads** (v2 API):
- `image_path`: Legacy single image path (v1 compatibility)
- `damage_images`: List of car damage photo paths
- `document_images`: List of PDF-derived JPEG paths (medical records, prescriptions)

### ReAct Pattern Implementation

Both `car_agent` and `health_agent` follow the **ReAct (Reasoning + Acting)** pattern using LangChain's `create_react_agent`:

**Execution Loop**:
1. **Observe**: Receive claim state with policy number, description, images, claim data
2. **Think**: LLM reasons about next action using system prompt and available tools
3. **Act**: Execute selected tool (e.g., classify_damage, extract_text, get_policy_info)
4. **Observe**: Receive tool results as observations
### LangChain Tool System

Tools are registered with agents using LangChain's `@tool` decorator pattern. Each tool:
- **Has a clear description** for the LLM (used in ReAct reasoning)
- **Validates inputs** with Pydantic or manual checks
- **Returns structured outputs** (typically JSON-serializable dictionaries)
- **Logs usage** for traceability in intermediate steps

### Availabfollows a **plugin-based architecture** for easy extension:

### Adding New Claim Types

1. **Create new agent** in `app/agents/`:
   - Implement `run_<type>_agent(state: ClaimState)` function
   - Define system prompt in `app/agents/prompts.py`
   - Use `create_react_agent_executor` with domain-specific tools

2. **Create domain tools** in `app/tools/`:
   - Implement tools using `@tool` decorator
   - Register in `langchain_tools.py` with `get_<type>_agent_tools()`

3. **Update planner node** in `app/graph/nodes/planner_node.py`:
   - Add routing logic for new claim type
   - Set `state["selected_agent"]` to new agent name

4. **Update executor node** in `app/graph/nodes/executor_node.py`:
   - Add conditional execution for new agent

5. **Add sample payloads** in `samples/sample_<type>_claim.json`

### Adding New Capabilities

1. **Implement tool** in `app/tools/<tool_name>.py`
2. **Register tool** in `app/tools/langchain_tools.py`
3. **Add to agent tools list** in relevant `get_*_agent_tools()` function
4. **Update agent prompt** to mention new capability

### Integrating Real ML Models

Replace stub implementations in `app/tools/`:
- **Damage classifier**: Integrate YOLO, ResNet, or cloud vision APIs
- **OCR**: Use Tesseract, Azure Computer Vision, or Google Cloud Vision
- **Fraud detection**: Train custom ML model or use anomaly detection services
- **Medical code extraction**: Use NER models (spaCy, Hugging Face transformers)
- **AI image detection**: Integrate deepfake detection models

### Multi-Provider LLM Support

Already implemented with fallback logic:
- Primary: HuggingFace Inference API (meta-llama/Llama-3.3-70B-Instruct)
- Fallback: OpenRouter (supports OpenAI, Anthropic, Google models)
- Configurable per reviewer and verifier
1. `classify_damage_from_image`: Analyzes damage severity, types, location, confidence
2. `extract_text_from_image`: OCR extraction from photos (license plates, VINs, documents)
3. `detect_ai_generated_image`: Detects synthetic/AI-generated images for fraud prevention
4. `get_policy_information`: Retrieves policy details (coverage limits, deductibles, status)
5. `estimate_repair_cost`: Estimates repair costs based on damage type and severity
6. `check_fraud_indicators`: Analyzes claim for fraud patterns (duplicate, exaggerated, suspicious)

**Health Agent Tools** (`get_health_agent_tools()`):
1. `extract_medical_codes`: Extracts and validates ICD-10 and CPT codes from documents
2. `extract_text_from_image`: OCR extraction from medical documents, prescriptions
3. `detect_ai_generated_image`: Detects synthetic medical documents
4. `get_policy_information`: Retrieves health policy coverage details
5. `estimate_repair_cost`: Estimates approved amount based on procedure codes
6. `check_fraud_indicators`: Analyzes for duplicate services, unusual patterns

### Tool Implementation Pattern

```python
from langchain.tools import tool

@tool
def tool_name(param: str) -> dict:
    \"\"\"Tool description shown to LLM for decision making.\"\"\"
    # Input validation
    # Business logic
    # Return structured output
    return {\"key\": \"value\"}
```ministic decisions)
- **Max Iterations**: 15 (configurable via `AGENT_MAX_ITERATIONS`)
- **Max Execution Time**: 300 seconds (configurable via `AGENT_MAX_EXECUTION_TIME`)
- **Max Tokens**: Configurable via `AGENT_MAX_TOKENS`
- **Timeout**: 60 seconds per LLM call (configurable via `AGENT_TIMEOUT`)
- **Verbose**: Configurable logging of intermediate steps
- **Parsing Error Handling**: Enabled to handle malformed LLM outputs

**Decision Criteria**:

*Car Agent*:
- Damage severity assessment (minor/moderate/severe/total)
- Policy coverage validation
- Repair cost estimation
- Fraud pattern detection (duplicate claims, exaggerated damage, AI-generated images)

*Health Agent*:
- Medical code validation (ICD-10, CPT codes)
- Treatment medical necessity
- Policy coverage limits
- Reasonable cost assessment
- Fraud pattern detection (duplicate services, AI-generated documents)t" or "health_agent"
- `agent_output`: Full agent response dictionary
- `agent_reasoning`: Textual explanation
- `estimated_amount`: Estimated/approved amount (float)
- `intermediate_steps`: List of ReAct execution steps with tool calls

**Verification Results**:
- `verification_result`: Dictionary with fraud check results
- `fraud_indicators`: List of detected fraud patterns
- `coverage_valid`: Boolean indicating policy coverage validity

**Output Validation Layer**:
- `reviewer_1_output`: First reviewer's judgment
- `reviewer_2_output`: Second reviewer's judgment
- `reviewer_3_output`: Third reviewer's judgment
- `verifier_output`: Verifier aggregation result
- `final_judgment`: "agree" or "disagree"

**Final Decision**:
- `final_decision`: "approved", "rejected", "needs_review"
- `approved_amount`: Final approved amount (0.0 if rejected)
- `reasoning`: Complete decision rationale

**Traceability**:
- `traces`: List of trace entries from each node (timestamp, action, metadata)   intermediate_steps
           ▼
┌─────────────────────┐
│   Verifier Node     │  ← Fraud detection & coverage validation
│  (Fraud + Policy    │     - Checks fraud_score & indicators
│   Validation)       │     - Validates policy limits
│                     │     - Verifies coverage eligibility
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ Output Validation   │  ← 3-Reviewer + Verifier consensus
│  Node               │     - 3 independent LLM reviewers
│  (Multi-LLM         │     - 1 verifier LLM aggregates feedback
│   Consensus)        │     - Final judgment: agree/disagree
│                     │     - Maps to: Approved/Rejected
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│       END           │  ← Final state with decision
│  (Final Decision)   │     - final_decision: approved/rejected
│                     │     - approved_amount: float
│                     │     - reasoning: str
└─────────────────────┘     - status: completed
```

**State Immutability**: Each node receives `ClaimState` TypedDict and returns modified state. State flows through all nodes and is persisted to JSON after completion.

## State Management

Each claim has a `ClaimState` that flows through the workflow:
- Claim metadata (ID, type, submission time)
- Uploaded file paths
- Agent outputs and reasoning
- Verification results
- Final decision and amount

## Data Persistence

### JSON Databases
- `claims.json`: Final claim decisions
- `traces.json`: Node-by-node execution logs
- `runs.json`: Workflow run metadata

### File Storage
- `data/uploads/`: Uploaded images organized by claim ID

## Agent Design

Both agents follow the ReAct (Reasoning + Acting) pattern:
1. Observe current state
2. Think about what to do
3. Act using available tools
4. Observe results
5. Repeat until task complete

## Tool Integration

Tools are registered with agents using LangChain's tool decorator pattern. Each tool:
- Has a clear description for the LLM
- Validates inputs
- Returns structured outputs
- Logs usage for traceability

## Extensibility

The system is designed to be extended:
- Add new claim types by creating new agents
- Add new capabilities by implementing new tools
- Modify workflow by adjusting graph definition
- Integrate real databases by swapping storage layer
