"""System health and roadmap endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.config import settings
from database.session import get_db
from models.schemas import HealthResponse, RoadmapPhase, RoadmapResponse

router = APIRouter(prefix="/api/v1", tags=["System"])


@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    """Check API health, database connectivity, and safe AI mode status.

    Never exposes API keys, secret keys, or database credentials.
    """
    db_connected = False
    dialect = "unknown"
    try:
        db.execute(text("SELECT 1"))
        db_connected = True
        dialect = db.bind.dialect.name if db.bind is not None else "unknown"
    except Exception:
        db_connected = False

    return HealthResponse(
        status="ok" if db_connected else "degraded",
        app_name=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        database_connected=db_connected,
        database_dialect=dialect,
        ai_mode=settings.ai_mode_label,
        llm_configured=settings.is_llm_configured,
        demo_mode_enabled=settings.enable_demo_mode,
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/system/roadmap", response_model=RoadmapResponse)
def get_roadmap() -> RoadmapResponse:
    """Return the transparent implementation status across Phases 1–8."""
    phases = [
        RoadmapPhase(
            phase=1,
            title="Foundation, Database & Dashboard",
            status="completed",
            description="Project structure, 10-table SQLAlchemy schema, FastAPI REST API, authentication, audit logs, and enterprise Streamlit dashboard.",
        ),
        RoadmapPhase(
            phase=2,
            title="Product Catalog & Fictional Demo Data",
            status="completed",
            description="Full CRUD product catalog, CSV import/export, 30 fictional electrical/MEP products, sample customers, and sample inquiries.",
        ),
        RoadmapPhase(
            phase=3,
            title="Inquiry Upload & Document Processing",
            status="completed",
            description="Validated PDF, DOCX, XLSX, and TXT parsing plus manual inquiry input with file-size and safety checks.",
        ),
        RoadmapPhase(
            phase=4,
            title="AI Requirement Extraction & Product Matching",
            status="completed",
            description="Structured extraction (LLM or demo rule-based mode), fuzzy catalog matching, confidence scoring, alternatives, and review flags.",
        ),
        RoadmapPhase(
            phase=5,
            title="Deterministic Pricing Engine",
            status="completed",
            description="Exact Decimal calculation of quantity x unit price, discounts, GST, additional charges, and validation checks.",
        ),
        RoadmapPhase(
            phase=6,
            title="Professional Quotation PDF Generator",
            status="completed",
            description="ReportLab PDF output with company details, customer info, quotation numbering, itemized taxes, and terms.",
        ),
        RoadmapPhase(
            phase=7,
            title="Human Approval Workflow & History",
            status="completed",
            description="Pending review queue, editing, approve/reject with reviewer timestamps, version tracking, search, and audit trail.",
        ),
        RoadmapPhase(
            phase=8,
            title="Analytics, Evaluation & Deployment Prep",
            status="completed",
            description="Trend analytics, accuracy & correction-rate evaluation, comprehensive tests, and PostgreSQL migration readiness.",
        ),
    ]
    return RoadmapResponse(current_phase=8, phases=phases)
