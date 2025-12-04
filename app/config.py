"""Configuration management using environment variables."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent

# LLM Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.0"))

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

# Ensure directories exist
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
CLAIMS_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
