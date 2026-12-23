"""Dashboard aggregation service backed strictly by live database records."""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from typing import Dict, List

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from models import orm
from models.schemas import AuditLogOut, DashboardSummaryResponse, MonthlyVolumePoint


def get_dashboard_summary(db: Session, company_id: int) -> DashboardSummaryResponse:
    """Compute real-time dashboard KPIs and charts for a company.

    Never fabricates numbers: when tables are empty, counts are 0 and
    avg_processing_time_seconds is None.
    """
    company = db.query(orm.Company).filter(orm.Company.id == company_id).first()
    currency = company.default_currency if company else "INR"

    quotations = (
        db.query(orm.Quotation)
        .filter(orm.Quotation.company_id == company_id)
        .all()
    )

    status_counts: Dict[str, int] = {
        "draft": 0,
        "pending_approval": 0,
        "approved": 0,
        "rejected": 0,
        "revised": 0,
    }
    estimated_value = Decimal("0.00")
    monthly_buckets: Dict[str, Dict[str, object]] = defaultdict(
        lambda: {"count": 0, "total_value": Decimal("0.00")}
    )

    for quote in quotations:
        status_counts[quote.status] = status_counts.get(quote.status, 0) + 1
        # Count active/non-rejected quotations in estimated pipeline value
        if quote.status != "rejected" and quote.grand_total is not None:
            estimated_value += Decimal(str(quote.grand_total))

        if quote.created_at is not None:
            month_key = quote.created_at.strftime("%Y-%m")
            monthly_buckets[month_key]["count"] = int(monthly_buckets[month_key]["count"]) + 1
            monthly_buckets[month_key]["total_value"] = (
                Decimal(str(monthly_buckets[month_key]["total_value"]))
                + Decimal(str(quote.grand_total or 0))
            )

    monthly_volume: List[MonthlyVolumePoint] = [
        MonthlyVolumePoint(
            month=month_key,
            count=int(bucket["count"]),
            total_value=float(round(Decimal(str(bucket["total_value"])), 2)),
        )
        for month_key, bucket in sorted(monthly_buckets.items())
    ]

    total_products = (
        db.query(func.count(orm.Product.id))
        .filter(orm.Product.company_id == company_id, orm.Product.is_active.is_(True))
        .scalar()
        or 0
    )
    total_customers = (
        db.query(func.count(orm.Customer.id))
        .filter(orm.Customer.company_id == company_id)
        .scalar()
        or 0
    )
    total_inquiries = (
        db.query(func.count(orm.Inquiry.id))
        .filter(orm.Inquiry.company_id == company_id)
        .scalar()
        or 0
    )

    avg_ms = (
        db.query(func.avg(orm.Inquiry.processing_time_ms))
        .filter(
            orm.Inquiry.company_id == company_id,
            orm.Inquiry.processing_time_ms.isnot(None),
        )
        .scalar()
    )
    avg_seconds = round(float(avg_ms) / 1000.0, 2) if avg_ms is not None else None

    recent_logs = (
        db.query(orm.AuditLog)
        .options(joinedload(orm.AuditLog.user))
        .filter(orm.AuditLog.company_id == company_id)
        .order_by(orm.AuditLog.created_at.desc())
        .limit(12)
        .all()
    )
    recent_activity = [
        AuditLogOut(
            id=log.id,
            action=log.action,
            entity_type=log.entity_type,
            entity_id=log.entity_id,
            details=log.details,
            actor_name=log.user.full_name if log.user else "System",
            created_at=log.created_at,
        )
        for log in recent_logs
    ]

    table_counts = {
        "companies": db.query(func.count(orm.Company.id)).scalar() or 0,
        "users": db.query(func.count(orm.User.id)).filter(orm.User.company_id == company_id).scalar() or 0,
        "customers": total_customers,
        "products": total_products,
        "inquiries": total_inquiries,
        "extracted_inquiry_items": (
            db.query(func.count(orm.ExtractedInquiryItem.id))
            .join(orm.Inquiry, orm.ExtractedInquiryItem.inquiry_id == orm.Inquiry.id)
            .filter(orm.Inquiry.company_id == company_id)
            .scalar()
            or 0
        ),
        "quotations": len(quotations),
        "quotation_items": (
            db.query(func.count(orm.QuotationItem.id))
            .join(orm.Quotation, orm.QuotationItem.quotation_id == orm.Quotation.id)
            .filter(orm.Quotation.company_id == company_id)
            .scalar()
            or 0
        ),
        "approval_records": (
            db.query(func.count(orm.ApprovalRecord.id))
            .join(orm.Quotation, orm.ApprovalRecord.quotation_id == orm.Quotation.id)
            .filter(orm.Quotation.company_id == company_id)
            .scalar()
            or 0
        ),
        "audit_logs": (
            db.query(func.count(orm.AuditLog.id))
            .filter(orm.AuditLog.company_id == company_id)
            .scalar()
            or 0
        ),
    }

    return DashboardSummaryResponse(
        total_quotations=len(quotations),
        draft_quotations=status_counts.get("draft", 0),
        pending_approvals=status_counts.get("pending_approval", 0),
        approved_quotations=status_counts.get("approved", 0),
        rejected_quotations=status_counts.get("rejected", 0),
        estimated_quotation_value=float(round(estimated_value, 2)),
        currency=currency,
        total_products=total_products,
        total_customers=total_customers,
        total_inquiries=total_inquiries,
        avg_processing_time_seconds=avg_seconds,
        status_breakdown=status_counts,
        monthly_volume=monthly_volume,
        table_counts=table_counts,
        recent_activity=recent_activity,
    )
