"""FastAPI application entry point."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import register_routes
from app.logging_config import setup_logging
from app.storage.json_store import initialize_databases

# Setup logging
setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan event handler for startup and shutdown."""
    # Startup
    initialize_databases()
    yield
    # Shutdown (if needed in future)
    pass


# Create FastAPI app
app = FastAPI(
    title="Insurance Claims Processing API",
    description="AI-powered insurance claims assessment using LangGraph and LangChain",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins--Allow requests from any domain (any website)
    allow_credentials=True,  # Allow cookies, authentication headers, tokens, etc
    allow_methods=["*"],  # Allows ALL HTTP methods from the browser
    allow_headers=["*"],   # Allow any custom header sent by the frontend
)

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
