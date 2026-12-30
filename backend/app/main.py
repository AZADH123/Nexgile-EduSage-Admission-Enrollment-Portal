"""Nexgile-EduSage FastAPI Application Entrypoint (Cloud/EKS Ready)."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse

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
from app.core.database import check_database_health
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.core.metrics import PrometheusMetricsMiddleware, render_prometheus_metrics
from app.core.secrets import hydrate_secrets_from_aws
import app.models  # noqa: F401

configure_logging(debug=settings.debug)
logger = logging.getLogger(__name__)
_STARTUP_COMPLETE = False


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Startup & shutdown lifecycle hook with optional AWS Secrets Manager hydration."""
    global _STARTUP_COMPLETE
    hydrate_secrets_from_aws()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    logger.info("Starting %s v%s (env=%s)", settings.app_name, settings.version, settings.app_env)
    logger.info(
        "Database=%s | Storage=%s | AI=%s | OCR=%s | Redis=%s",
        "sqlite" if settings.is_sqlite else "postgresql+psycopg",
        settings.storage_provider,
        settings.ai_provider,
        settings.ocr_provider,
        settings.redis_enabled,
    )
    _STARTUP_COMPLETE = True
    yield
    _STARTUP_COMPLETE = False
    logger.info("Gracefully shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.version,
        description=(
            "Enterprise AI-Powered Admission & Enrollment Management Portal API. "
            "Supports PostgreSQL 16+ with pgvector, Amazon S3, AWS Bedrock, Redis, "
            "Prometheus metrics, and Amazon EKS deployment."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    if settings.prometheus_enabled:
        app.add_middleware(PrometheusMetricsMiddleware)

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

    @app.get("/health/live", tags=["System"])
    def liveness_probe() -> dict:
        """Kubernetes liveness probe."""
        return {"status": "alive", "version": settings.version}

    @app.get("/health/startup", tags=["System"])
    def startup_probe(response: Response) -> dict:
        """Kubernetes startup probe."""
        if not _STARTUP_COMPLETE:
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
            return {"status": "starting"}
        return {"status": "started", "version": settings.version}

    @app.get("/health/ready", tags=["System"])
    @app.get("/health", tags=["System"])
    @app.get(f"{prefix}/health", tags=["System"])
    def readiness_probe(response: Response) -> dict:
        """Readiness probe verifying database connectivity and pgvector status."""
        db_info = check_database_health()
        db_ok = db_info["connected"]
        if not db_ok:
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {
            "status": "healthy" if db_ok else "degraded",
            "service": settings.app_name,
            "version": settings.version,
            "environment": settings.app_env,
            "database": "connected" if db_ok else "unreachable",
            "db_dialect": db_info["dialect"],
            "pgvector": db_info["pgvector"],
            "storage_provider": settings.storage_provider,
            "ai_provider": settings.ai_provider,
            "ocr_provider": settings.ocr_provider,
        }

    @app.get("/metrics", response_class=PlainTextResponse, tags=["Observability"])
    def prometheus_metrics() -> str:
        """Prometheus exposition endpoint scraped by monitoring stack."""
        return render_prometheus_metrics()

    @app.get("/", tags=["System"])
    def root() -> dict:
        return {
            "service": settings.app_name,
            "version": settings.version,
            "docs": "/docs",
            "redoc": "/redoc",
            "openapi": "/openapi.json",
            "metrics": "/metrics",
            "api_prefix": prefix,
        }

    return app


app = create_app()
