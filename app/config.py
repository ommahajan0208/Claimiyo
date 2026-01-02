"""Configuration management using environment variables."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent

# LLM Configuration
# OpenRouter (Primary)
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
# Google Gemini (Fallback)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
# OpenAI (optional)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
# Model configuration
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek/deepseek-v3.2")  # Default: OpenRouter model
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openrouter").lower()  # "openrouter", "gemini", or "openai"
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.0"))
LLM_REASONING_ENABLED = os.getenv("LLM_REASONING_ENABLED", "true").lower() == "true"  # Enable reasoning for OpenRouter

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
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Agent execution settings
AGENT_MAX_ITERATIONS = int(os.getenv("AGENT_MAX_ITERATIONS", "15"))
AGENT_MAX_EXECUTION_TIME = int(os.getenv("AGENT_MAX_EXECUTION_TIME", "300"))  # seconds
AGENT_MAX_TOKENS = int(os.getenv("AGENT_MAX_TOKENS", "2000"))
AGENT_TIMEOUT = int(os.getenv("AGENT_TIMEOUT", "60"))  # seconds
AGENT_VERBOSE = os.getenv("AGENT_VERBOSE", "true").lower() == "true"

# Error logging settings
LOG_ERRORS_TO_FILE = os.getenv("LOG_ERRORS_TO_FILE", "false").lower() == "true"
ERROR_LOG_PATH = PROJECT_ROOT / os.getenv("ERROR_LOG_PATH", "data/logs/errors.log")

# Ensure directories exist
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
CLAIMS_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
if LOG_ERRORS_TO_FILE:
    ERROR_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
