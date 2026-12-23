"""Quotation creation, deterministic recalculation, and query services."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Dict, List, Optional

from sqlalchemy.orm import Session, joinedload

from backend.config import settings
from models import orm
from models.schemas import (
    ApprovalRecordOut,
    QuotationFromInquiryRequest,
    QuotationItemOut,
    QuotationOut,
    QuotationRecalculateRequest,
)
from pricing.engine import (
    LinePricingInput,
    PricingValidationError,
    calculate_quotation_pricing,
)
from pricing.pdf_generator import generate_quotation_pdf
from services.audit_service import record_audit_event

DEFAULT_TERMS = (
    "1. Prices are in the quoted currency; GST is charged extra as shown.\n"
    "2. Delivery schedule is subject to prior sale and order confirmation.\n"
    "3. Payment: 50% advance with Purchase Order, 50% prior to dispatch."
)


def _generate_quotation_number() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    suffix = uuid.uuid4().hex[:6].upper()
    return f"QT-{stamp}-{suffix}"


def _to_quotation_out(quote: orm.Quotation) -> QuotationOut:
    items_out = [
        QuotationItemOut(
            id=it.id,
            quotation_id=it.quotation_id,
            product_id=it.product_id,
            line_number=it.line_number,
            sku=it.sku,
            product_name=it.product_name,
            description=it.description,
            unit=it.unit,
            quantity=float(it.quantity),
            unit_price=float(it.unit_price),
            discount_percent=float(it.discount_percent),
            discount_amount=float(it.discount_amount),
            taxable_amount=float(it.taxable_amount),
            gst_rate=float(it.gst_rate),
            gst_amount=float(it.gst_amount),
            line_total=float(it.line_total),
        )
        for it in quote.items
    ]
    approvals_out = [
        ApprovalRecordOut(
            id=rec.id,
            quotation_id=rec.quotation_id,
            reviewer_id=rec.reviewer_id,
            reviewer_name=rec.reviewer.full_name if rec.reviewer else None,
            decision=rec.decision,
            comments=rec.comments,
            decided_at=rec.decided_at,
        )
        for rec in quote.approval_records
    ]
    return QuotationOut(
        id=quote.id,
        company_id=quote.company_id,
        customer_id=quote.customer_id,
        customer_name=quote.customer.name if quote.customer else None,
        inquiry_id=quote.inquiry_id,
        inquiry_number=quote.inquiry.inquiry_number if quote.inquiry else None,
        quotation_number=quote.quotation_number,
        status=quote.status,
        subtotal=float(quote.subtotal),
        discount_percent=float(quote.discount_percent),
        discount_amount=float(quote.discount_amount),
        taxable_amount=float(quote.taxable_amount),
        gst_amount=float(quote.gst_amount),
        additional_charges=float(quote.additional_charges),
        grand_total=float(quote.grand_total),
        currency=quote.currency,
        valid_until=quote.valid_until,
        terms_and_conditions=quote.terms_and_conditions,
        notes=quote.notes,
        pdf_path=quote.pdf_path,
        version=quote.version,
        is_demo=quote.is_demo,
        created_at=quote.created_at,
        updated_at=quote.updated_at,
        items=items_out,
        approval_records=approvals_out,
    )


def list_quotations(
    db: Session,
    company_id: int,
    *,
    status_filter: Optional[str] = None,
    search: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> List[QuotationOut]:
    """List quotations for a company with status, search, and date-range filters."""
    query = (
        db.query(orm.Quotation)
        .outerjoin(orm.Customer, orm.Quotation.customer_id == orm.Customer.id)
        .options(
            joinedload(orm.Quotation.customer),
            joinedload(orm.Quotation.inquiry),
            joinedload(orm.Quotation.items),
            joinedload(orm.Quotation.approval_records).joinedload(orm.ApprovalRecord.reviewer),
        )
        .filter(orm.Quotation.company_id == company_id)
    )
    if status_filter and status_filter != "All":
        query = query.filter(orm.Quotation.status == status_filter)
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            orm.Quotation.quotation_number.ilike(term) | orm.Customer.name.ilike(term)
        )
    if start_date is not None:
        start_dt = datetime.combine(start_date, datetime.min.time(), tzinfo=timezone.utc)
        query = query.filter(orm.Quotation.created_at >= start_dt)
    if end_date is not None:
        end_dt = datetime.combine(end_date, datetime.max.time(), tzinfo=timezone.utc)
        query = query.filter(orm.Quotation.created_at <= end_dt)

    rows = query.order_by(orm.Quotation.created_at.desc()).all()
    return [_to_quotation_out(q) for q in rows]


def get_quotation(db: Session, company_id: int, quotation_id: int) -> Optional[QuotationOut]:
    """Fetch a single quotation with items and approval records."""
    row = (
        db.query(orm.Quotation)
        .options(
            joinedload(orm.Quotation.customer),
            joinedload(orm.Quotation.inquiry),
            joinedload(orm.Quotation.items),
            joinedload(orm.Quotation.approval_records).joinedload(orm.ApprovalRecord.reviewer),
        )
        .filter(orm.Quotation.id == quotation_id, orm.Quotation.company_id == company_id)
        .first()
    )
    return _to_quotation_out(row) if row else None


def create_quotation_from_inquiry(
    db: Session,
    *,
    company_id: int,
    user_id: int,
    inquiry_id: int,
    payload: QuotationFromInquiryRequest,
) -> Optional[QuotationOut]:
    """Create a Draft Quotation from matched/confirmed inquiry items using deterministic pricing."""
    inquiry = (
        db.query(orm.Inquiry)
        .options(joinedload(orm.Inquiry.extracted_items).joinedload(orm.ExtractedInquiryItem.matched_product))
        .filter(orm.Inquiry.id == inquiry_id, orm.Inquiry.company_id == company_id)
        .first()
    )
    if not inquiry:
        return None

    matched_items = [
        item
        for item in inquiry.extracted_items
        if item.matched_product_id is not None and item.matched_product is not None
        and item.match_status in {"high_confidence", "confirmed"}
    ]
    if not matched_items:
        raise PricingValidationError(
            "No matched or human-confirmed products found on this inquiry. "
            "Run AI Extraction & Matching and confirm items first."
        )

    company = db.query(orm.Company).filter(orm.Company.id == company_id).first()
    currency = company.default_currency if company else "INR"
    validity_days = payload.validity_days or (company.default_validity_days if company else 30)
    terms = payload.terms_and_conditions or (
        company.default_payment_terms if company and company.default_payment_terms else DEFAULT_TERMS
    )

    customer_id = payload.customer_id if payload.customer_id is not None else inquiry.customer_id
    if customer_id is not None:
        cust = (
            db.query(orm.Customer)
            .filter(orm.Customer.id == customer_id, orm.Customer.company_id == company_id)
            .first()
        )
        if not cust:
            raise PricingValidationError("Selected customer was not found in this workspace.")

    pricing_inputs: List[LinePricingInput] = []
    for idx, item in enumerate(matched_items, start=1):
        prod = item.matched_product
        assert prod is not None
        # Authoritative unit_price and gst_rate strictly from Product catalog
        pricing_inputs.append(
            LinePricingInput(
                line_number=idx,
                product_id=prod.id,
                sku=prod.sku,
                product_name=prod.name,
                description=prod.specifications or item.specifications,
                unit=item.unit or prod.unit,
                quantity=Decimal(str(item.quantity)),
                unit_price=Decimal(str(prod.unit_price)),
                gst_rate=Decimal(str(prod.gst_rate)),
                discount_percent=Decimal("0.00"),
            )
        )

    pricing_res = calculate_quotation_pricing(
        pricing_inputs,
        quotation_discount_percent=Decimal(str(payload.discount_percent)),
        additional_charges=Decimal(str(payload.additional_charges)),
    )

    quote = orm.Quotation(
        company_id=company_id,
        customer_id=customer_id,
        inquiry_id=inquiry.id,
        quotation_number=_generate_quotation_number(),
        status="draft",
        subtotal=pricing_res.subtotal,
        discount_percent=pricing_res.discount_percent,
        discount_amount=pricing_res.discount_amount,
        taxable_amount=pricing_res.taxable_amount,
        gst_amount=pricing_res.gst_amount,
        additional_charges=pricing_res.additional_charges,
        grand_total=pricing_res.grand_total,
        currency=currency,
        valid_until=date.today() + timedelta(days=validity_days),
        terms_and_conditions=terms,
        notes=(payload.notes or "").strip() or None,
        version=1,
        created_by_id=user_id,
        is_demo=inquiry.is_demo,
    )
    db.add(quote)
    db.flush()

    for line_res in pricing_res.items:
        db.add(
            orm.QuotationItem(
                quotation_id=quote.id,
                product_id=line_res.product_id,
                line_number=line_res.line_number,
                sku=line_res.sku,
                product_name=line_res.product_name,
                description=line_res.description,
                unit=line_res.unit,
                quantity=line_res.quantity,
                unit_price=line_res.unit_price,
                discount_percent=line_res.discount_percent,
                discount_amount=line_res.discount_amount,
                taxable_amount=line_res.taxable_amount,
                gst_rate=line_res.gst_rate,
                gst_amount=line_res.gst_amount,
                line_total=line_res.line_total,
            )
        )

    inquiry.status = "quoted"

    record_audit_event(
        db,
        action="QUOTATION_CREATED",
        entity_type="quotation",
        entity_id=str(quote.id),
        company_id=company_id,
        user_id=user_id,
        details=(
            f"Created draft quotation {quote.quotation_number} from {inquiry.inquiry_number} "
            f"(Grand Total: {currency} {pricing_res.grand_total})."
        ),
        commit=False,
    )
    db.commit()

    return get_quotation(db, company_id, quote.id)


def recalculate_quotation(
    db: Session,
    *,
    company_id: int,
    user_id: int,
    quotation_id: int,
    payload: QuotationRecalculateRequest,
) -> Optional[QuotationOut]:
    """Recalculate a quotation deterministically after line or commercial edits."""
    quote = (
        db.query(orm.Quotation)
        .options(joinedload(orm.Quotation.items))
        .filter(orm.Quotation.id == quotation_id, orm.Quotation.company_id == company_id)
        .first()
    )
    if not quote:
        return None
    if quote.status == "approved":
        raise PricingValidationError("Approved quotations cannot be edited directly. Create a revision instead.")
    if not quote.items:
        raise PricingValidationError("Quotation has no line items to calculate.")

    line_edits: Dict[int, tuple[Decimal, Decimal]] = {}
    if payload.items:
        for edit in payload.items:
            line_edits[edit.id] = (
                Decimal(str(edit.quantity)),
                Decimal(str(edit.discount_percent)),
            )

    pricing_inputs: List[LinePricingInput] = []
    for item in quote.items:
        qty, l_disc = line_edits.get(
            item.id,
            (Decimal(str(item.quantity)), Decimal(str(item.discount_percent))),
        )
        pricing_inputs.append(
            LinePricingInput(
                line_number=item.line_number,
                product_id=item.product_id,
                sku=item.sku,
                product_name=item.product_name,
                description=item.description,
                unit=item.unit,
                quantity=qty,
                unit_price=Decimal(str(item.unit_price)),
                gst_rate=Decimal(str(item.gst_rate)),
                discount_percent=l_disc,
            )
        )

    pricing_res = calculate_quotation_pricing(
        pricing_inputs,
        quotation_discount_percent=Decimal(str(payload.discount_percent)),
        additional_charges=Decimal(str(payload.additional_charges)),
    )

    res_by_line = {r.line_number: r for r in pricing_res.items}
    for item in quote.items:
        r = res_by_line[item.line_number]
        item.quantity = r.quantity
        item.discount_percent = r.discount_percent
        item.discount_amount = r.discount_amount
        item.taxable_amount = r.taxable_amount
        item.gst_amount = r.gst_amount
        item.line_total = r.line_total

    quote.subtotal = pricing_res.subtotal
    quote.discount_percent = pricing_res.discount_percent
    quote.discount_amount = pricing_res.discount_amount
    quote.taxable_amount = pricing_res.taxable_amount
    quote.gst_amount = pricing_res.gst_amount
    quote.additional_charges = pricing_res.additional_charges
    quote.grand_total = pricing_res.grand_total

    if payload.validity_days is not None:
        quote.valid_until = date.today() + timedelta(days=payload.validity_days)
    if payload.terms_and_conditions is not None:
        quote.terms_and_conditions = payload.terms_and_conditions.strip() or None
    if payload.notes is not None:
        quote.notes = payload.notes.strip() or None

    record_audit_event(
        db,
        action="QUOTATION_RECALCULATED",
        entity_type="quotation",
        entity_id=str(quote.id),
        company_id=company_id,
        user_id=user_id,
        details=f"Recalculated {quote.quotation_number} -> Grand Total: {quote.currency} {pricing_res.grand_total}.",
        commit=False,
    )
    db.commit()

    return get_quotation(db, company_id, quote.id)


def generate_quotation_pdf_file(
    db: Session,
    *,
    company_id: int,
    user_id: int,
    quotation_id: int,
) -> Optional[tuple[str, str]]:
    """Generate (or regenerate) a quotation PDF and persist pdf_path.

    Returns (pdf_path, quotation_number) or None if quotation not found.
    """
    quote = (
        db.query(orm.Quotation)
        .options(
            joinedload(orm.Quotation.company),
            joinedload(orm.Quotation.customer),
            joinedload(orm.Quotation.items),
        )
        .filter(orm.Quotation.id == quotation_id, orm.Quotation.company_id == company_id)
        .first()
    )
    if not quote:
        return None
    if not quote.items:
        raise PricingValidationError("Cannot generate PDF for a quotation with no line items.")

    pdf_path = generate_quotation_pdf(
        quotation=quote,
        company=quote.company,
        customer=quote.customer,
        output_dir=settings.generated_quotes_dir,
    )
    quote.pdf_path = pdf_path

    record_audit_event(
        db,
        action="QUOTATION_PDF_GENERATED",
        entity_type="quotation",
        entity_id=str(quote.id),
        company_id=company_id,
        user_id=user_id,
        details=f"Generated PDF for {quote.quotation_number} (v{quote.version}).",
        commit=False,
    )
    db.commit()
    return pdf_path, quote.quotation_number


def submit_for_approval(
    db: Session,
    *,
    company_id: int,
    user_id: int,
    quotation_id: int,
) -> Optional[QuotationOut]:
    """Move a draft/revised/rejected quotation into pending_approval."""
    quote = (
        db.query(orm.Quotation)
        .filter(orm.Quotation.id == quotation_id, orm.Quotation.company_id == company_id)
        .first()
    )
    if not quote:
        return None
    if quote.status == "approved":
        raise PricingValidationError("Quotation is already approved.")

    quote.status = "pending_approval"
    record_audit_event(
        db,
        action="QUOTATION_SUBMITTED_FOR_APPROVAL",
        entity_type="quotation",
        entity_id=str(quote.id),
        company_id=company_id,
        user_id=user_id,
        details=f"Submitted {quote.quotation_number} (v{quote.version}) for human approval.",
        commit=False,
    )
    db.commit()
    return get_quotation(db, company_id, quote.id)


def review_quotation(
    db: Session,
    *,
    company_id: int,
    user_id: int,
    quotation_id: int,
    decision: str,
    comments: Optional[str] = None,
) -> Optional[QuotationOut]:
    """Record a human approval/rejection decision with reviewer ID and timestamp.

    Never sends a quotation automatically.
    """
    quote = (
        db.query(orm.Quotation)
        .filter(orm.Quotation.id == quotation_id, orm.Quotation.company_id == company_id)
        .first()
    )
    if not quote:
        return None

    if quote.status not in {"pending_approval", "draft", "revised"}:
        raise PricingValidationError(
            f"Quotation in status '{quote.status}' cannot be reviewed directly. Create a revision first."
        )

    db.add(
        orm.ApprovalRecord(
            quotation_id=quote.id,
            reviewer_id=user_id,
            decision=decision,
            comments=(comments or "").strip() or None,
        )
    )

    if decision == "approved":
        quote.status = "approved"
    elif decision == "rejected":
        quote.status = "rejected"
    else:
        quote.status = "draft"

    record_audit_event(
        db,
        action=f"QUOTATION_{decision.upper()}",
        entity_type="quotation",
        entity_id=str(quote.id),
        company_id=company_id,
        user_id=user_id,
        details=f"Reviewer decision '{decision}' on {quote.quotation_number} (v{quote.version}).",
        commit=False,
    )
    db.commit()
    return get_quotation(db, company_id, quote.id)


def create_quotation_revision(
    db: Session,
    *,
    company_id: int,
    user_id: int,
    quotation_id: int,
) -> Optional[QuotationOut]:
    """Increment quotation version and move to 'revised' so it can be edited and re-approved."""
    quote = (
        db.query(orm.Quotation)
        .filter(orm.Quotation.id == quotation_id, orm.Quotation.company_id == company_id)
        .first()
    )
    if not quote:
        return None

    quote.version += 1
    quote.status = "revised"
    quote.pdf_path = None  # Force fresh PDF generation for the new version

    record_audit_event(
        db,
        action="QUOTATION_REVISED",
        entity_type="quotation",
        entity_id=str(quote.id),
        company_id=company_id,
        user_id=user_id,
        details=f"Created revision v{quote.version} for {quote.quotation_number}.",
        commit=False,
    )
    db.commit()
    return get_quotation(db, company_id, quote.id)
