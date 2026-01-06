"""Logging configuration for the application."""
import logging
import sys
from pathlib import Path
from app.config import LOG_LEVEL, LOG_ERRORS_TO_FILE, ERROR_LOG_PATH

def setup_logging():
    """Configure logging for the entire application."""
    log_level = getattr(logging, LOG_LEVEL.upper(), logging.INFO)
    
    # Create handlers
    handlers = [logging.StreamHandler(sys.stdout)]
    
    # Add file handler for errors if enabled
    if LOG_ERRORS_TO_FILE:
        error_log_path = Path(ERROR_LOG_PATH)
        error_log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # File handler for errors and above
        file_handler = logging.FileHandler(error_log_path)
        file_handler.setLevel(logging.ERROR)
        file_handler.setFormatter(
            logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(pathname)s:%(lineno)d - %(message)s"
            )
        )
        handlers.append(file_handler)
    
    # Configure root logger
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(pathname)s:%(lineno)d - %(message)s",
        handlers=handlers
    )
    
    # Set specific log levels for noisy libraries
    logging.getLogger("uvicorn").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("langchain").setLevel(logging.WARNING)
    logging.getLogger("langchain_core").setLevel(logging.WARNING)
