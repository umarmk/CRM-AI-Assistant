from __future__ import annotations

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from backend.api.routes.health import router as health_router
from backend.api.routes.opportunities import router as opportunities_router
from backend.api.routes.workflows import router as workflows_router
from backend.core.config import Settings, expand_frontend_origins, get_settings
from backend.core.container import AppContainer
from backend.core.logging import configure_logging
from backend.db.seed import seed_demo_data
from backend.db.session import build_engine, build_session_factory, init_db
from backend.services.hubspot_export import HubSpotExportService
from backend.services.rate_limit import SimpleRateLimiter
from backend.workflows.graph import WorkflowRunner


# Wire the FastAPI app, storage, workflow runner, and security middleware together.
def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings)

    engine = build_engine(settings.database_url, echo=settings.database_echo)
    session_factory = build_session_factory(engine)
    init_db(engine)
    with session_factory() as session:
        seed_demo_data(session)

    app = FastAPI(
        title=settings.app_name,
        debug=settings.debug,
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url="/redoc" if settings.docs_enabled else None,
        openapi_url="/openapi.json" if settings.docs_enabled else None,
    )
    app.state.container = AppContainer(
        settings=settings,
        session_factory=session_factory,
        workflow_runner=WorkflowRunner(settings, session_factory),
        hubspot_export_service=HubSpotExportService(settings, session_factory),
        rate_limiter=SimpleRateLimiter(limit=settings.workflow_write_limit_per_minute),
    )

    frontend_origins = expand_frontend_origins(settings.frontend_origins, app_env=settings.app_env)

    if frontend_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=frontend_origins,
            allow_credentials=False,
            allow_methods=["GET", "POST"],
            allow_headers=["Authorization", "Content-Type"],
        )

    if settings.trusted_hosts and settings.trusted_hosts != ["*"]:
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.trusted_hosts)

    # Apply a small set of baseline security headers to every response.
    @app.middleware("http")
    async def add_security_headers(request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        response.headers.setdefault("Cross-Origin-Resource-Policy", "same-site")
        return response

    app.include_router(health_router)
    app.include_router(opportunities_router)
    app.include_router(workflows_router)
    return app


# Local entry point for running the API with uvicorn during development.
def main() -> None:
    settings = get_settings()
    uvicorn.run(
        "backend.main:create_app",
        factory=True,
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
