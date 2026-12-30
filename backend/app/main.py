"""Nexgile-EduSage FastAPI Application Entrypoint."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.routes import (
    admissions,
    analytics,
    applications,
    appointments,
    auth,
    chat,
    communications,
    documents,
    enrollments,
    events,
    financial_aid,
    institutions,
    leads,
    notifications,
    programs,
    reviews,
    scholarships,
    students,
    users,
)
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
import app.models  # noqa: F401

configure_logging(debug=settings.debug)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Startup & shutdown lifecycle hook."""
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    logger.info("Starting %s v%s (%s)", settings.app_name, settings.version, settings.app_env)
    logger.info("Database backend: %s", "SQLite" if settings.is_sqlite else "PostgreSQL/External")
    logger.info("AI provider mode: %s | OCR provider: %s", settings.ai_provider, settings.ocr_provider)
    yield
    logger.info("Shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.version,
        description=(
            "Enterprise AI-Powered Admission & Enrollment Management Portal API. "
            "Centralizes student recruitment, applications, document verification, academic review, "
            "human-approved decisions, CRM, events, financial aid, analytics, and RAG-powered assistance."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    prefix = settings.api_v1_prefix
    for router_module in (
        auth,
        users,
        students,
        institutions,
        programs,
        applications,
        documents,
        reviews,
        admissions,
        enrollments,
        leads,
        communications,
        appointments,
        events,
        scholarships,
        financial_aid,
        analytics,
        chat,
        notifications,
    ):
        app.include_router(router_module.router, prefix=prefix)

    @app.get("/health", tags=["System"])
    @app.get(f"{prefix}/health", tags=["System"])
    def health_check() -> dict:
        """Liveness & database connectivity health check."""
        db_ok = False
        try:
            with SessionLocal() as db:
                db.execute(text("SELECT 1"))
                db_ok = True
        except Exception as exc:
            logger.error("Health check DB error: %s", exc)
        return {
            "status": "healthy" if db_ok else "degraded",
            "service": settings.app_name,
            "version": settings.version,
            "database": "connected" if db_ok else "unreachable",
            "ai_provider": settings.ai_provider,
            "ocr_provider": settings.ocr_provider,
        }

    @app.get("/", tags=["System"])
    def root() -> dict:
        return {
            "service": settings.app_name,
            "version": settings.version,
            "docs": "/docs",
            "redoc": "/redoc",
            "openapi": "/openapi.json",
            "api_prefix": prefix,
        }

    return app


app = create_app()
