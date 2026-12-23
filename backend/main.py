"""
QuotePilot AI FastAPI application entry point.

Run locally with:
    uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.config import settings
from backend.routers import analytics, auth, catalog, dashboard, extraction, inquiries, quotations, system
from database.init_db import init_db

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database schema and optional demo workspace on startup."""
    logger.info("Starting %s (%s)...", settings.app_name, settings.app_version)
    init_db()
    logger.info("Database ready. AI mode: %s", settings.ai_mode_label)
    yield
    logger.info("Shutting down %s.", settings.app_name)


app = FastAPI(
    title=f"{settings.app_name} API",
    version=settings.app_version,
    description=(
        "REST API powering QuotePilot AI — an AI-assisted Quotation & RFP Automation "
        "platform with deterministic pricing and human-in-the-loop approval."
    ),
    lifespan=lifespan,
)

# Restrict CORS to configured origins (Streamlit local dev by default).
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    """Catch unexpected server errors without leaking stack traces to clients."""
    logger.exception("Unhandled server error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal server error occurred."},
    )


# Register Phase 1–8 routers
app.include_router(system.router)
app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(catalog.router)
app.include_router(inquiries.router)
app.include_router(extraction.router)
app.include_router(quotations.router)
app.include_router(analytics.router)


@app.get("/", tags=["Root"])
def root():
    """Simple root endpoint pointing users to API documentation."""
    return {
        "app": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "health": "/api/v1/health",
    }
