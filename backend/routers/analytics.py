"""Analytics and live evaluation endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.deps import get_current_user
from database.session import get_db
from models.orm import User
from models.schemas import AnalyticsOverviewResponse
from services.analytics_service import get_analytics_overview

router = APIRouter(prefix="/api/v1/analytics", tags=["Analytics"])


@router.get("/overview", response_model=AnalyticsOverviewResponse)
def analytics_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalyticsOverviewResponse:
    """Return commercial analytics, product demand, and live evaluation metrics."""
    return get_analytics_overview(db, current_user.company_id)
