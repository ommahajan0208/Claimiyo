"""Configuration management using environment variables."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent

# LLM Configuration
# HuggingFace (Primary)
HUGGINGFACE_API_KEY = os.getenv("HUGGINGFACE_API_KEY", "")
# OpenRouter (Fallback)
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
# Ollama (Local)
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3:latest")

# Model configuration - Optimized for ReAct agents and medical data extraction
LLM_MODEL = os.getenv("LLM_MODEL", "openai/gpt-4o-mini")  # Fast, instruction-following model for ReAct agents
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openrouter").lower()  # "huggingface", "openrouter", or "ollama"
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.0"))

# Output Validation Layer Configuration
# Reviewer Models - Diverse instruction-following models for consensus
REVIEWER_1_MODEL = os.getenv("REVIEWER_1_MODEL", "openai/gpt-4o-mini")
REVIEWER_2_MODEL = os.getenv("REVIEWER_2_MODEL", "mistralai/mistral-7b-instruct")
REVIEWER_3_MODEL = os.getenv("REVIEWER_3_MODEL", "anthropic/claude-3-haiku")

# Reviewer API Keys (defaults to main HUGGINGFACE_API_KEY if not set, falls back to OpenRouter if HF fails)
REVIEWER_1_API_KEY = os.getenv("REVIEWER_1_API_KEY", HUGGINGFACE_API_KEY)
REVIEWER_1_FALLBACK_API_KEY = os.getenv("REVIEWER_1_FALLBACK_API_KEY", OPENROUTER_API_KEY)
REVIEWER_2_API_KEY = os.getenv("REVIEWER_2_API_KEY", HUGGINGFACE_API_KEY)
REVIEWER_2_FALLBACK_API_KEY = os.getenv("REVIEWER_2_FALLBACK_API_KEY", OPENROUTER_API_KEY)
REVIEWER_3_API_KEY = os.getenv("REVIEWER_3_API_KEY", HUGGINGFACE_API_KEY)
REVIEWER_3_FALLBACK_API_KEY = os.getenv("REVIEWER_3_FALLBACK_API_KEY", OPENROUTER_API_KEY)

# Verifier Configuration - Optimized for fraud detection and medical analysis
VERIFIER_MODEL = os.getenv("VERIFIER_MODEL", "openai/gpt-4o-mini")
VERIFIER_API_KEY = os.getenv("VERIFIER_API_KEY", OPENROUTER_API_KEY)
VERIFIER_FALLBACK_API_KEY = os.getenv("VERIFIER_FALLBACK_API_KEY", HUGGINGFACE_API_KEY)

# Reviewer/Verifier Timeouts
REVIEWER_TIMEOUT = int(os.getenv("REVIEWER_TIMEOUT", "60"))  # seconds
VERIFIER_TIMEOUT = int(os.getenv("VERIFIER_TIMEOUT", "60"))  # seconds

# Database paths
CLAIMS_DB_PATH = PROJECT_ROOT / os.getenv("CLAIMS_DB_PATH", "data/db/claims.json")
TRACES_DB_PATH = PROJECT_ROOT / os.getenv("TRACES_DB_PATH", "data/db/traces.json")
RUNS_DB_PATH = PROJECT_ROOT / os.getenv("RUNS_DB_PATH", "data/db/runs.json")

# Upload settings
UPLOAD_DIR = PROJECT_ROOT / os.getenv("UPLOAD_DIR", "data/uploads")
MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
MAX_UPLOAD_SIZE_BYTES = MAX_UPLOAD_SIZE_MB * 1024 * 1024

# API settings
API_VERSION = os.getenv("API_VERSION", "v1")

# Agent execution settings
AGENT_MAX_ITERATIONS = int(os.getenv("AGENT_MAX_ITERATIONS", "15"))
AGENT_MAX_EXECUTION_TIME = int(os.getenv("AGENT_MAX_EXECUTION_TIME", "300"))  # seconds
AGENT_MAX_TOKENS = int(os.getenv("AGENT_MAX_TOKENS", "2000"))
AGENT_TIMEOUT = int(os.getenv("AGENT_TIMEOUT", "60"))  # seconds
AGENT_VERBOSE = os.getenv("AGENT_VERBOSE", "true").lower() == "true"

# Error logging settings
LOG_ERRORS_TO_FILE = os.getenv("LOG_ERRORS_TO_FILE", "false").lower() == "true"
ERROR_LOG_PATH = PROJECT_ROOT / os.getenv("ERROR_LOG_PATH", "data/logs/errors.log")
if LOG_ERRORS_TO_FILE:
    ERROR_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Ensure directories exist
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
CLAIMS_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
