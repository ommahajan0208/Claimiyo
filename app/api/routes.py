"""API routes registration."""
from fastapi import FastAPI
from app.api.v1 import claims, agents
from app.api import v2

def register_routes(app: FastAPI):
    """Register all API routes with version prefix."""
    # Always register versioned routes on fixed, explicit prefixes.
    # Using a configurable prefix for v1 can collide with v2 when API_VERSION=v2.
    prefix_v1 = "/api/v1"
    app.include_router(claims.router, prefix=prefix_v1, tags=["claims"])
    app.include_router(agents.router, prefix=prefix_v1, tags=["agents"])
    
    # Register v2 routes (multi-file support)
    prefix_v2 = "/api/v2"
    app.include_router(v2.claims.router, prefix=prefix_v2, tags=["claims-v2"])
    app.include_router(v2.agents.router, prefix=prefix_v2, tags=["agents-v2"])

