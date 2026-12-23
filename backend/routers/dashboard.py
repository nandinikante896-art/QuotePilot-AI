"""Dashboard and audit activity endpoints."""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from backend.deps import get_current_user
from database.session import get_db
from models.orm import AuditLog, User
from models.schemas import AuditLogOut, DashboardSummaryResponse
from services.dashboard_service import get_dashboard_summary

router = APIRouter(prefix="/api/v1/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummaryResponse)
def dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardSummaryResponse:
    """Return live KPIs, chart series, table counts, and recent activity."""
    return get_dashboard_summary(db=db, company_id=current_user.company_id)


@router.get("/activity", response_model=List[AuditLogOut])
def dashboard_activity(
    limit: int = Query(default=25, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[AuditLogOut]:
    """Return recent audit log entries for the authenticated user's company."""
    logs = (
        db.query(AuditLog)
        .options(joinedload(AuditLog.user))
        .filter(AuditLog.company_id == current_user.company_id)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        AuditLogOut(
            id=log.id,
            action=log.action,
            entity_type=log.entity_type,
            entity_id=log.entity_id,
            details=log.details,
            actor_name=log.user.full_name if log.user else "System",
            created_at=log.created_at,
        )
        for log in logs
    ]
