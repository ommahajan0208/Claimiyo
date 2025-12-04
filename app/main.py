"""FastAPI application entry point."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import register_routes
from app.logging_config import setup_logging
from app.storage.json_store import initialize_databases

# Setup logging
setup_logging()

# Create FastAPI app
app = FastAPI(
    title="Insurance Claims Processing API",
    description="AI-powered insurance claims assessment using LangGraph and LangChain",
    version="1.0.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize databases on startup
@app.on_event("startup")
async def startup_event():
    """Initialize storage on application startup."""
    initialize_databases()

# Register API routes
register_routes(app)

@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Insurance Claims Processing API",
        "version": "1.0.0",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}
