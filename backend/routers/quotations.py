"""FastAPI endpoints for Quotations and Deterministic Pricing Engine."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.deps import get_current_user
from database.session import get_db
from models.orm import User
from models.schemas import (
    ApprovalDecisionRequest,
    PricingPreviewRequest,
    QuotationFromInquiryRequest,
    QuotationOut,
    QuotationRecalculateRequest,
)
from pricing.engine import (
    LinePricingInput,
    PricingValidationError,
    calculate_quotation_pricing,
)
from services import quotation_service

router = APIRouter(prefix="/api/v1", tags=["Quotations & Pricing"])


@router.get("/quotations", response_model=List[QuotationOut])
def list_quotations(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    search: Optional[str] = Query(default=None, max_length=100),
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[QuotationOut]:
    """List quotations for the authenticated user's company with optional filters."""
    return quotation_service.list_quotations(
        db,
        current_user.company_id,
        status_filter=status_filter,
        search=search,
        start_date=start_date,
        end_date=end_date,
    )


@router.get("/quotations/{quotation_id}", response_model=QuotationOut)
def get_quotation(
    quotation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuotationOut:
    """Get a single quotation with item-wise pricing breakdown."""
    quote = quotation_service.get_quotation(db, current_user.company_id, quotation_id)
    if not quote:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quotation not found.")
    return quote


@router.post("/quotations/from-inquiry/{inquiry_id}", response_model=QuotationOut, status_code=status.HTTP_201_CREATED)
def create_quotation_from_inquiry(
    inquiry_id: int,
    payload: QuotationFromInquiryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuotationOut:
    """Build a draft quotation from matched/confirmed inquiry items using deterministic pricing."""
    try:
        quote = quotation_service.create_quotation_from_inquiry(
            db,
            company_id=current_user.company_id,
            user_id=current_user.id,
            inquiry_id=inquiry_id,
            payload=payload,
        )
    except PricingValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    if not quote:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inquiry not found.")
    return quote


@router.put("/quotations/{quotation_id}/recalculate", response_model=QuotationOut)
def recalculate_quotation(
    quotation_id: int,
    payload: QuotationRecalculateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuotationOut:
    """Update quantities, discounts, charges, or terms and recalculate deterministically."""
    try:
        updated = quotation_service.recalculate_quotation(
            db,
            company_id=current_user.company_id,
            user_id=current_user.id,
            quotation_id=quotation_id,
            payload=payload,
        )
    except PricingValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quotation not found.")
    return updated


@router.post("/pricing/preview")
def preview_pricing(
    payload: PricingPreviewRequest,
    _current_user: User = Depends(get_current_user),
):
    """Run deterministic pricing calculation without saving to the database."""
    try:
        inputs = [
            LinePricingInput(
                line_number=idx,
                product_id=None,
                sku=None,
                product_name=line.product_name,
                description=None,
                unit=line.unit,
                quantity=Decimal(str(line.quantity)),
                unit_price=Decimal(str(line.unit_price)),
                gst_rate=Decimal(str(line.gst_rate)),
                discount_percent=Decimal(str(line.discount_percent)),
            )
            for idx, line in enumerate(payload.lines, start=1)
        ]
        res = calculate_quotation_pricing(
            inputs,
            quotation_discount_percent=Decimal(str(payload.discount_percent)),
            additional_charges=Decimal(str(payload.additional_charges)),
        )
    except PricingValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    return {
        "subtotal": float(res.subtotal),
        "discount_percent": float(res.discount_percent),
        "discount_amount": float(res.discount_amount),
        "taxable_amount": float(res.taxable_amount),
        "gst_amount": float(res.gst_amount),
        "additional_charges": float(res.additional_charges),
        "grand_total": float(res.grand_total),
        "items": [
            {
                "line_number": it.line_number,
                "product_name": it.product_name,
                "quantity": float(it.quantity),
                "unit_price": float(it.unit_price),
                "gross_amount": float(it.gross_amount),
                "discount_amount": float(it.discount_amount),
                "taxable_amount": float(it.taxable_amount),
                "gst_rate": float(it.gst_rate),
                "gst_amount": float(it.gst_amount),
                "line_total": float(it.line_total),
            }
            for it in res.items
        ],
    }


@router.post("/quotations/{quotation_id}/generate-pdf", response_model=QuotationOut)
def generate_quotation_pdf_endpoint(
    quotation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuotationOut:
    """Generate or regenerate the professional PDF for a quotation."""
    try:
        res = quotation_service.generate_quotation_pdf_file(
            db,
            company_id=current_user.company_id,
            user_id=current_user.id,
            quotation_id=quotation_id,
        )
    except PricingValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quotation not found.")

    quote = quotation_service.get_quotation(db, current_user.company_id, quotation_id)
    assert quote is not None
    return quote


@router.get("/quotations/{quotation_id}/pdf")
def download_quotation_pdf(
    quotation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Download the generated PDF for a quotation (generating on demand if missing)."""
    quote = quotation_service.get_quotation(db, current_user.company_id, quotation_id)
    if not quote:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quotation not found.")

    pdf_path = quote.pdf_path
    if not pdf_path or not Path(pdf_path).is_file():
        res = quotation_service.generate_quotation_pdf_file(
            db,
            company_id=current_user.company_id,
            user_id=current_user.id,
            quotation_id=quotation_id,
        )
        assert res is not None
        pdf_path, _ = res

    filename = f"{quote.quotation_number}_v{quote.version}.pdf"
    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=filename,
    )


@router.post("/quotations/{quotation_id}/submit-approval", response_model=QuotationOut)
def submit_quotation_for_approval(
    quotation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuotationOut:
    """Submit a draft or revised quotation into the human approval queue."""
    try:
        quote = quotation_service.submit_for_approval(
            db,
            company_id=current_user.company_id,
            user_id=current_user.id,
            quotation_id=quotation_id,
        )
    except PricingValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    if not quote:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quotation not found.")
    return quote


@router.post("/quotations/{quotation_id}/review", response_model=QuotationOut)
def review_quotation_endpoint(
    quotation_id: int,
    payload: ApprovalDecisionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuotationOut:
    """Approve, reject, or request changes on a quotation with reviewer audit trail."""
    try:
        quote = quotation_service.review_quotation(
            db,
            company_id=current_user.company_id,
            user_id=current_user.id,
            quotation_id=quotation_id,
            decision=payload.decision,
            comments=payload.comments,
        )
    except PricingValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    if not quote:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quotation not found.")
    return quote


@router.post("/quotations/{quotation_id}/revise", response_model=QuotationOut)
def revise_quotation_endpoint(
    quotation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuotationOut:
    """Create a new editable revision (increments version) of a quotation."""
    quote = quotation_service.create_quotation_revision(
        db,
        company_id=current_user.company_id,
        user_id=current_user.id,
        quotation_id=quotation_id,
    )
    if not quote:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quotation not found.")
    return quote
