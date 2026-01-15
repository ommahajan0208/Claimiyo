"""API routes registration."""
from fastapi import FastAPI
from app.api.v1 import claims, agents
from app.api import v2
from app.config import API_VERSION

def register_routes(app: FastAPI):
    """Register all API routes with version prefix."""
    # Register v1 routes
    prefix_v1 = f"/api/{API_VERSION}"
    app.include_router(claims.router, prefix=prefix_v1, tags=["claims"])
    app.include_router(agents.router, prefix=prefix_v1, tags=["agents"])
    
    # Register v2 routes (multi-file support)
    prefix_v2 = "/api/v2"
    app.include_router(v2.claims.router, prefix=prefix_v2, tags=["claims-v2"])
    app.include_router(v2.agents.router, prefix=prefix_v2, tags=["agents-v2"])

