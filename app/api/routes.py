"""API routes registration."""
from fastapi import FastAPI
from app.api.v1 import claims, agents
from app.config import API_VERSION

def register_routes(app: FastAPI):
    """Register all API routes with version prefix."""
    prefix = f"/api/{API_VERSION}"
    
    # Register v1 routes
    app.include_router(claims.router, prefix=prefix, tags=["claims"])
    app.include_router(agents.router, prefix=prefix, tags=["agents"])
