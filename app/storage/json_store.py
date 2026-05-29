"""Simple JSON file-based storage for claims, traces, and runs."""
import json
import logging
from typing import Dict, Any, Optional
from pathlib import Path
from app.config import CLAIMS_DB_PATH, TRACES_DB_PATH, RUNS_DB_PATH

logger = logging.getLogger(__name__)


def initialize_databases():
    """Initialize JSON database files if they don't exist."""
    for db_path in [CLAIMS_DB_PATH, TRACES_DB_PATH, RUNS_DB_PATH]:
        if not db_path.exists():
            db_path.write_text("{}")
            logger.info(f"Initialized database: {db_path}")


def _read_json(file_path: Path) -> Dict:
    """Read JSON file."""
    try:
        if file_path.exists():
            return json.loads(file_path.read_text())
        return {}
    except Exception as e:
        logger.error(f"Error reading {file_path}: {e}")
        return {}


def _write_json(file_path: Path, data: Dict):
    """Write JSON file."""
    try:
        file_path.write_text(json.dumps(data, indent=2))
    except Exception as e:
        logger.error(f"Error writing {file_path}: {e}")
        raise


# Claims operations
def save_claim(claim_id: str, claim_data: Dict[str, Any]):
    """Save or update a claim."""
    claims = _read_json(CLAIMS_DB_PATH)
    claims[claim_id] = claim_data
    _write_json(CLAIMS_DB_PATH, claims)
    logger.info(f"Saved claim: {claim_id}")


def get_claim(claim_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve a claim by ID."""
    claims = _read_json(CLAIMS_DB_PATH)
    return claims.get(claim_id)


def get_all_claims() -> Dict[str, Any]:
    """Get all claims."""
    return _read_json(CLAIMS_DB_PATH)


# Trace operations
def save_trace(claim_id: str, trace_data: Dict[str, Any]):
    """Save execution trace for a claim."""
    traces = _read_json(TRACES_DB_PATH)
    traces[claim_id] = trace_data
    _write_json(TRACES_DB_PATH, traces)
    logger.info(f"Saved trace: {claim_id}")


def get_trace(claim_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve execution trace for a claim."""
    traces = _read_json(TRACES_DB_PATH)
    return traces.get(claim_id)


def get_all_traces() -> Dict[str, Any]:
    """Get all traces."""
    return _read_json(TRACES_DB_PATH)


# Run operations
def save_run(run_id: str, run_data: Dict[str, Any]):
    """Save workflow run metadata."""
    runs = _read_json(RUNS_DB_PATH)
    runs[run_id] = run_data
    _write_json(RUNS_DB_PATH, runs)
    logger.info(f"Saved run: {run_id}")


def get_run(run_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve workflow run metadata."""
    runs = _read_json(RUNS_DB_PATH)
    return runs.get(run_id)
