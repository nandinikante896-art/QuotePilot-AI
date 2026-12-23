"""Analytics and live AI/matching evaluation service backed strictly by DB records."""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from typing import Dict, List

from sqlalchemy import func
from sqlalchemy.orm import Session

from models import orm
from models.schemas import (
    AnalyticsOverviewResponse,
    EvaluationMetricsOut,
    MonthlyVolumePoint,
    ProductDemandPoint,
)


def get_analytics_overview(db: Session, company_id: int) -> AnalyticsOverviewResponse:
    """Compute real-time commercial analytics and AI evaluation metrics.

    Never fabricates metrics: empty tables produce 0 counts and None rates.
    """
    quotations = (
        db.query(orm.Quotation)
        .filter(orm.Quotation.company_id == company_id)
        .all()
    )

    approval_counts: Dict[str, int] = {
        "draft": 0,
        "pending_approval": 0,
        "approved": 0,
        "rejected": 0,
        "revised": 0,
    }
    monthly_buckets: Dict[str, Dict[str, object]] = defaultdict(
        lambda: {"count": 0, "total_value": Decimal("0.00")}
    )

    for q in quotations:
        approval_counts[q.status] = approval_counts.get(q.status, 0) + 1
        if q.created_at is not None:
            m_key = q.created_at.strftime("%Y-%m")
            monthly_buckets[m_key]["count"] = int(monthly_buckets[m_key]["count"]) + 1
            monthly_buckets[m_key]["total_value"] = (
                Decimal(str(monthly_buckets[m_key]["total_value"]))
                + Decimal(str(q.grand_total or 0))
            )

    monthly_volume = [
        MonthlyVolumePoint(
            month=m_key,
            count=int(b["count"]),
            total_value=float(round(Decimal(str(b["total_value"])), 2)),
        )
        for m_key, b in sorted(monthly_buckets.items())
    ]

    # Top product demand from QuotationItem (excluding rejected quotations)
    demand_rows = (
        db.query(
            orm.QuotationItem.sku,
            orm.QuotationItem.product_name,
            func.sum(orm.QuotationItem.quantity).label("total_qty"),
            func.sum(orm.QuotationItem.line_total).label("total_val"),
            func.count(func.distinct(orm.QuotationItem.quotation_id)).label("q_count"),
        )
        .join(orm.Quotation, orm.QuotationItem.quotation_id == orm.Quotation.id)
        .filter(
            orm.Quotation.company_id == company_id,
            orm.Quotation.status != "rejected",
        )
        .group_by(orm.QuotationItem.sku, orm.QuotationItem.product_name)
        .order_by(func.sum(orm.QuotationItem.line_total).desc())
        .limit(10)
        .all()
    )

    top_product_demand: List[ProductDemandPoint] = [
        ProductDemandPoint(
            sku=row.sku,
            product_name=row.product_name,
            total_quantity=float(round(Decimal(str(row.total_qty or 0)), 3)),
            total_value=float(round(Decimal(str(row.total_val or 0)), 2)),
            quote_count=int(row.q_count or 0),
        )
        for row in demand_rows
    ]

    # Live extraction & matching evaluation metrics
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

    extracted_items = (
        db.query(orm.ExtractedInquiryItem)
        .join(orm.Inquiry, orm.ExtractedInquiryItem.inquiry_id == orm.Inquiry.id)
        .filter(orm.Inquiry.company_id == company_id)
        .all()
    )
    total_ext = len(extracted_items)
    if total_ext > 0:
        high_cnt = sum(1 for i in extracted_items if (i.match_confidence or 0.0) >= 75.0)
        corr_cnt = sum(1 for i in extracted_items if i.human_corrected)
        unm_cnt = sum(1 for i in extracted_items if i.match_status == "unmatched")
        high_rate = round((high_cnt / total_ext) * 100.0, 1)
        corr_rate = round((corr_cnt / total_ext) * 100.0, 1)
        unm_rate = round((unm_cnt / total_ext) * 100.0, 1)
    else:
        high_rate = None
        corr_rate = None
        unm_rate = None

    return AnalyticsOverviewResponse(
        monthly_volume=monthly_volume,
        approval_status_counts=approval_counts,
        top_product_demand=top_product_demand,
        evaluation=EvaluationMetricsOut(
            total_inquiries=total_inquiries,
            total_extracted_items=total_ext,
            high_confidence_rate_percent=high_rate,
            human_correction_rate_percent=corr_rate,
            unmatched_rate_percent=unm_rate,
            avg_processing_time_seconds=avg_seconds,
        ),
    )
