# Architecture Documentation

## System Overview

This system combines FastAPI for the REST API layer with LangGraph for workflow orchestration and LangChain for agent execution.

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

```
Claim Submission
    ↓
[Ingest Node]
    ↓
[Planner Node] → Determines agent type
    ↓
[Executor Node] → Runs agent with tools
    ↓
[Verifier Node] → Checks fraud & coverage
    ↓
[Decision Node] → Approve/Reject
    ↓
Response
```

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
