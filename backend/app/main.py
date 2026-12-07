"""FastAPI app factory: CORS, request ids, error handlers and every module router."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.advisor.router import router as advisor_router
from app.agents.router import router as agents_router
from app.ai_gateway.router import router as ai_gateway_router
from app.claims.router import router as claims_router
from app.config import get_settings
from app.identity.router import router as identity_router
from app.knowledge.router import router as knowledge_router
from app.platform.router import router as platform_router
from app.policy.router import router as policy_router
from app.pricing.router import router as pricing_router
from app.proposal.router import router as proposal_router
from app.shared.errors import register_error_handlers, request_id_middleware

ROUTERS = [
    platform_router,
    identity_router,
    pricing_router,
    ai_gateway_router,
    proposal_router,
    policy_router,
    advisor_router,
    claims_router,
    knowledge_router,
    agents_router,
]


# Build the app; tests and uvicorn both call this.
def create_app() -> FastAPI:
    """Create the FastAPI application with every router under /api."""
    app = FastAPI(title="SecureShield API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_settings().cors_origins.split(","),
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.middleware("http")(request_id_middleware)
    register_error_handlers(app)
    for router in ROUTERS:
        app.include_router(router, prefix="/api")
    return app


app = create_app()
